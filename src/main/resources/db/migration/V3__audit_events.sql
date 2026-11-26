-- Resolves the audit-persistence decision deferred since Phase 1 (see ARCHITECTURE_DECISIONS.md AD-3):
-- the Python AI engine POSTs audit events here rather than writing to Postgres directly, keeping Java
-- as the sole writer to its own database.
CREATE TABLE audit_events (
    id UUID PRIMARY KEY,
    request_id VARCHAR(100) NOT NULL,
    actor_id VARCHAR(100),
    agent_name VARCHAR(100) NOT NULL,
    workflow_name VARCHAR(100) NOT NULL,
    model_name VARCHAR(100),
    prompt_version VARCHAR(50),
    tool_invocations TEXT,
    retrieved_document_ids TEXT,
    guardrail_decisions TEXT,
    response_status VARCHAR(20) NOT NULL,
    execution_duration_ms INT,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_audit_events_request_id ON audit_events (request_id);
CREATE INDEX idx_audit_events_recorded_at ON audit_events (recorded_at);
