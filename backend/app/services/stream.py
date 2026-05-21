import asyncio
import json
from pathlib import Path

from app.config import settings
from app.database import AsyncSessionLocal
from app.schemas.email import EmailIngestPayload
from app.services.ingestion import ingest_email

_stream_task: asyncio.Task | None = None
_stream_status = {"running": False, "processed": 0, "total": 0, "errors": []}


async def replay_dataset(dataset_path: Path, emails_per_sec: float | None = None) -> None:
    global _stream_task, _stream_status
    rate = emails_per_sec or settings.stream_emails_per_sec
    delay = 1.0 / max(rate, 0.1)

    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")

    with open(dataset_path, encoding="utf-8") as f:
        emails = json.load(f)
    if isinstance(emails, dict):
        emails = emails.get("emails", emails.get("data", []))
    if not isinstance(emails, list):
        raise ValueError("Dataset must be a JSON array of email objects")

    _stream_status = {"running": True, "processed": 0, "total": len(emails), "errors": []}

    for item in emails:
        if not _stream_status["running"]:
            break
        try:
            payload = EmailIngestPayload(**item)
            async with AsyncSessionLocal() as session:
                await ingest_email(session, payload)
                await session.commit()
            _stream_status["processed"] += 1
        except Exception as e:
            _stream_status["errors"].append({"message_id": item.get("message_id"), "error": str(e)})
        await asyncio.sleep(delay)

    _stream_status["running"] = False


def start_stream(dataset_path: Path, emails_per_sec: float | None = None) -> dict:
    global _stream_task, _stream_status
    if _stream_status.get("running"):
        return {"message": "Stream already running", **_stream_status}
    _stream_task = asyncio.create_task(replay_dataset(dataset_path, emails_per_sec))
    return {"message": "Stream started", "emails_per_sec": emails_per_sec or settings.stream_emails_per_sec}


def stop_stream() -> dict:
    _stream_status["running"] = False
    return {"message": "Stream stop requested", **_stream_status}


def get_stream_status() -> dict:
    return dict(_stream_status)
