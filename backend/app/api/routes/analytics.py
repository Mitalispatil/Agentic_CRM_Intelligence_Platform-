from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.tables import Email
from app.services.sentiment import get_sentiment_trend

router = APIRouter()


@router.get("/analytics/sentiment-trend", summary="Sentiment time series per sender or global")
async def sentiment_trend(
    sender: str | None = Query(None, example="karen.w@retail-co.com"),
    days: int = Query(30, ge=1, le=365, example=30),
    db: AsyncSession = Depends(get_db),
):
    return await get_sentiment_trend(db, sender, days)


@router.get("/analytics/category-breakdown")
async def category_breakdown(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(days=days)
    result = await db.execute(
        select(Email.category, func.count(Email.id))
        .where(Email.timestamp >= since, Email.category.isnot(None))
        .group_by(Email.category)
    )
    rows = result.all()
    return {"days": days, "breakdown": {cat or "Unknown": count for cat, count in rows}}


@router.get("/analytics/response-heatmap")
async def response_heatmap(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(func.strftime("%H", Email.timestamp), func.count(Email.id))
        .where(Email.status == "Replied")
        .group_by(func.strftime("%H", Email.timestamp))
    )
    hours = {str(h).zfill(2): 0 for h in range(24)}
    for hour, count in result.all():
        if hour:
            hours[hour.zfill(2)] = count
    return {"heatmap": [{"hour": h, "count": hours[h]} for h in sorted(hours)]}


@router.get("/analytics/at-risk")
async def at_risk_accounts(db: AsyncSession = Depends(get_db)):
    from app.services.sentiment import get_sentiment_trend

    since = datetime.utcnow() - timedelta(hours=48)
    result = await db.execute(
        select(Email.sender, func.count(Email.id), func.avg(Email.sentiment_score))
        .where(Email.timestamp < since, Email.status.in_(["Received", "Processing", "Escalated"]))
        .group_by(Email.sender)
    )
    stale = [{"sender": r[0], "unresolved_count": r[1], "avg_sentiment": r[2]} for r in result.all()]

    negative_senders = []
    senders = (await db.execute(select(Email.sender).distinct())).scalars().all()
    for s in senders[:50]:
        trend = await get_sentiment_trend(db, s, 30)
        if trend.get("deterioration_alert"):
            negative_senders.append(trend["deterioration_alert"])

    return {"stale_threads_48h": stale, "sentiment_deterioration": negative_senders}


@router.get("/analytics/agent-performance")
async def agent_performance(db: AsyncSession = Depends(get_db)):
    total = (await db.execute(select(func.count(Email.id)).where(Email.category != "Spam"))).scalar() or 1
    escalated = (
        await db.execute(select(func.count(Email.id)).where(Email.requires_human.is_(True)))
    ).scalar() or 0
    auto = (
        await db.execute(
            select(func.count(Email.id)).where(Email.requires_human.is_(False), Email.category != "Spam")
        )
    ).scalar() or 0
    avg_conf = (
        await db.execute(select(func.avg(Email.confidence)).where(Email.confidence.isnot(None)))
    ).scalar() or 0
    return {
        "auto_reply_rate": round(auto / total, 3),
        "escalation_rate": round(escalated / total, 3),
        "average_confidence": round(float(avg_conf), 3),
    }
