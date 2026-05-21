from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.tables import Action, Contact, Email, Thread
from app.utils.errors import APIError

router = APIRouter()


@router.get(
    "/threads/{contact_email}",
    summary="Full threads for a contact",
)
async def get_threads_by_contact(
    contact_email: str = Path(..., example="bob.jones@enterprise.net"),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Thread)
        .where(Thread.sender_email == contact_email)
        .options(selectinload(Thread.emails).selectinload(Email.actions))
        .order_by(Thread.last_updated_at.desc())
    )
    threads = result.scalars().all()
    if not threads:
        raise APIError(404, "NOT_FOUND", f"No threads for {contact_email}")

    contact = (await db.execute(select(Contact).where(Contact.email == contact_email))).scalar_one_or_none()

    def serialize_thread(t: Thread) -> dict:
        return {
            "thread_id": t.thread_id,
            "subject": t.subject,
            "status": t.status,
            "priority_score": t.priority_score,
            "emails": [
                {
                    "id": e.id,
                    "message_id": e.message_id,
                    "sender": e.sender,
                    "subject": e.subject,
                    "body": e.body,
                    "timestamp": e.timestamp.isoformat(),
                    "sentiment_score": e.sentiment_score,
                    "category": e.category,
                    "urgency": e.urgency,
                    "requires_human": e.requires_human,
                    "confidence": e.confidence,
                    "raw_entities": e.raw_entities,
                    "status": e.status,
                    "classification": e.classification_raw,
                    "actions": [
                        {
                            "id": a.id,
                            "action_type": a.action_type,
                            "proposed_content": a.proposed_content,
                            "agent_reasoning_log": a.agent_reasoning_log,
                            "is_approved": a.is_approved,
                        }
                        for a in e.actions
                    ],
                }
                for e in sorted(t.emails, key=lambda x: x.timestamp)
            ],
        }

    return {
        "contact": {
            "email": contact.email if contact else contact_email,
            "name": contact.name if contact else None,
            "status": contact.status if contact else "Active",
            "account_value": contact.account_value if contact else 0,
            "churn_risk_score": contact.churn_risk_score if contact else 0,
        },
        "threads": [serialize_thread(t) for t in threads],
    }


@router.get("/emails", summary="List emails for inbox (filterable)")
async def list_emails(
    tab: str = Query(
        "all",
        example="needs_human",
        description="all | needs_human | auto_replied | escalated | spam",
    ),
    search: str | None = Query(None, example="refund"),
    db: AsyncSession = Depends(get_db),
):
    q = select(Email).order_by(Email.timestamp.desc())
    if tab == "needs_human":
        q = q.where(Email.requires_human.is_(True), Email.status != "Ignored")
    elif tab == "auto_replied":
        q = q.where(Email.status == "Replied", Email.requires_human.is_(False))
    elif tab == "escalated":
        q = q.where(Email.status == "Escalated")
    elif tab == "spam":
        q = q.where(Email.category == "Spam")
    if search:
        pattern = f"%{search}%"
        q = q.where(or_(Email.subject.ilike(pattern), Email.body.ilike(pattern)))

    emails = (await db.execute(q.limit(200))).scalars().all()
    return [
        {
            "id": e.id,
            "message_id": e.message_id,
            "thread_id": e.thread_fk_id,
            "sender": e.sender,
            "subject": e.subject,
            "body_preview": (e.body or "")[:200],
            "timestamp": e.timestamp.isoformat(),
            "sentiment_score": e.sentiment_score,
            "category": e.category,
            "urgency": e.urgency,
            "requires_human": e.requires_human,
            "status": e.status,
            "confidence": e.confidence,
        }
        for e in emails
    ]
