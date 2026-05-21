# Email Dataset

**File:** `email-data-advanced.json`  
**Records:** 60 emails across 47 conversation threads

## Schema

Each email object must include:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `message_id` | string | yes | Unique id (e.g. `msg_001`) |
| `thread_id` | string | yes | Conversation thread key |
| `sender` | string | yes | Sender email address |
| `subject` | string | yes | Email subject |
| `body` | string | yes | Plain-text body |
| `timestamp` | string (ISO 8601) | yes | e.g. `2023-10-01T09:00:00Z` |

Root format: **JSON array** of email objects (not wrapped in `{ "emails": [...] }`).

Validate locally:

```powershell
cd backend
.\.venv\Scripts\python ..\scripts\validate_dataset.py
```
