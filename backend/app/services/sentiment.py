from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.tables import Email, SentimentSnapshot


async def record_sentiment(session: AsyncSession, sender: str, email_id: int, score: float) -> None:
    session.add(
        SentimentSnapshot(
            sender_email=sender,
            email_id=email_id,
            sentiment_score=score,
            recorded_at=datetime.utcnow(),
        )
    )


async def get_sentiment_trend(
    session: AsyncSession, sender: str | None = None, days: int = 30
) -> dict:
    since = datetime.utcnow() - timedelta(days=days)
    q = select(SentimentSnapshot).where(SentimentSnapshot.recorded_at >= since)
    if sender:
        q = q.where(SentimentSnapshot.sender_email == sender)
    q = q.order_by(SentimentSnapshot.recorded_at)
    result = await session.execute(q)
    snapshots = result.scalars().all()

    points = [
        {
            "date": s.recorded_at.isoformat(),
            "sentiment_score": s.sentiment_score,
            "sender": s.sender_email,
        }
        for s in snapshots
    ]

    deterioration_alert = None
    if sender and len(snapshots) >= 3:
        last_three = [s.sentiment_score for s in snapshots[-3:]]
        if all(sc < -0.3 for sc in last_three):
            deterioration_alert = {
                "sender": sender,
                "message": "3+ consecutive negative emails — escalation recommended",
                "scores": last_three,
            }

    # Moving average (window=5)
    scores = [p["sentiment_score"] for p in points]
    moving_avg = []
    window = 5
    for i in range(len(scores)):
        window_scores = scores[max(0, i - window + 1) : i + 1]
        moving_avg.append(round(sum(window_scores) / len(window_scores), 3))

    return {
        "sender": sender or "global",
        "days": days,
        "points": points,
        "moving_average": moving_avg,
        "deterioration_alert": deterioration_alert,
    }


async def check_sender_negative_streak(session: AsyncSession, sender: str) -> bool:
    result = await session.execute(
        select(Email.sentiment_score)
        .where(Email.sender == sender, Email.sentiment_score.isnot(None))
        .order_by(Email.timestamp.desc())
        .limit(3)
    )
    scores = [r[0] for r in result.all()]
    return len(scores) >= 3 and all(s < -0.3 for s in scores)
