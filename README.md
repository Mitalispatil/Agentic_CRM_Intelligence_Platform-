# Agentic CRM Intelligence Platform

Production-oriented CRM email operations system: real-time ingestion, heuristic triage, LLM classification, sentiment analytics, and a React dashboard.

**Scope (this phase):** Required components 1, 2, 6, 7, 8. Additional advanced modules are stubbed for later implementation.

## Tech Stack & Justification

| Layer    | Choice                               | Why                                                                                                           |
| -------- | ------------------------------------ | ------------------------------------------------------------------------------------------------------------- |
| API      | **FastAPI** (Python)                 | Native async for streaming ingestion; automatic OpenAPI; strong Pydantic validation for email schema          |
| ORM / DB | **SQLAlchemy 2 + SQLite** (dev)      | Zero-config local dev; schema maps 1:1 to PostgreSQL (`database/schema.sql`) for production                   |
| LLM      | **OpenAI API** + **mock classifier** | Real LLM when `OPENAI_API_KEY` is set; deterministic mock handles GDPR/ransomware/Bob/Karen scenarios offline |
| Frontend | **React + Vite + TypeScript**        | Fast dev server, typed API client, Recharts for analytics                                                     |
| Charts   | **Recharts**                         | Lightweight sentiment/category visualizations without heavy chart libs                                        |

**Not included yet (advanced phase):** pgvector, Chroma, Playwright scrapers, full ReAct agent — documented as stubs.

## Database

**SQLite** is used for rapid local development and simplified setup (no separate database server required).

The relational schema in `database/schema.sql` is **PostgreSQL-compatible** and can be migrated easily for production scalability (pgvector for future vector search, connection pooling, indexed sentiment queries). The default `DATABASE_URL` in `.env` points at a local SQLite file; swap it for a PostgreSQL URL when deploying.

## Schema notes

- `emails.raw_entities`, `emails.heuristic_flags`, and `emails.classification_raw` are JSON fields that store structured entity extraction, heuristic metadata, and full classification payloads.
- `knowledge_chunks.embedding` is modeled as a vector column in PostgreSQL (`VECTOR(1536)`) and as JSON in local SQLite dev.
- `web_intelligence_cache.scraped_data` is stored as JSON to capture arbitrary scraped metadata.
- All core tables are defined in `database/schema.sql` and the same schema is represented in SQLAlchemy models in `backend/app/models/tables.py`.

## Architecture decisions & trade-offs

- The API uses **FastAPI** to provide automatic OpenAPI generation and rapid endpoint development.
- Data is ingested through a lightweight stream simulator or direct `POST /api/ingest`, then passed through a heuristics layer before LLM classification.
- The LLM engine is designed to optionally augment classification with a retrieval layer over a vector store and knowledge chunks.
- The autonomous agent is modeled as a separate orchestrator that consumes classification output, retrieval context, and database state.
- The database is intentionally SQLite for local development; the schema is written to remain compatible with PostgreSQL and pgvector for future vector search.

## Known limitations

- The current implementation is optimized for demo data and local development, not production-scale ingestion.
- Some advanced intelligence layers are stubbed conceptually; the project is built to support later retrieval and agent expansion.
- OpenAI integration is optional via `OPENAI_API_KEY`; a mock classifier is used by default for offline testing.
- There is no production-ready queue or distributed worker system; emails are processed in-process with asynchronous tasks.

## Quick Start

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python scripts\seed_contacts.py
uvicorn app.main:app --reload --port 8000
```

API docs: http://127.0.0.1:8000/docs

### 2. Ingest emails

**Option A — Stream replay (recommended demo):**

```powershell
# POST http://127.0.0.1:8000/api/stream/start?emails_per_sec=2
```

Or use the dashboard sidebar **Start Email Stream**.

**Option B — Single email:**

```powershell
curl -X POST http://127.0.0.1:8000/api/ingest -H "Content-Type: application/json" -d "{\"message_id\":\"test1\",\"thread_id\":\"t1\",\"sender\":\"a@b.com\",\"subject\":\"Hi\",\"body\":\"Hello\",\"timestamp\":\"2025-03-01T10:00:00Z\"}"
```

### 3. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

### 4. OpenAPI export

```powershell
cd backend
python scripts\export_openapi.py
```

Output: `docs/openapi.json`

## Dataset

**Use the provided** `data/email-data-advanced.json` (60 emails, 47 threads).

Schema (each object):

```json
{
  "message_id": "msg_001",
  "thread_id": "thread_alice_pricing",
  "sender": "alice.smith@greenlight-npo.org",
  "subject": "...",
  "body": "...",
  "timestamp": "2023-10-01T09:00:00Z"
}
```

Validate: `python scripts/validate_dataset.py`  
Inspect via API: `GET /api/dataset/info`

Key test threads: `thread_bob_outage`, `thread_karen_refund`, `thread_gdpr_001`, `thread_security_002`, `thread_alice_pricing`, `thread_chatbot_misinformation`, `thread_nadia_bug`, `thread_bigcorp_rfp`.

## API Endpoints (implemented)

| Method     | Endpoint                               | Status          |
| ---------- | -------------------------------------- | --------------- |
| POST       | `/api/ingest`                          | ✅              |
| GET        | `/api/status/{job_id}`                 | ✅              |
| POST       | `/api/stream/start`                    | ✅              |
| GET        | `/dashboard/stats`                     | ✅              |
| GET        | `/threads/{contact_email}`             | ✅              |
| GET        | `/emails`                              | ✅ (inbox list) |
| POST       | `/respond/{email_id}`                  | ✅              |
| PATCH/POST | `/drafts/{id}`, `/drafts/{id}/approve` | ✅              |
| GET        | `/analytics/*`                         | ✅              |
| GET        | `/contacts/{email}`                    | ✅              |
| GET        | `/audit/{entity_type}/{entity_id}`     | ✅              |
| GET        | `/rag/search`                          | stub            |
| GET        | `/intelligence/reputation`             | stub            |
| POST       | `/agent/dry-run/{email_id}`            | stub            |

## Component Summary

### Component 1 — Ingestion

- Schema validation (Pydantic), descriptive 422 errors
- Idempotent `message_id` deduplication
- Thread auto-link/create, out-of-order timestamps supported
- Body sanitization (HTML/entities), truncation >10k chars
- Priority queue via heuristic score
- Stream replay at configurable rate

### Component 2 — Intelligence

- **Layer 1:** Sub-10ms keyword heuristics (spam, security, urgency, internal)
- **Layer 2:** LLM JSON classification with full thread context; mock handles special scenarios
- **Conflicting signals:** Low confidence (<0.70) → human review; mixed sentiment documented in classifier
- **Layer 3:** Sentiment snapshots, moving average, 3-negative streak escalation, `GET /analytics/sentiment-trend`

### Component 6 — Database

- Tables: contacts, threads, emails, actions, knowledge_chunks, web_intelligence_cache, audit_log, sentiment_snapshots, processing_jobs
- ER: see `database/schema.sql` and Mermaid in `docs/architecture.md`

### Component 7 — Backend API

- Consistent error envelope: `error_code`, `message`, `details`
- OpenAPI via FastAPI + exported `docs/openapi.json`

### Component 8 — Frontend

- Mission Control inbox (tabs, search, badges)
- Thread workspace (timeline, contact card, classification panel, draft approve)
- Analytics (sentiment line, category pie, heatmap, agent metrics)
- Polling every 5s for stats

## Environment Variables

Copy `.env.example` to `.env` and adjust values for your environment.

Required vars:

- `DATABASE_URL` — e.g. `sqlite+aiosqlite:///./crm_intelligence.db` for local dev or `postgresql+asyncpg://user:pass@localhost/dbname` for production.
- `OPENAI_API_KEY` — your OpenAI API key, if using real LLM classification.
- `OPENAI_MODEL` — model name, default `gpt-4o-mini`.
- `USE_MOCK_LLM` — set to `false` to enable live OpenAI classification; `true` uses the built-in deterministic mock.
- `STREAM_EMAILS_PER_SEC` — default ingestion replay rate for `/api/stream/start`.
- `DATASET_PATH` — path to the email dataset JSON.
- `CORS_ORIGINS` — allowed frontend origins.
- `LOW_CONFIDENCE_THRESHOLD` — threshold for human-review fallback.
- `SENTIMENT_WINDOW_DAYS` — lookback window for sentiment snapshots.

## Seed data and knowledge base

1. Create the backend virtual environment and install dependencies.
2. Copy `.env.example` to `.env` and optionally set real API/database values.
3. Run the backend database schema creation and seed data:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts\seed_contacts.py
python scripts\seed_kb.py
```

4. Start the API and load the email dataset stream or post individual emails.

## Email simulation

Use the replay endpoint to feed the provided dataset at a controlled rate:

```powershell
curl -X POST "http://127.0.0.1:8000/api/stream/start?emails_per_sec=2"
```

You can also stop the stream with:

```powershell
curl -X POST "http://127.0.0.1:8000/api/stream/stop"
```

And check stream health with:

```powershell
curl "http://127.0.0.1:8000/api/stream/status"
```

## API spec

The full OpenAPI specification is exported to `docs/openapi.json`. It documents request and response payloads for all API endpoints. If you need YAML, convert `docs/openapi.json` with any OpenAPI tool.

## Trade-offs & Limitations

- **SQLite vs PostgreSQL:** SQLite for rapid local development and simplified setup; schema is PostgreSQL-compatible (`database/schema.sql`) and migrates cleanly for production (vector search, `<100ms` query targets with proper indexes).
- **In-process asyncio queue** vs Redis/RabbitMQ: Simpler for 60-email demo; would swap for durable queue at scale.
- **Mock LLM:** Ensures evaluators can run without API keys; production uses same prompt contract via OpenAI JSON mode.
- **Agent/RAG/Web:** Endpoints return stubs — next implementation phase.

## Future Work

1. Vector retrieval and knowledge search
2. Autonomous workflow planning
3. External data enrichment and caching
4. Docker Compose, WebSocket live updates

## License

MIT — assessment submission.
