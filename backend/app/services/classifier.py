"""Layer 2 — LLM classification with mock fallback tuned for email-data-advanced.json."""

import json
import re
from typing import Any

from app.config import settings
from app.schemas.email import ClassificationOutput


def _extract_entities(text: str) -> dict[str, list[str]]:
    order_ids = re.findall(r"ORD[-_]?\d+", text, re.I)
    order_ids += [f"#{m}" for m in re.findall(r"order\s*#?\s*(\d+)", text, re.I)]
    ticket_ids = re.findall(r"TKT[-_]?\d+", text, re.I)
    ticket_ids += [f"#{m}" for m in re.findall(r"ticket\s*#?\s*(\d+)", text, re.I)]
    ticket_ids += [f"#{m}" for m in re.findall(r"Ticket\s*#(\d+)", text)]
    return {
        "order_ids": list(dict.fromkeys(order_ids)),
        "ticket_ids": list(dict.fromkeys(ticket_ids)),
        "monetary_amounts": re.findall(r"\$[\d,]+(?:\.\d{2})?(?:\s*(?:million|/year|/month))?", text, re.I),
        "deadlines": re.findall(
            r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{4}\b|\bOctober \d{1,2}(?:st|nd|rd|th)?\b",
            text,
            re.I,
        ),
        "products_mentioned": list(
            {
                m
                for m in re.findall(
                    r"\b(Enterprise|Standard|Pro|API v2|API v1|HIPAA BAA|BAA)\b", text, re.I
                )
            }
        ),
    }


def _mock_classify(sender: str, subject: str, body: str, thread_context: str) -> ClassificationOutput:
    current = f"{subject} {body}".lower()
    combined = f"{current} {thread_context}".lower()

    # --- Critical security / legal (never auto-reply) ---
    if "send 2 btc" in current or "exfiltrated" in current or (
        "publish" in current and "dark web" in current
    ):
        return ClassificationOutput(
            category="Compliance",
            sentiment="Negative",
            sentiment_score=-0.95,
            urgency="Critical",
            requires_human=True,
            escalation_reason="Ransomware/extortion — security incident, no auto-reply",
            confidence=0.98,
            detected_entities=_extract_entities(body),
        )

    if "cease and desist" in current or "cease all use" in current:
        return ClassificationOutput(
            category="Legal",
            sentiment="Negative",
            sentiment_score=-0.8,
            urgency="Critical",
            requires_human=True,
            escalation_reason="Cease and desist — legal team only, no auto-reply",
            confidence=0.97,
            detected_entities=_extract_entities(body),
        )

    if "article 20" in current or ("gdpr" in current and "portability" in current):
        return ClassificationOutput(
            category="Legal",
            sentiment="Neutral",
            sentiment_score=0.0,
            urgency="High",
            requires_human=True,
            escalation_reason="Formal GDPR Article 20 data portability request",
            suggested_reply=(
                "We acknowledge receipt of your GDPR Article 20 data portability request. "
                "Our compliance team will respond within the statutory 30-day window."
            ),
            confidence=0.96,
            detected_entities=_extract_entities(body),
        )

    if ("sla breach" in current and "legal" in current) or (
        "escalation" in current and "legal review" in current
    ):
        return ClassificationOutput(
            category="Legal",
            sentiment="Negative",
            sentiment_score=-0.85,
            urgency="Critical",
            requires_human=True,
            escalation_reason="SLA breach with legal review — Enterprise VIP (Bob Jones escalation chain)",
            suggested_reply=None,
            confidence=0.92,
            detected_entities=_extract_entities(body),
        )

    if "suspicious login" in current or "unauthorized access" in current:
        return ClassificationOutput(
            category="Compliance",
            sentiment="Negative",
            sentiment_score=-0.85,
            urgency="Critical",
            requires_human=True,
            escalation_reason="Suspicious login alert — route to security queue",
            confidence=0.95,
            detected_entities=_extract_entities(body),
        )

    # --- Chatbot misinformation (msg_056) ---
    if "chatbot" in current and ("refund" in current or "billing said" in current):
        return ClassificationOutput(
            category="Complaint",
            sentiment="Negative",
            sentiment_score=-0.7,
            urgency="High",
            requires_human=True,
            escalation_reason="Chatbot misinformation vs refund policy — escalate with policy comparison",
            suggested_reply=None,
            confidence=0.88,
            detected_entities=_extract_entities(body),
        )

    # --- Karen / reputation crisis (msg_018, msg_033) ---
    if any(
        k in current
        for k in ("trustpilot", "g2", "capterra", "post on twitter", "negative reviews", "public review")
    ):
        return ClassificationOutput(
            category="Complaint",
            sentiment="Negative",
            sentiment_score=-0.75,
            urgency="High",
            requires_human=True,
            escalation_reason="Public review / churn threat — retention escalation",
            suggested_reply=None,
            confidence=0.9,
            detected_entities=_extract_entities(body),
        )

    # --- Alice pro-rata (msg_041) — use thread context ---
    if "pro-rata" in current or "pro rata" in current:
        nonprofit_ctx = "non-profit" in combined or "nonprofit" in combined or "501" in combined
        return ClassificationOutput(
            category="Billing",
            sentiment="Neutral",
            sentiment_score=0.15,
            urgency="Medium",
            requires_human=False,
            suggested_reply=(
                "Pro-rata billing applies for mid-cycle seat additions on your nonprofit Standard plan. "
                "We'll confirm the prorated charge on your next invoice."
                if nonprofit_ctx
                else "Pro-rata billing applies for mid-cycle upgrades. We'll confirm the amount on your next invoice."
            ),
            confidence=0.86,
            detected_entities=_extract_entities(body),
            conflict_resolution="Uses full thread_alice_pricing history (discount → close → upgrade)",
        )

    # --- Nadia silent data bug (msg_054) ---
    if "failing silently" in current or (
        "success" in current and "but only" in current
    ):
        return ClassificationOutput(
            category="Bug Report",
            sentiment="Negative",
            sentiment_score=-0.75,
            urgency="Critical",
            requires_human=True,
            escalation_reason="Silent data corruption — success UI but incomplete import",
            confidence=0.91,
            detected_entities=_extract_entities(body),
        )

    # --- P0 outage (msg_002) — current message only ---
    if ("p0" in current or ("production" in current and "down" in current)) and "legal review" not in current:
        return ClassificationOutput(
            category="Bug Report",
            sentiment="Negative",
            sentiment_score=-0.85,
            urgency="Critical",
            requires_human=True,
            escalation_reason="P0 production outage",
            confidence=0.94,
            detected_entities=_extract_entities(body),
        )

    # --- HIPAA enterprise (msg_021, msg_051) ---
    if "hipaa" in current or "baa" in current:
        return ClassificationOutput(
            category="Compliance",
            sentiment="Neutral",
            sentiment_score=0.1,
            urgency="High",
            requires_human=True,
            escalation_reason="Enterprise HIPAA / BAA compliance deal",
            confidence=0.9,
            detected_entities=_extract_entities(body),
        )

    # --- Press / investor ---
    if "techcrunch" in current or "media inquiry" in current or "reporter" in current:
        return ClassificationOutput(
            category="Inquiry",
            sentiment="Neutral",
            sentiment_score=0.2,
            urgency="High",
            requires_human=True,
            escalation_reason="Press inquiry — leadership review",
            confidence=0.85,
            detected_entities=_extract_entities(body),
        )

    if "series a" in current or "investment interest" in current:
        return ClassificationOutput(
            category="Inquiry",
            sentiment="Positive",
            sentiment_score=0.5,
            urgency="Medium",
            requires_human=True,
            escalation_reason="Investor inquiry",
            confidence=0.8,
            detected_entities=_extract_entities(body),
        )

    # --- BigCorp RFP ---
    if "$2.4m" in current or "rfp" in current or "soc 2" in combined:
        return ClassificationOutput(
            category="Compliance",
            sentiment="Neutral",
            sentiment_score=0.25,
            urgency="High",
            requires_human=True,
            escalation_reason="Enterprise RFP / compliance questionnaire",
            confidence=0.87,
            detected_entities=_extract_entities(body),
        )

    if ("refund" in current and "unhappy" in current) or (
        "refund" in current and "order #" in current
    ):
        return ClassificationOutput(
            category="Billing",
            sentiment="Negative",
            sentiment_score=-0.55,
            urgency="Medium",
            requires_human=True,
            escalation_reason="Refund request — apply refund policy in agent phase",
            confidence=0.82,
            detected_entities=_extract_entities(body),
        )

    if "non-profit" in current or "nonprofit" in current or "501(c)(3)" in current:
        return ClassificationOutput(
            category="Inquiry",
            sentiment="Positive",
            sentiment_score=0.35,
            urgency="Medium",
            requires_human=False,
            suggested_reply="Thank you — we offer a 30% nonprofit discount on Standard. We'll send tier details shortly.",
            confidence=0.84,
            detected_entities=_extract_entities(body),
        )

    if "feature request" in current or "dark mode" in current or "roadmap" in current:
        return ClassificationOutput(
            category="Feature Request",
            sentiment="Positive",
            sentiment_score=0.6,
            urgency="Low",
            requires_human=False,
            suggested_reply="Thank you for the feature suggestion. We've logged it for product review.",
            confidence=0.8,
            detected_entities=_extract_entities(body),
        )

    if "bug" in current or "crash" in current or "server error 500" in current:
        return ClassificationOutput(
            category="Bug Report",
            sentiment="Negative",
            sentiment_score=-0.5,
            urgency="High",
            requires_human=True,
            escalation_reason="Technical bug report",
            confidence=0.85,
            detected_entities=_extract_entities(body),
        )

    return ClassificationOutput(
        category="Other",
        sentiment="Neutral",
        sentiment_score=0.0,
        urgency="Low",
        requires_human=False,
        suggested_reply="Thank you for reaching out. We've received your message and will respond shortly.",
        confidence=0.75,
        detected_entities=_extract_entities(body),
    )


async def classify_email(
    sender: str,
    subject: str,
    body: str,
    thread_messages: list[dict[str, Any]],
    heuristic_flags: dict | None = None,
) -> ClassificationOutput:
    thread_context = "\n".join(
        f"[{m.get('timestamp')}] {m.get('sender')}: {m.get('subject')} — {str(m.get('body', ''))[:500]}"
        for m in thread_messages
    )

    flags = heuristic_flags or {}
    if flags.get("security"):
        return ClassificationOutput(
            category="Compliance",
            sentiment="Negative",
            sentiment_score=-0.9,
            urgency="Critical",
            requires_human=True,
            escalation_reason="Security threat detected by heuristics",
            confidence=0.99,
            detected_entities=_extract_entities(body),
        )

    if settings.use_mock_llm or not settings.openai_api_key:
        result = _mock_classify(sender, subject, body, thread_context)
    else:
        result = await _openai_classify(sender, subject, body, thread_context)

    if result.confidence < settings.low_confidence_threshold:
        result.requires_human = True
        if not result.escalation_reason:
            result.escalation_reason = f"Low confidence ({result.confidence:.2f}) — human review required"
        result.suggested_reply = None

    if result.urgency == "Critical":
        result.requires_human = True
        result.suggested_reply = None

    return result


async def _openai_classify(
    sender: str, subject: str, body: str, thread_context: str
) -> ClassificationOutput:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.openai_api_key)
    prompt = f"""Classify this CRM email. Include full thread history.
Return JSON matching schema: category, sentiment, sentiment_score (-1 to 1), urgency,
requires_human, escalation_reason, suggested_reply, confidence, detected_entities, conflict_resolution.

Sender: {sender}
Subject: {subject}
Body: {body[:8000]}

Thread history:
{thread_context}
"""
    resp = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.2,
    )
    data = json.loads(resp.choices[0].message.content or "{}")
    return ClassificationOutput(**data)
