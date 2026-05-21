from datetime import datetime

from fastapi import APIRouter, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.tables import AuditLog, Email, EmailStatus
from app.schemas.api import ReplyPayload, ReplyResponse
from app.utils.errors import APIError

router = APIRouter()


@router.post(
    "/respond/{email_id}",
    response_model=ReplyResponse,
    summary="Send a manual reply",
)
async def send_reply(
    email_id: int = Path(..., example=6, description="Database email id"),
    payload: ReplyPayload = ...,
    db: AsyncSession = Depends(get_db),
):
    email = await db.get(Email, email_id)
    if not email:
        raise APIError(404, "NOT_FOUND", f"Email {email_id} not found")
    email.status = EmailStatus.REPLIED.value
    db.add(
        AuditLog(
            entity_type="email",
            entity_id=email_id,
            action="manual_reply_sent",
            performed_by=payload.sent_by,
            diff={"reply_preview": payload.body[:200]},
        )
    )
    return ReplyResponse(
        email_id=email_id,
        status="Replied",
        sent_at=datetime.utcnow().isoformat(),
    )
