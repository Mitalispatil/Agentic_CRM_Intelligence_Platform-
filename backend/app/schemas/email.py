from datetime import datetime, timedelta
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EmailIngestPayload(BaseModel):
    """Body for POST /api/ingest — matches email-data-advanced.json."""

    message_id: str = Field(..., description="Unique message identifier", examples=["msg_001"])
    thread_id: str = Field(..., description="Conversation thread key", examples=["thread_alice_pricing"])
    sender: str = Field(..., description="Sender email address")
    subject: str | None = Field(None, description="Email subject line")
    body: str | None = Field(None, description="Plain-text email body")
    timestamp: datetime | str = Field(..., description="ISO 8601 timestamp, e.g. 2023-10-01T09:00:00Z")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "message_id": "msg_001",
                "thread_id": "thread_alice_pricing",
                "sender": "alice.smith@greenlight-npo.org",
                "subject": "Question about pricing",
                "body": (
                    "Hi, I was looking at your enterprise plan. Do you offer discounts for non-profits? "
                    "We are a registered 501(c)(3) and work with underserved communities."
                ),
                "timestamp": "2023-10-01T09:00:00Z",
            },
            "examples": [
                {
                    "message_id": "msg_001",
                    "thread_id": "thread_alice_pricing",
                    "sender": "alice.smith@greenlight-npo.org",
                    "subject": "Question about pricing",
                    "body": "Hi, I was looking at your enterprise plan. Do you offer discounts for non-profits?",
                    "timestamp": "2023-10-01T09:00:00Z",
                },
                {
                    "message_id": "msg_052",
                    "thread_id": "thread_gdpr_001",
                    "sender": "marcus.del@fintech-startup.co",
                    "subject": "Data Export: GDPR Right to Portability Request",
                    "body": (
                        "Under GDPR Article 20, I am formally requesting a complete export of all personal data "
                        "your platform holds about me. Please provide this within the statutory 30-day window."
                    ),
                    "timestamp": "2023-10-17T08:00:00Z",
                },
                {
                    "message_id": "msg_002",
                    "thread_id": "thread_bob_outage",
                    "sender": "bob.jones@enterprise.net",
                    "subject": "URGENT: Production System Down",
                    "body": (
                        "Our production server is not responding. We need support immediately. "
                        "This is a P0 incident."
                    ),
                    "timestamp": "2023-10-01T09:15:00Z",
                },
            ],
        }
    )

    @field_validator("timestamp", mode="before")
    @classmethod
    def parse_timestamp(cls, v: Any) -> datetime:
        if isinstance(v, datetime):
            dt = v
        elif isinstance(v, str):
            from dateutil import parser

            dt = parser.parse(v)
        else:
            raise ValueError("Invalid timestamp")
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None) - (dt.utcoffset() or timedelta(0))
        return dt


class ClassificationOutput(BaseModel):
    category: str
    sentiment: str
    sentiment_score: float = Field(ge=-1.0, le=1.0)
    urgency: str
    requires_human: bool
    escalation_reason: str | None = None
    suggested_reply: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    detected_entities: dict[str, list[str]] = Field(
        default_factory=lambda: {
            "order_ids": [],
            "ticket_ids": [],
            "monetary_amounts": [],
            "deadlines": [],
            "products_mentioned": [],
        }
    )
    conflict_resolution: str | None = None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "category": "Complaint",
                "sentiment": "Negative",
                "sentiment_score": -0.75,
                "urgency": "High",
                "requires_human": True,
                "escalation_reason": "Public review / churn threat",
                "suggested_reply": None,
                "confidence": 0.9,
                "detected_entities": {
                    "order_ids": ["#88271"],
                    "ticket_ids": [],
                    "monetary_amounts": [],
                    "deadlines": [],
                    "products_mentioned": [],
                },
                "conflict_resolution": None,
            }
        }
    )
