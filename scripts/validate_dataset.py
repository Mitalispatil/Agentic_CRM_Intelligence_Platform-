"""Validate email-data-advanced.json against ingest schema."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "email-data-advanced.json"

REQUIRED = {"message_id", "thread_id", "sender", "subject", "body", "timestamp"}


def main() -> int:
    if not DATASET.exists():
        print(f"Missing dataset: {DATASET}")
        return 1

    data = json.loads(DATASET.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("emails") or data.get("data")
    if not isinstance(data, list):
        print("Dataset must be a JSON array of emails")
        return 1

    ids: set[str] = set()
    errors: list[str] = []
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            errors.append(f"[{i}] not an object")
            continue
        missing = REQUIRED - item.keys()
        if missing:
            errors.append(f"[{i}] {item.get('message_id', '?')} missing: {missing}")
        mid = item.get("message_id")
        if mid in ids:
            errors.append(f"Duplicate message_id: {mid}")
        ids.add(mid)

    print(f"Emails: {len(data)}")
    print(f"Threads: {len({e['thread_id'] for e in data if isinstance(e, dict)})}")
    print(f"Senders: {len({e['sender'] for e in data if isinstance(e, dict)})}")
    if errors:
        for e in errors:
            print("ERROR:", e)
        return 1
    print("Schema OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
