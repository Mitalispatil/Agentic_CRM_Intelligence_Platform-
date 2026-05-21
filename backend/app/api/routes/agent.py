"""Autonomous agent endpoint stub."""

from fastapi import APIRouter, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.tables import Email
from app.utils.errors import APIError

router = APIRouter()


@router.post("/agent/dry-run/{email_id}", summary="Run agent in dry-run mode (plan only)")
async def agent_dry_run(
    email_id: int = Path(..., example=60, description="Email id (e.g. msg_060 escalation)"),
    db: AsyncSession = Depends(get_db),
):
    email = await db.get(Email, email_id)
    if not email:
        raise APIError(404, "NOT_FOUND", f"Email {email_id} not found")
    return {
        "email_id": email_id,
        "mode": "dry_run",
        "reasoning_trace": [
            {"step": "Thought", "content": "Agent module not yet implemented."},
            {"step": "Action", "content": "Would run tools: get_thread_history, search_knowledge_base, escalate_to_human"},
            {"step": "Observation", "content": f"Current classification: {email.classification_raw}"},
        ],
        "planned_actions": ["escalate_to_human"] if email.requires_human else ["draft_reply"],
    }
