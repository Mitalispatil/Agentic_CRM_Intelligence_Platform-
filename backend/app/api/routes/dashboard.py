from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.tables import Email

router = APIRouter()


@router.get("/dashboard/stats")
async def dashboard_stats(db: AsyncSession = Depends(get_db)):
    total = (await db.execute(select(func.count(Email.id)))).scalar() or 0
    pending = (
        await db.execute(
            select(func.count(Email.id)).where(
                Email.requires_human.is_(True),
                Email.status.notin_(["Ignored", "Replied"]),
            )
        )
    ).scalar() or 0
    replied = (await db.execute(select(func.count(Email.id)).where(Email.status == "Replied"))).scalar() or 0
    escalated = (await db.execute(select(func.count(Email.id)).where(Email.status == "Escalated"))).scalar() or 0
    critical = (await db.execute(select(func.count(Email.id)).where(Email.urgency == "Critical"))).scalar() or 0
    spam = (await db.execute(select(func.count(Email.id)).where(Email.category == "Spam"))).scalar() or 0
    auto_replied = (
        await db.execute(select(func.count(Email.id)).where(Email.status == "Replied", Email.requires_human.is_(False)))
    ).scalar() or 0

    return {
        "total": total,
        "pending_human": pending,
        "replied": replied,
        "auto_replied": auto_replied,
        "escalated": escalated,
        "critical": critical,
        "spam": spam,
    }
