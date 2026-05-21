"""Request/response models with OpenAPI examples for Swagger UI."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# --- POST /api/ingest ---
class IngestJobResponse(BaseModel):
    job_id: str
    status: str
    duplicate: bool
    email_id: int | None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "job_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                "status": "pending",
                "duplicate": False,
                "email_id": 42,
            }
        }
    )


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    email_id: int | None
    error: str | None
    created_at: str | None
    completed_at: str | None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "job_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
                "status": "completed",
                "email_id": 42,
                "error": None,
                "created_at": "2023-10-01T09:00:00",
                "completed_at": "2023-10-01T09:00:02",
            }
        }
    )


# --- POST /respond/{email_id} ---
class ReplyPayload(BaseModel):
    body: str = Field(..., description="Reply text to send")
    sent_by: str = Field(default="user", description="Actor sending the reply")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "body": "Thank you for contacting us. We've escalated your request to our billing team.",
                "sent_by": "user",
            }
        }
    )


class ReplyResponse(BaseModel):
    email_id: int
    status: str
    sent_at: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email_id": 6,
                "status": "Replied",
                "sent_at": "2023-10-10T12:00:00",
            }
        }
    )


# --- PATCH /drafts/{id} ---
class DraftUpdate(BaseModel):
    content: str = Field(..., description="Edited auto-reply draft text")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "content": (
                    "We sincerely apologize for the delay. A specialist will review your refund "
                    "request under our policy within 24 hours."
                )
            }
        }
    )


class DraftUpdateResponse(BaseModel):
    id: int
    proposed_content: str | None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": 3,
                "proposed_content": "We sincerely apologize for the delay...",
            }
        }
    )


class ApproveDraftResponse(BaseModel):
    draft_id: int
    status: str
    email_id: int

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"draft_id": 3, "status": "sent", "email_id": 6}
        }
    )


# --- PATCH /contacts/{email}/status ---
class ContactStatusUpdate(BaseModel):
    status: str = Field(..., description="VIP | Blocked | Active | Churned")

    model_config = ConfigDict(
        json_schema_extra={"example": {"status": "VIP"}}
    )


class ContactStatusResponse(BaseModel):
    email: str
    status: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"email": "bob.jones@enterprise.net", "status": "VIP"}
        }
    )


# --- Stream ---
class StreamStartResponse(BaseModel):
    message: str
    emails_per_sec: float

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"message": "Stream started", "emails_per_sec": 2.0}
        }
    )


class ErrorEnvelope(BaseModel):
    error_code: str
    message: str
    details: dict | list | None = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "error_code": "VALIDATION_ERROR",
                "message": "Malformed email payload",
                "details": [{"loc": ["body", "message_id"], "msg": "field required"}],
            }
        }
    )
