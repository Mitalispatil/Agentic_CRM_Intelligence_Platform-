import enum
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ContactStatus(str, enum.Enum):
    VIP = "VIP"
    BLOCKED = "Blocked"
    ACTIVE = "Active"
    CHURNED = "Churned"


class ThreadStatus(str, enum.Enum):
    OPEN = "Open"
    RESOLVED = "Resolved"
    ESCALATED = "Escalated"
    IGNORED = "Ignored"


class EmailStatus(str, enum.Enum):
    RECEIVED = "Received"
    PROCESSING = "Processing"
    REPLIED = "Replied"
    ESCALATED = "Escalated"
    IGNORED = "Ignored"


class ActionType(str, enum.Enum):
    AUTO_REPLY = "Auto-Reply"
    ESCALATE = "Escalate"
    LEGAL_FLAG = "Legal-Flag"
    TICKET_CREATED = "Ticket-Created"
    IGNORED = "Ignored"


class Contact(Base):
    __tablename__ = "contacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str | None] = mapped_column(String(255))
    company: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32), default=ContactStatus.ACTIVE.value)
    account_value: Mapped[float] = mapped_column(Float, default=0.0)
    churn_risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    subscription_tier: Mapped[str | None] = mapped_column(String(64))
    billing_status: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_contact_at: Mapped[datetime | None] = mapped_column(DateTime)

    threads: Mapped[list["Thread"]] = relationship(back_populates="contact")


class Thread(Base):
    __tablename__ = "threads"
    __table_args__ = (UniqueConstraint("thread_id", name="uq_thread_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    thread_id: Mapped[str] = mapped_column(String(128), index=True)
    subject: Mapped[str | None] = mapped_column(String(512))
    sender_email: Mapped[str] = mapped_column(String(255), index=True)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    status: Mapped[str] = mapped_column(String(32), default=ThreadStatus.OPEN.value)
    assigned_to: Mapped[str | None] = mapped_column(String(128))
    priority_score: Mapped[int] = mapped_column(Integer, default=0)

    emails: Mapped[list["Email"]] = relationship(back_populates="thread", order_by="Email.timestamp")
    contact_id: Mapped[int | None] = mapped_column(ForeignKey("contacts.id"))
    contact: Mapped["Contact | None"] = relationship(back_populates="threads")


class Email(Base):
    __tablename__ = "emails"
    __table_args__ = (
        UniqueConstraint("message_id", name="uq_message_id"),
        Index("ix_emails_sender_timestamp", "sender", "timestamp"),
        Index("ix_emails_thread_timestamp", "thread_fk_id", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    thread_fk_id: Mapped[int] = mapped_column(ForeignKey("threads.id"), index=True)
    message_id: Mapped[str] = mapped_column(String(128), index=True)
    sender: Mapped[str] = mapped_column(String(255), index=True)
    subject: Mapped[str | None] = mapped_column(String(512))
    body: Mapped[str | None] = mapped_column(Text)
    body_truncated: Mapped[bool] = mapped_column(Boolean, default=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime, index=True)
    sentiment_score: Mapped[float | None] = mapped_column(Float)
    category: Mapped[str | None] = mapped_column(String(64))
    urgency: Mapped[str | None] = mapped_column(String(32))
    requires_human: Mapped[bool | None] = mapped_column(Boolean)
    confidence: Mapped[float | None] = mapped_column(Float)
    raw_entities: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(32), default=EmailStatus.RECEIVED.value)
    heuristic_flags: Mapped[dict | None] = mapped_column(JSON)
    classification_raw: Mapped[dict | None] = mapped_column(JSON)
    priority_score: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    thread: Mapped["Thread"] = relationship(back_populates="emails")
    actions: Mapped[list["Action"]] = relationship(back_populates="email")


class Action(Base):
    __tablename__ = "actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email_id: Mapped[int] = mapped_column(ForeignKey("emails.id"), index=True)
    agent_reasoning_log: Mapped[dict | list | None] = mapped_column(JSON)
    action_type: Mapped[str] = mapped_column(String(64))
    proposed_content: Mapped[str | None] = mapped_column(Text)
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    approved_by: Mapped[str | None] = mapped_column(String(128))
    executed_at: Mapped[datetime | None] = mapped_column(DateTime)

    email: Mapped["Email"] = relationship(back_populates="actions")


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_doc: Mapped[str] = mapped_column(String(128), index=True)
    chunk_text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class WebIntelligenceCache(Base):
    __tablename__ = "web_intelligence_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_url: Mapped[str] = mapped_column(String(512))
    target_entity: Mapped[str] = mapped_column(String(128), index=True)
    scraped_data: Mapped[dict | None] = mapped_column(JSON)
    scraped_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime)


class AuditLog(Base):
    __tablename__ = "audit_log"
    __table_args__ = (Index("ix_audit_entity", "entity_type", "entity_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(64))
    entity_id: Mapped[int] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String(128))
    performed_by: Mapped[str] = mapped_column(String(128), default="agent")
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    diff: Mapped[dict | None] = mapped_column(JSON)


class ProcessingJob(Base):
    __tablename__ = "processing_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    email_id: Mapped[int | None] = mapped_column(ForeignKey("emails.id"))
    status: Mapped[str] = mapped_column(String(32), default="pending")
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)


class SentimentSnapshot(Base):
    """Per-email sentiment for efficient trend queries."""

    __tablename__ = "sentiment_snapshots"
    __table_args__ = (Index("ix_sentiment_sender_ts", "sender_email", "recorded_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sender_email: Mapped[str] = mapped_column(String(255), index=True)
    email_id: Mapped[int] = mapped_column(ForeignKey("emails.id"))
    sentiment_score: Mapped[float] = mapped_column(Float)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, index=True)
