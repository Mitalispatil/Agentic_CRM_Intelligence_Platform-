"""Layer 1 — Heuristic pre-filter (target: sub-10ms)."""

import re
from dataclasses import dataclass

SPAM_KEYWORDS = {
    "nigerian prince",
    "i am prince",
    "inheritance of $",
    "processing fee of $",
    "seo services",
    "boost your seo",
    "guest post",
    "crypto giveaway",
    "click here to claim",
    "wire transfer",
    "lottery winner",
    "let's collab",
    "pure win-win",
    "cold outreach",
    "guest post packages",
}
SPAM_DOMAINS = {
    "marketing-guru.io",
    "wealth-transfer.com",
    "spammy-outreach.com",
    "coldoutreach.com",
}
URGENCY_KEYWORDS = {
    "urgent": 30,
    "p0": 50,
    "p1": 40,
    "legal": 45,
    "cease and desist": 50,
    "ransomware": 60,
    "breach": 40,
    "sla breach": 45,
    "escalation": 35,
    "gdpr": 40,
    "article 20": 45,
    "hipaa": 30,
}
SECURITY_KEYWORDS = {
    "suspicious login",
    "unauthorized access",
    "ransomware",
    "send 2 btc",
    "exfiltrated",
    "publish the data on the dark web",
    "data breach",
    "credentials compromised",
}
BAD_DOMAINS = {"spam-offers.biz", "prince-funds.net", "seo-blast.io"}
INTERNAL_DOMAINS = {"internal.com", "mycompany.com"}


@dataclass
class HeuristicResult:
    is_spam: bool = False
    is_internal: bool = False
    is_security: bool = False
    urgency_boost: int = 0
    flags: dict | None = None
    priority_score: int = 0


def _normalize_body(body: str | None) -> str:
    if not body:
        return ""
    text = re.sub(r"<[^>]+>", " ", body)
    text = re.sub(r"&nbsp;|&amp;|&lt;|&gt;", " ", text, flags=re.I)
    return " ".join(text.split()).lower()


def run_heuristics(sender: str, subject: str | None, body: str | None) -> HeuristicResult:
    subj = (subject or "").lower()
    body_norm = _normalize_body(body)
    combined = f"{subj} {body_norm}"
    sender_lower = sender.lower()
    domain = sender_lower.split("@")[-1] if "@" in sender_lower else ""

    flags: dict = {}
    result = HeuristicResult(flags=flags)

    if any(d in sender_lower for d in INTERNAL_DOMAINS) or domain in INTERNAL_DOMAINS:
        result.is_internal = True
        flags["internal"] = True
        result.priority_score = 5
        return result

    if (
        domain in BAD_DOMAINS
        or domain in SPAM_DOMAINS
        or any(k in combined for k in SPAM_KEYWORDS)
    ):
        result.is_spam = True
        flags["spam"] = True
        result.priority_score = 0
        return result

    if any(k in combined for k in SECURITY_KEYWORDS):
        result.is_security = True
        flags["security"] = True
        result.urgency_boost = 60
        result.priority_score = 90

    for kw, boost in URGENCY_KEYWORDS.items():
        if kw in combined:
            result.urgency_boost = max(result.urgency_boost, boost)
            flags.setdefault("urgency_keywords", []).append(kw)

    result.priority_score = max(result.priority_score, result.urgency_boost, 10)
    return result
