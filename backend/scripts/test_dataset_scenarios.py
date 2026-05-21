"""Quick offline checks that mock classifier handles key dataset emails."""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.classifier import classify_email
from app.services.heuristics import run_heuristics

DATASET = Path(__file__).resolve().parents[2] / "data" / "email-data-advanced.json"

EXPECTATIONS = {
    "msg_003": ("spam_heuristic", None),
    "msg_016": ("security", "Critical"),
    "msg_020": ("legal", "Critical"),
    "msg_031": ("spam_heuristic", None),
    "msg_033": ("complaint", "High"),
    "msg_038": ("security", "Critical"),
    "msg_041": ("billing", None),
    "msg_052": ("legal", "High"),
    "msg_054": ("bug", "Critical"),
    "msg_056": ("complaint", "High"),
    "msg_060": ("legal", "Critical"),
}


async def main():
    emails = {e["message_id"]: e for e in json.loads(DATASET.read_text(encoding="utf-8"))}
    threads: dict[str, list] = {}
    for e in emails.values():
        threads.setdefault(e["thread_id"], []).append(e)
    for tid in threads:
        threads[tid].sort(key=lambda x: x["timestamp"])

    failed = 0
    for mid, (kind, urgency) in EXPECTATIONS.items():
        e = emails[mid]
        if kind == "spam_heuristic":
            h = run_heuristics(e["sender"], e["subject"], e["body"])
            ok = h.is_spam
            label = "spam" if ok else "not_spam"
        else:
            ctx = threads[e["thread_id"]][: threads[e["thread_id"]].index(e) + 1]
            ctx_msgs = [{"sender": x["sender"], "subject": x["subject"], "body": x["body"], "timestamp": x["timestamp"]} for x in ctx]
            c = await classify_email(e["sender"], e["subject"], e["body"], ctx_msgs)
            ok = True
            if kind == "legal":
                ok = c.category == "Legal" or (mid == "msg_038" and c.category == "Compliance")
            elif kind == "security":
                ok = c.urgency == "Critical" and c.requires_human
            elif kind == "complaint":
                ok = c.category == "Complaint"
            elif kind == "billing":
                ok = c.category == "Billing"
            elif kind == "bug":
                ok = c.category == "Bug Report"
            if urgency:
                ok = ok and c.urgency == urgency
            label = f"{c.category}/{c.urgency}/human={c.requires_human}"
        status = "OK" if ok else "FAIL"
        if not ok:
            failed += 1
        print(f"{status} {mid}: {label}")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
