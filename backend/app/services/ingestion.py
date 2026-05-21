import re
import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.tables import AuditLog, Contact, Email, EmailStatus, ProcessingJob, Thread, ThreadStatus
from app.schemas.email import EmailIngestPayload
from app.services.heuristics import run_heuristics
from app.services.processing import schedule_email_processing
from app.utils.errors import APIError


def sanitize_body(body: str | None) -> tuple[str, bool]:
    if body is None:
        return "", False
    text = re.sub(r"<[^>]+>", " ", body)
    text = re.sub(r"&nbsp;|&amp;|&lt;|&gt;", " ", text, flags=re.I)
    text = " ".join(text.split())
    truncated = False
    if len(text) > settings.max_body_chars:
        text = text[: settings.max_body_chars]
        truncated = True
    return text, truncated


async def ensure_contact(session: AsyncSession, email: str, name: str | None = None) -> Contact:
    result = await session.execute(select(Contact).where(Contact.email == email))
    contact = result.scalar_one_or_none()
    if contact:
        contact.last_contact_at = datetime.utcnow()
        return contact
    contact = Contact(email=email, name=name, status="Active")
    session.add(contact)
    await session.flush()
    return contact


async def get_or_create_thread(
    session: AsyncSession, thread_id: str, sender: str, subject: str | None, ts: datetime
) -> Thread:
    result = await session.execute(select(Thread).where(Thread.thread_id == thread_id))
    thread = result.scalar_one_or_none()
    if thread:
        if ts > thread.last_updated_at:
            thread.last_updated_at = ts
        if subject and not thread.subject:
            thread.subject = subject
        return thread
    thread = Thread(
        thread_id=thread_id,
        sender_email=sender,
        subject=subject or "(no subject)",
        first_seen_at=ts,
        last_updated_at=ts,
        status=ThreadStatus.OPEN.value,
    )
    session.add(thread)
    await session.flush()
    return thread


async def ingest_email(session: AsyncSession, payload: EmailIngestPayload) -> tuple[ProcessingJob, bool]:
    """Returns (job, is_duplicate)."""
    existing = await session.execute(select(Email).where(Email.message_id == payload.message_id))
    if existing.scalar_one_or_none():
        job = ProcessingJob(
            id=str(uuid.uuid4()),
            status="duplicate",
            error="message_id already ingested",
        )
        session.add(job)
        return job, True

    ts = payload.timestamp if isinstance(payload.timestamp, datetime) else datetime.utcnow()
    body, truncated = sanitize_body(payload.body)
    subject = (payload.subject or "").strip() or "(no subject)"

    heur = run_heuristics(payload.sender, subject, body)

    await ensure_contact(session, payload.sender)
    thread = await get_or_create_thread(session, payload.thread_id, payload.sender, subject, ts)
    thread.priority_score = max(thread.priority_score, heur.priority_score)

    email = Email(
        thread_fk_id=thread.id,
        message_id=payload.message_id,
        sender=payload.sender,
        subject=subject,
        body=body or "(empty body)",
        body_truncated=truncated,
        timestamp=ts,
        heuristic_flags={
            "spam": heur.is_spam,
            "internal": heur.is_internal,
            "security": heur.is_security,
            **(heur.flags or {}),
        },
        priority_score=heur.priority_score,
        status=EmailStatus.PROCESSING.value if not heur.is_spam else EmailStatus.IGNORED.value,
    )
    session.add(email)
    await session.flush()

    session.add(
        AuditLog(
            entity_type="email",
            entity_id=email.id,
            action="ingested",
            performed_by="system",
            diff={"message_id": payload.message_id, "duplicate": False},
        )
    )

    job = ProcessingJob(id=str(uuid.uuid4()), email_id=email.id, status="pending")
    session.add(job)
    await session.flush()

    if heur.is_spam:
        email.category = "Spam"
        email.status = EmailStatus.IGNORED.value
        job.status = "completed"
        return job, False

    if heur.is_internal:
        email.category = "Internal"
        email.status = EmailStatus.IGNORED.value
        job.status = "completed"
        return job, False

    schedule_email_processing(job.id, email.id)
    return job, False
