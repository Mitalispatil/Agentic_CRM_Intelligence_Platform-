from datetime import datetime

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.tables import Action, AuditLog, Email, EmailStatus
from app.schemas.api import ApproveDraftResponse, DraftUpdate, DraftUpdateResponse
from app.utils.errors import APIError

router = APIRouter()


@router.patch(
    "/drafts/{draft_id}",
    response_model=DraftUpdateResponse,
    summary="Edit a proposed auto-reply draft",
)
async def edit_draft(
    draft_id: int = Path(..., example=3, description="Action/draft id"),
    body: DraftUpdate = ...,
    db: AsyncSession = Depends(get_db),
):
    action = await db.get(Action, draft_id)
    if not action:
        raise APIError(404, "NOT_FOUND", f"Draft {draft_id} not found")
    action.proposed_content = body.content
    return DraftUpdateResponse(id=draft_id, proposed_content=action.proposed_content)


@router.post(
    "/drafts/{draft_id}/approve",
    response_model=ApproveDraftResponse,
    summary="Approve and send draft",
)
async def approve_draft(
    draft_id: int = Path(..., example=3),
    approved_by: str = Query("user", example="user", description="User approving the draft"),
    db: AsyncSession = Depends(get_db),
):
    action = await db.get(Action, draft_id)
    if not action:
        raise APIError(404, "NOT_FOUND", f"Draft {draft_id} not found")
    email = await db.get(Email, action.email_id)
    if not email:
        raise APIError(404, "NOT_FOUND", "Associated email not found")
    if email.urgency == "Critical" or (
        email.category in ("Spam", "Legal") and "gdpr" not in (email.body or "").lower()
    ):
        if "ransomware" in (email.body or "").lower() or "btc" in (email.body or "").lower():
            raise APIError(403, "FORBIDDEN", "Cannot auto-reply to security/legal threats")

    action.is_approved = True
    action.approved_by = approved_by
    action.executed_at = datetime.utcnow()
    email.status = EmailStatus.REPLIED.value
    db.add(
        AuditLog(
            entity_type="action",
            entity_id=action.id,
            action="draft_approved_sent",
            performed_by=approved_by,
            diff={"email_id": email.id},
        )
    )
    return ApproveDraftResponse(draft_id=draft_id, status="sent", email_id=email.id)
