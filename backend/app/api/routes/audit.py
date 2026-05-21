from fastapi import APIRouter, Depends, Path
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.tables import AuditLog

router = APIRouter()


@router.get("/audit/{entity_type}/{entity_id}", summary="Audit history for an entity")
async def get_audit(
    entity_type: str = Path(..., example="email"),
    entity_id: int = Path(..., example=6),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AuditLog)
        .where(AuditLog.entity_type == entity_type, AuditLog.entity_id == entity_id)
        .order_by(AuditLog.timestamp.desc())
    )
    logs = result.scalars().all()
    return [
        {
            "id": l.id,
            "action": l.action,
            "performed_by": l.performed_by,
            "timestamp": l.timestamp.isoformat(),
            "diff": l.diff,
        }
        for l in logs
    ]
