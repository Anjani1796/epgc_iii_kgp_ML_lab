from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, relationship


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(64), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(32), nullable=False)  # admin | analyst | employee
    access_groups = Column(String(255), nullable=False, default="public")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (UniqueConstraint("document_id", "version", name="uq_doc_version"),)

    id = Column(Integer, primary_key=True)
    document_id = Column(String(64), nullable=False, index=True)
    version = Column(String(32), nullable=False)
    file_name = Column(String(255), nullable=False)
    storage_uri = Column(String(512), nullable=False)
    sha256 = Column(String(64), nullable=False, index=True)
    mime_type = Column(String(128), nullable=True)
    source_system = Column(String(64), default="seed")
    country = Column(String(8), nullable=True)
    access_group = Column(String(64), nullable=False, default="public")
    effective_from = Column(Date, nullable=True)
    effective_to = Column(Date, nullable=True)
    status = Column(String(32), nullable=False, default="UPLOADED")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    pages = relationship("DocumentPage", back_populates="document")
    chunks = relationship("Chunk", back_populates="document")


class DocumentPage(Base):
    __tablename__ = "document_pages"

    id = Column(Integer, primary_key=True)
    document_pk = Column(Integer, ForeignKey("documents.id"), nullable=False)
    document_id = Column(String(64), nullable=False)
    version = Column(String(32), nullable=False)
    page_or_section = Column(String(128), nullable=False)
    extracted_text = Column(Text, nullable=False)
    parser_version = Column(String(32), default="1.0")

    document = relationship("Document", back_populates="pages")


class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(Integer, primary_key=True)
    chunk_id = Column(String(128), unique=True, nullable=False, index=True)
    document_pk = Column(Integer, ForeignKey("documents.id"), nullable=False)
    document_id = Column(String(64), nullable=False, index=True)
    version = Column(String(32), nullable=False)
    page_or_section = Column(String(128), nullable=False)
    chunk_text = Column(Text, nullable=False)
    token_count = Column(Integer, nullable=False, default=0)
    content_hash = Column(String(64), nullable=False, index=True)
    access_group = Column(String(64), nullable=False, default="public")
    country = Column(String(8), nullable=True)
    embedding_model = Column(String(64), nullable=False)
    embedding = Column(LargeBinary, nullable=True)  # float32 little-endian bytes
    active = Column(Boolean, nullable=False, default=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow)

    document = relationship("Document", back_populates="chunks")


class IngestionJob(Base):
    __tablename__ = "ingestion_jobs"

    id = Column(Integer, primary_key=True)
    job_id = Column(String(64), unique=True, nullable=False, index=True)
    document_id = Column(String(64), nullable=True)
    status = Column(String(32), nullable=False, default="QUEUED")
    error_reason = Column(Text, nullable=True)
    attempts = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow)


class Plan(Base):
    __tablename__ = "plans"

    plan_id = Column(String(32), primary_key=True)
    name = Column(String(128), nullable=False)
    country = Column(String(8), nullable=False)
    monthly_price = Column(Float, nullable=False)
    eu_roaming_gb = Column(Float, nullable=False)
    intl_minutes = Column(Integer, nullable=False)


class Customer(Base):
    __tablename__ = "customers"

    customer_id = Column(String(32), primary_key=True)
    country = Column(String(8), nullable=False)
    segment = Column(String(32), nullable=False)


class Subscription(Base):
    __tablename__ = "subscriptions"

    subscription_id = Column(String(32), primary_key=True)
    customer_id = Column(String(32), ForeignKey("customers.customer_id"), nullable=False)
    plan_id = Column(String(32), ForeignKey("plans.plan_id"), nullable=False)
    status = Column(String(32), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)


class RoamingPurchase(Base):
    __tablename__ = "roaming_purchases"

    purchase_id = Column(String(32), primary_key=True)
    customer_id = Column(String(32), ForeignKey("customers.customer_id"), nullable=False)
    plan_id = Column(String(32), ForeignKey("plans.plan_id"), nullable=False)
    country = Column(String(8), nullable=False)
    purchase_date = Column(Date, nullable=False, index=True)
    revenue = Column(Float, nullable=False)


class AppEvent(Base):
    __tablename__ = "app_events"

    event_id = Column(String(32), primary_key=True)
    customer_id = Column(String(32), nullable=True)
    event_type = Column(String(64), nullable=False)
    event_ts = Column(DateTime(timezone=True), nullable=False)
    payload = Column(Text, nullable=True)


class DailyRoamingSales(Base):
    __tablename__ = "daily_roaming_sales"
    __table_args__ = (
        UniqueConstraint("date", "country", "plan_id", name="uq_daily_sales"),
    )

    id = Column(Integer, primary_key=True)
    date = Column(Date, nullable=False, index=True)
    country = Column(String(8), nullable=False)
    plan_id = Column(String(32), nullable=False)
    purchase_count = Column(Integer, nullable=False)
    unique_customers = Column(Integer, nullable=False)
    revenue = Column(Float, nullable=False)


class DailyAIMetrics(Base):
    __tablename__ = "daily_ai_metrics"

    date = Column(Date, primary_key=True)
    request_count = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    avg_latency_ms = Column(Float, default=0)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)


class EligibilityResult(Base):
    __tablename__ = "eligibility_results"

    id = Column(Integer, primary_key=True)
    customer_id = Column(String(32), nullable=False)
    destination = Column(String(64), nullable=False)
    eligible = Column(Boolean, nullable=False)
    reason = Column(Text, nullable=False)
    checked_at = Column(DateTime(timezone=True), default=utcnow)


class EntityRelationship(Base):
    __tablename__ = "entity_relationships"

    id = Column(Integer, primary_key=True)
    source_id = Column(String(64), nullable=False)
    source_type = Column(String(64), nullable=False)
    relationship = Column(String(64), nullable=False)
    target_id = Column(String(64), nullable=False)
    target_type = Column(String(64), nullable=False)


class Trace(Base):
    __tablename__ = "traces"

    id = Column(Integer, primary_key=True)
    trace_id = Column(String(64), unique=True, nullable=False, index=True)
    username = Column(String(64), nullable=False)
    route = Column(String(255), nullable=False)
    status = Column(String(64), nullable=False)
    retrieved_ids = Column(Text, nullable=True)
    model_version = Column(String(64), nullable=True)
    latency_ms = Column(Integer, nullable=False)
    error_status = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True)
    trace_id = Column(String(64), nullable=False, index=True)
    rating = Column(Integer, nullable=False)
    comment = Column(Text, nullable=True)
    username = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
