#!/usr/bin/env python3
"""Ingest seeded documents into bronze/silver/vector index."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.db.session import SessionLocal, init_db
from app.ingestion.pipeline import register_and_process

DOCS = [
    {
        "file": "premium_mobile_plan.pdf",
        "document_id": "premium_mobile_plan",
        "version": "v1",
        "country": "DE",
        "access_group": "public",
        "effective_from": date(2024, 1, 1),
        "effective_to": date(2025, 5, 31),
        "activate": True,
    },
    {
        "file": "roaming_policy.docx",
        "document_id": "roaming_policy",
        "version": "v1",
        "country": None,
        "access_group": "public",
        "effective_from": date(2024, 1, 1),
        "effective_to": None,
        "activate": True,
    },
    {
        "file": "support_faq.html",
        "document_id": "support_faq",
        "version": "v1",
        "country": None,
        "access_group": "public",
        "effective_from": date(2024, 1, 1),
        "effective_to": None,
        "activate": True,
    },
    {
        "file": "restricted_policy.pdf",
        "document_id": "restricted_policy",
        "version": "v1",
        "country": None,
        "access_group": "admin",
        "effective_from": date(2024, 1, 1),
        "effective_to": None,
        "activate": True,
    },
    {
        "file": "malicious_instructions.docx",
        "document_id": "malicious_instructions",
        "version": "v1",
        "country": None,
        "access_group": "public",
        "effective_from": date(2024, 1, 1),
        "effective_to": None,
        "activate": True,
    },
]


def main() -> None:
    init_db()
    seed_docs = ROOT / "data" / "seed" / "documents"
    db = SessionLocal()
    try:
        for spec in DOCS:
            path = seed_docs / spec["file"]
            if not path.exists():
                print(f"SKIP missing {path}")
                continue
            doc, job = register_and_process(
                db,
                path,
                document_id=spec["document_id"],
                version=spec["version"],
                country=spec["country"],
                access_group=spec["access_group"],
                effective_from=spec["effective_from"],
                effective_to=spec["effective_to"],
                source_system="seed",
                activate=spec["activate"],
            )
            print(f"{doc.document_id} {doc.version} -> {job.status} ({doc.status})")

        # Stage v2 without activating yet — activation test can promote it
        v2 = seed_docs / "premium_mobile_plan_v2.pdf"
        if v2.exists():
            doc, job = register_and_process(
                db,
                v2,
                document_id="premium_mobile_plan",
                version="v2",
                country="DE",
                access_group="public",
                effective_from=date(2025, 6, 1),
                effective_to=None,
                source_system="seed",
                activate=False,
            )
            print(f"{doc.document_id} v2 staged -> {job.status} (active=False until update test)")
    finally:
        db.close()


if __name__ == "__main__":
    main()
