-- Agentic CRM Intelligence Platform — relational schema
-- Production target: PostgreSQL + pgvector. Dev default: SQLite.

CREATE TABLE contacts (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    company VARCHAR(255),
    status VARCHAR(32) DEFAULT 'Active',
    account_value FLOAT DEFAULT 0,
    churn_risk_score FLOAT DEFAULT 0,
    subscription_tier VARCHAR(64),
    billing_status VARCHAR(64),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_contact_at TIMESTAMP
);
CREATE INDEX ix_contacts_email ON contacts(email);

CREATE TABLE threads (
    id SERIAL PRIMARY KEY,
    thread_id VARCHAR(128) UNIQUE NOT NULL,
    subject VARCHAR(512),
    sender_email VARCHAR(255) NOT NULL,
    first_seen_at TIMESTAMP NOT NULL,
    last_updated_at TIMESTAMP NOT NULL,
    status VARCHAR(32) DEFAULT 'Open',
    assigned_to VARCHAR(128),
    priority_score INTEGER DEFAULT 0,
    contact_id INTEGER REFERENCES contacts(id)
);
CREATE INDEX ix_threads_sender ON threads(sender_email);
CREATE INDEX ix_threads_last_updated ON threads(last_updated_at);

CREATE TABLE emails (
    id SERIAL PRIMARY KEY,
    thread_fk_id INTEGER NOT NULL REFERENCES threads(id),
    message_id VARCHAR(128) UNIQUE NOT NULL,
    sender VARCHAR(255) NOT NULL,
    subject VARCHAR(512),
    body TEXT,
    body_truncated BOOLEAN DEFAULT FALSE,
    timestamp TIMESTAMP NOT NULL,
    sentiment_score FLOAT,
    category VARCHAR(64),
    urgency VARCHAR(32),
    requires_human BOOLEAN,
    confidence FLOAT,
    raw_entities JSONB,
    status VARCHAR(32) DEFAULT 'Received',
    heuristic_flags JSONB,
    classification_raw JSONB,
    priority_score INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX ix_emails_message_id ON emails(message_id);
CREATE INDEX ix_emails_sender_timestamp ON emails(sender, timestamp);
CREATE INDEX ix_emails_thread_timestamp ON emails(thread_fk_id, timestamp);

CREATE TABLE actions (
    id SERIAL PRIMARY KEY,
    email_id INTEGER NOT NULL REFERENCES emails(id),
    agent_reasoning_log JSONB,
    action_type VARCHAR(64) NOT NULL,
    proposed_content TEXT,
    is_approved BOOLEAN DEFAULT FALSE,
    approved_by VARCHAR(128),
    executed_at TIMESTAMP
);
CREATE INDEX ix_actions_email_id ON actions(email_id);

CREATE TABLE knowledge_chunks (
    id SERIAL PRIMARY KEY,
    source_doc VARCHAR(128) NOT NULL,
    chunk_text TEXT NOT NULL,
    embedding VECTOR(1536),  -- pgvector; JSON array in SQLite dev
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX ix_knowledge_source ON knowledge_chunks(source_doc);

CREATE TABLE web_intelligence_cache (
    id SERIAL PRIMARY KEY,
    source_url VARCHAR(512) NOT NULL,
    target_entity VARCHAR(128) NOT NULL,
    scraped_data JSONB,
    scraped_at TIMESTAMP NOT NULL,
    expires_at TIMESTAMP NOT NULL
);
CREATE INDEX ix_web_intel_entity ON web_intelligence_cache(target_entity);

CREATE TABLE audit_log (
    id SERIAL PRIMARY KEY,
    entity_type VARCHAR(64) NOT NULL,
    entity_id INTEGER NOT NULL,
    action VARCHAR(128) NOT NULL,
    performed_by VARCHAR(128) DEFAULT 'agent',
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    diff JSONB
);
CREATE INDEX ix_audit_entity ON audit_log(entity_type, entity_id);

CREATE TABLE sentiment_snapshots (
    id SERIAL PRIMARY KEY,
    sender_email VARCHAR(255) NOT NULL,
    email_id INTEGER NOT NULL REFERENCES emails(id),
    sentiment_score FLOAT NOT NULL,
    recorded_at TIMESTAMP NOT NULL
);
CREATE INDEX ix_sentiment_sender_ts ON sentiment_snapshots(sender_email, recorded_at);

CREATE TABLE processing_jobs (
    id VARCHAR(36) PRIMARY KEY,
    email_id INTEGER REFERENCES emails(id),
    status VARCHAR(32) DEFAULT 'pending',
    error TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);
