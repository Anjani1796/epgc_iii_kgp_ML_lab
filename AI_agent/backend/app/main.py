from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.agents.graph import run_agent
from app.agents.tools import metrics_overview
from app.auth import (
    AuthUser,
    authenticate_user,
    create_access_token,
    get_current_user,
    require_admin,
)
from app.config import get_settings
from app.db.models import Document, Feedback, IngestionJob, Trace
from app.db.session import get_db, init_db
from app.ingestion.pipeline import register_and_process, soft_delete_document
from app.schemas import (
    ChatRequest,
    ChatResponse,
    DocumentOut,
    EvaluationSummary,
    FeedbackRequest,
    JobOut,
    LoginRequest,
    MetricsOut,
    TokenResponse,
)

settings = get_settings()
app = FastAPI(
    title="Enterprise AI Knowledge Assistant",
    description=(
        "Local portfolio demo: synthetic telecom RAG + analytics + eligibility. "
        "Default generation is extractive (not generative)."
    ),
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/health/live")
def live() -> dict:
    return {"status": "ok"}


@app.get("/health/ready")
def ready(db: Annotated[Session, Depends(get_db)]) -> dict:
    try:
        db.execute(__import__("sqlalchemy").text("SELECT 1"))
        return {
            "status": "ready",
            "database": "ok",
            "llm_provider": settings.llm_provider,
            "embedding_provider": settings.embedding_provider,
            "demo_mode": settings.demo_mode,
        }
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/auth/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Annotated[Session, Depends(get_db)]) -> TokenResponse:
    user = authenticate_user(db, body.username, body.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_access_token(user.username, user.role, user.access_groups)
    return TokenResponse(
        access_token=token, role=user.role, username=user.username
    )


@app.post("/chat", response_model=ChatResponse)
def chat(
    body: ChatRequest,
    user: Annotated[AuthUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ChatResponse:
    return run_agent(db, user, body.question.strip())


@app.post("/documents", status_code=202)
async def upload_document(
    user: Annotated[AuthUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
    country: str | None = Form(None),
    access_group: str = Form("public"),
    version: str = Form("v1"),
) -> dict:
    if user.role not in {"admin", "analyst"}:
        raise HTTPException(status_code=403, detail="Upload not allowed")
    data = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise HTTPException(status_code=400, detail="File too large")
    name = Path(file.filename or "upload.bin").name
    if ".." in name or name.startswith("/"):
        raise HTTPException(status_code=400, detail="Unsafe path")
    tmp = settings.storage_root / "uploads"
    tmp.mkdir(parents=True, exist_ok=True)
    path = tmp / name
    path.write_bytes(data)
    try:
        doc, job = register_and_process(
            db,
            path,
            version=version,
            country=country,
            access_group=access_group,
            source_system="upload",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "document_id": doc.document_id,
        "job_id": job.job_id,
        "status": job.status,
    }


@app.get("/documents", response_model=list[DocumentOut])
def list_documents(
    user: Annotated[AuthUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[DocumentOut]:
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    out = []
    for d in docs:
        if not user.can_access(d.access_group):
            continue
        out.append(
            DocumentOut(
                document_id=d.document_id,
                version=d.version,
                file_name=d.file_name,
                status=d.status,
                country=d.country,
                access_group=d.access_group,
                effective_from=d.effective_from.isoformat() if d.effective_from else None,
                mime_type=d.mime_type,
                created_at=d.created_at,
            )
        )
    return out


@app.get("/jobs/{job_id}", response_model=JobOut)
def get_job(
    job_id: str,
    user: Annotated[AuthUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> JobOut:
    job = db.query(IngestionJob).filter(IngestionJob.job_id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobOut(
        job_id=job.job_id,
        document_id=job.document_id,
        status=job.status,
        error_reason=job.error_reason,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


@app.delete("/documents/{document_id}")
def delete_document(
    document_id: str,
    user: Annotated[AuthUser, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    soft_delete_document(db, document_id)
    return {"document_id": document_id, "status": "DELETED"}


@app.get("/metrics", response_model=MetricsOut)
def metrics(
    user: Annotated[AuthUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> MetricsOut:
    if user.role not in {"admin", "analyst"}:
        raise HTTPException(status_code=403, detail="Metrics restricted")
    data = metrics_overview(db)
    return MetricsOut(**data)


@app.post("/feedback")
def feedback(
    body: FeedbackRequest,
    user: Annotated[AuthUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    trace = db.query(Trace).filter(Trace.trace_id == body.trace_id).first()
    if not trace:
        raise HTTPException(status_code=404, detail="Unknown trace")
    db.add(
        Feedback(
            trace_id=body.trace_id,
            rating=body.rating,
            comment=body.comment,
            username=user.username,
            created_at=datetime.now(timezone.utc),
        )
    )
    db.commit()
    return {"ok": True}


@app.get("/admin/evaluations", response_model=EvaluationSummary)
def evaluations(
    user: Annotated[AuthUser, Depends(require_admin)],
) -> EvaluationSummary:
    report = Path(__file__).resolve().parents[2] / "reports" / "evaluation.json"
    if report.exists():
        data = json.loads(report.read_text())
        return EvaluationSummary(**data)
    return EvaluationSummary(
        total_cases=0,
        passed=0,
        failed=0,
        notes="Run `make eval` to populate reports/evaluation.json",
    )
