from fastapi import APIRouter, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.api import IngestJobResponse, JobStatusResponse
from app.schemas.email import EmailIngestPayload
from app.services.ingestion import ingest_email
from app.utils.errors import APIError

router = APIRouter()


@router.post(
    "/api/ingest",
    response_model=IngestJobResponse,
    summary="Ingest a new email",
    description="Validates schema, deduplicates by message_id, links thread, runs heuristics and async classification.",
)
async def ingest(payload: EmailIngestPayload, db: AsyncSession = Depends(get_db)):
    job, is_dup = await ingest_email(db, payload)
    return IngestJobResponse(
        job_id=job.id,
        status=job.status,
        duplicate=is_dup,
        email_id=job.email_id,
    )


@router.get(
    "/api/status/{job_id}",
    response_model=JobStatusResponse,
    summary="Check processing job status",
)
async def job_status(
    job_id: str = Path(..., example="a1b2c3d4-e5f6-7890-abcd-ef1234567890"),
    db: AsyncSession = Depends(get_db),
):
    from app.models.tables import ProcessingJob

    job = await db.get(ProcessingJob, job_id)
    if not job:
        raise APIError(404, "NOT_FOUND", f"Job {job_id} not found")
    return JobStatusResponse(
        job_id=job.id,
        status=job.status,
        email_id=job.email_id,
        error=job.error,
        created_at=job.created_at.isoformat() if job.created_at else None,
        completed_at=job.completed_at.isoformat() if job.completed_at else None,
    )
