from __future__ import annotations

import hashlib
import shutil
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.models import Chunk, Document, DocumentPage, IngestionJob
from app.ingestion.chunking import chunk_text, content_hash, stable_chunk_id
from app.ingestion.parsers import detect_mime, is_unsupported, normalize_text, parse_file
from app.providers.embeddings import get_embedding_provider, pack_embedding


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def register_and_process(
    db: Session,
    source_path: Path,
    *,
    document_id: str | None = None,
    version: str = "v1",
    country: str | None = None,
    access_group: str = "public",
    effective_from: date | None = None,
    effective_to: date | None = None,
    source_system: str = "upload",
    activate: bool = True,
) -> tuple[Document, IngestionJob]:
    settings = get_settings()
    job = IngestionJob(
        job_id=str(uuid.uuid4()),
        status="QUEUED",
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.flush()

    if is_unsupported(source_path):
        job.status = "FAILED"
        job.error_reason = f"UNSUPPORTED_FORMAT:{source_path.suffix.lower()}"
        quarantine = settings.quarantine_dir / source_path.name
        shutil.copy2(source_path, quarantine)
        db.commit()
        raise ValueError(job.error_reason)

    digest = sha256_file(source_path)
    existing = db.query(Document).filter(Document.sha256 == digest).first()
    if existing and existing.status == "READY":
        job.document_id = existing.document_id
        job.status = "DUPLICATE"
        job.updated_at = datetime.now(timezone.utc)
        db.commit()
        return existing, job

    document_id = document_id or f"DOC-{digest[:10].upper()}"
    mime = detect_mime(source_path) or "application/octet-stream"
    bronze_name = f"{document_id}_{version}_{source_path.name}"
    bronze_path = settings.bronze_dir / bronze_name
    shutil.copy2(source_path, bronze_path)

    doc = (
        db.query(Document)
        .filter(Document.document_id == document_id, Document.version == version)
        .first()
    )
    if not doc:
        doc = Document(
            document_id=document_id,
            version=version,
            file_name=source_path.name,
            storage_uri=str(bronze_path),
            sha256=digest,
            mime_type=mime,
            source_system=source_system,
            country=country,
            access_group=access_group,
            effective_from=effective_from,
            effective_to=effective_to,
            status="UPLOADED",
        )
        db.add(doc)
        db.flush()
    else:
        doc.storage_uri = str(bronze_path)
        doc.sha256 = digest
        doc.status = "UPLOADED"

    job.document_id = document_id
    job.status = "PROCESSING"
    job.attempts = (job.attempts or 0) + 1
    db.commit()

    try:
        process_document(db, doc, activate=activate)
        job.status = "SUCCEEDED"
        job.error_reason = None
    except Exception as exc:  # noqa: BLE001
        job.status = "FAILED"
        job.error_reason = str(exc)[:1000]
        doc.status = "FAILED"
        db.add(doc)
    job.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(doc)
    db.refresh(job)
    return doc, job


def process_document(db: Session, doc: Document, *, activate: bool = True) -> None:
    settings = get_settings()
    path = Path(doc.storage_uri)
    sections, reason = parse_file(path)
    if reason:
        quarantine = settings.quarantine_dir / path.name
        shutil.copy2(path, quarantine)
        doc.status = "QUARANTINED"
        db.add(doc)
        db.commit()
        raise ValueError(reason)
    if not sections:
        doc.status = "QUARANTINED"
        db.add(doc)
        db.commit()
        raise ValueError("EMPTY_FILE")

    # Clear prior pages/chunks for this version
    db.query(DocumentPage).filter(
        DocumentPage.document_id == doc.document_id,
        DocumentPage.version == doc.version,
    ).delete()
    db.query(Chunk).filter(
        Chunk.document_id == doc.document_id, Chunk.version == doc.version
    ).delete()
    db.flush()

    embedder = get_embedding_provider()
    texts_to_embed: list[str] = []
    chunk_rows: list[dict] = []

    for section in sections:
        text = normalize_text(section.text)
        db.add(
            DocumentPage(
                document_pk=doc.id,
                document_id=doc.document_id,
                version=doc.version,
                page_or_section=section.page_or_section,
                extracted_text=text,
                parser_version="1.0",
            )
        )
        for ordinal, chunk, tokens in chunk_text(text):
            cid = stable_chunk_id(
                doc.document_id, doc.version, section.page_or_section, ordinal
            )
            texts_to_embed.append(chunk)
            chunk_rows.append(
                {
                    "chunk_id": cid,
                    "page_or_section": section.page_or_section,
                    "chunk_text": chunk,
                    "token_count": tokens,
                    "content_hash": content_hash(chunk),
                }
            )

    vectors = embedder.embed(texts_to_embed) if texts_to_embed else []
    for row, vec in zip(chunk_rows, vectors, strict=True):
        db.add(
            Chunk(
                chunk_id=row["chunk_id"],
                document_pk=doc.id,
                document_id=doc.document_id,
                version=doc.version,
                page_or_section=row["page_or_section"],
                chunk_text=row["chunk_text"],
                token_count=row["token_count"],
                content_hash=row["content_hash"],
                access_group=doc.access_group,
                country=doc.country,
                embedding_model=embedder.model_name,
                embedding=pack_embedding(vec),
                active=False,
            )
        )
    db.flush()

    if activate:
        activate_version(db, doc.document_id, doc.version)
    doc.status = "READY"
    db.add(doc)
    db.commit()


def activate_version(db: Session, document_id: str, version: str) -> None:
    """Atomically activate new version and deactivate older chunks."""
    db.query(Chunk).filter(Chunk.document_id == document_id).update({"active": False})
    db.query(Chunk).filter(
        Chunk.document_id == document_id, Chunk.version == version
    ).update({"active": True})
    db.commit()


def soft_delete_document(db: Session, document_id: str) -> None:
    db.query(Chunk).filter(Chunk.document_id == document_id).update({"active": False})
    docs = db.query(Document).filter(Document.document_id == document_id).all()
    for doc in docs:
        doc.status = "DELETED"
        db.add(doc)
    db.commit()
