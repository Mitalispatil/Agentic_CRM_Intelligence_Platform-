from pathlib import Path

from fastapi import APIRouter, Query

from app.config import settings
from app.services.stream import get_stream_status, start_stream, stop_stream

router = APIRouter()
DATASET = Path(settings.dataset_path)


@router.post("/api/stream/start", summary="Replay email-data-advanced.json as a stream")
async def stream_start(
    emails_per_sec: float = Query(2.0, ge=0.1, le=50, example=2.0, description="Emails per second"),
):
    if not DATASET.exists():
        from app.utils.errors import APIError

        raise APIError(404, "DATASET_NOT_FOUND", f"Dataset missing: {DATASET}")
    return start_stream(DATASET, emails_per_sec)


@router.get("/api/dataset/info")
async def dataset_info():
    import json

    if not DATASET.exists():
        from app.utils.errors import APIError

        raise APIError(404, "DATASET_NOT_FOUND", f"Dataset missing: {DATASET}")
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("emails") or data.get("data") or []
    threads = {e.get("thread_id") for e in data if isinstance(e, dict)}
    return {
        "path": str(DATASET),
        "email_count": len(data),
        "thread_count": len(threads),
        "schema_fields": ["message_id", "thread_id", "sender", "subject", "body", "timestamp"],
    }


@router.post("/api/stream/stop")
async def stream_stop():
    return stop_stream()


@router.get("/api/stream/status")
async def stream_status():
    return get_stream_status()
