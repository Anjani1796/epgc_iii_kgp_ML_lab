from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str


class Citation(BaseModel):
    chunk_id: str
    document_id: str
    title: str
    page_or_section: str
    version: str
    excerpt: Optional[str] = None


class ChatMetrics(BaseModel):
    latency_ms: int
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation] = []
    route: list[str] = []
    trace_id: str
    status: Literal[
        "answered", "insufficient_evidence", "clarification", "error", "partial"
    ]
    metrics: ChatMetrics
    mode: str = "extractive"
    evidence: list[dict[str, Any]] = []


class DocumentOut(BaseModel):
    document_id: str
    version: str
    file_name: str
    status: str
    country: Optional[str] = None
    access_group: str
    effective_from: Optional[str] = None
    mime_type: Optional[str] = None
    created_at: datetime


class JobOut(BaseModel):
    job_id: str
    document_id: Optional[str] = None
    status: str
    error_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class FeedbackRequest(BaseModel):
    trace_id: str
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None


class MetricsOut(BaseModel):
    last_month_roaming_purchases: int
    last_month_revenue: float
    last_month_unique_customers: int
    daily_series: list[dict[str, Any]]


class EvaluationSummary(BaseModel):
    total_cases: int
    passed: int
    failed: int
    recall_at_5: Optional[float] = None
    citation_validity: Optional[float] = None
    notes: str = ""
