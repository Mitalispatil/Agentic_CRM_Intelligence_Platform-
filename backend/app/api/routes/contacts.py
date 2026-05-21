from fastapi import APIRouter, Depends, Path
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.tables import AuditLog, Contact, Thread
from app.schemas.api import ContactStatusResponse, ContactStatusUpdate
from app.utils.errors import APIError

router = APIRouter()


@router.get(
    "/contacts/{email}",
    summary="Get contact CRM profile",
)
async def get_contact(
    email: str = Path(..., example="bob.jones@enterprise.net"),
    db: AsyncSession = Depends(get_db),
):
    contact = (await db.execute(select(Contact).where(Contact.email == email))).scalar_one_or_none()
    if not contact:
        raise APIError(404, "NOT_FOUND", f"Contact {email} not found")
    threads = (await db.execute(select(Thread).where(Thread.sender_email == email))).scalars().all()
    return {
        "email": contact.email,
        "name": contact.name,
        "company": contact.company,
        "status": contact.status,
        "account_value": contact.account_value,
        "churn_risk_score": contact.churn_risk_score,
        "subscription_tier": contact.subscription_tier,
        "billing_status": contact.billing_status,
        "open_threads": len([t for t in threads if t.status == "Open"]),
    }


@router.patch(
    "/contacts/{email}/status",
    response_model=ContactStatusResponse,
    summary="Update contact status",
)
async def update_contact_status(
    email: str = Path(..., example="karen.w@retail-co.com"),
    body: ContactStatusUpdate = ...,
    db: AsyncSession = Depends(get_db),
):
    contact = (await db.execute(select(Contact).where(Contact.email == email))).scalar_one_or_none()
    if not contact:
        raise APIError(404, "NOT_FOUND", f"Contact {email} not found")
    old = contact.status
    contact.status = body.status
    db.add(
        AuditLog(
            entity_type="contact",
            entity_id=contact.id,
            action="status_updated",
            performed_by="user",
            diff={"from": old, "to": body.status},
        )
    )
    return ContactStatusResponse(email=email, status=contact.status)
