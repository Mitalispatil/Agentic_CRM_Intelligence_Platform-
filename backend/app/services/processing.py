import asyncio
from datetime import datetime

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.tables import Action, ActionType, Email, EmailStatus, ProcessingJob, Thread
from app.services.classifier import classify_email
from app.services.sentiment import check_sender_negative_streak, record_sentiment


_processing_tasks: dict[str, asyncio.Task] = {}


async def process_email_job(job_id: str, email_id: int) -> None:
    async with AsyncSessionLocal() as session:
        try:
            email = await session.get(Email, email_id)
            if not email:
                return
            thread = await session.get(Thread, email.thread_fk_id)
            thread_emails = (
                await session.execute(
                    select(Email).where(Email.thread_fk_id == email.thread_fk_id).order_by(Email.timestamp)
                )
            ).scalars().all()

            thread_msgs = [
                {
                    "sender": e.sender,
                    "subject": e.subject,
                    "body": e.body,
                    "timestamp": e.timestamp.isoformat(),
                }
                for e in thread_emails
            ]

            classification = await classify_email(
                email.sender,
                email.subject or "",
                email.body or "",
                thread_msgs,
                email.heuristic_flags,
            )

            email.category = classification.category
            email.sentiment_score = classification.sentiment_score
            email.urgency = classification.urgency
            email.requires_human = classification.requires_human
            email.confidence = classification.confidence
            email.raw_entities = classification.detected_entities
            email.classification_raw = classification.model_dump()
            email.status = EmailStatus.ESCALATED.value if classification.requires_human else EmailStatus.RECEIVED.value

            await record_sentiment(session, email.sender, email.id, classification.sentiment_score)

            if await check_sender_negative_streak(session, email.sender):
                classification.requires_human = True
                email.requires_human = True
                email.status = EmailStatus.ESCALATED.value

            if classification.requires_human:
                session.add(
                    Action(
                        email_id=email.id,
                        action_type=ActionType.ESCALATE.value,
                        proposed_content=classification.escalation_reason,
                        agent_reasoning_log={"note": "Escalated after LLM classification"},
                    )
                )
            elif classification.suggested_reply and classification.urgency != "Critical":
                session.add(
                    Action(
                        email_id=email.id,
                        action_type=ActionType.AUTO_REPLY.value,
                        proposed_content=classification.suggested_reply,
                        is_approved=False,
                    )
                )

            if thread and classification.requires_human:
                thread.status = "Escalated"

            job = await session.get(ProcessingJob, job_id)
            if job:
                job.status = "completed"
                job.completed_at = datetime.utcnow()

            await session.commit()
        except Exception as exc:
            async with AsyncSessionLocal() as err_session:
                job = await err_session.get(ProcessingJob, job_id)
                if job:
                    job.status = "failed"
                    job.error = str(exc)
                    await err_session.commit()


def schedule_email_processing(job_id: str, email_id: int) -> None:
    task = asyncio.create_task(process_email_job(job_id, email_id))
    _processing_tasks[job_id] = task
