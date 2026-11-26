from pydantic import BaseModel, Field


class AuditEvent(BaseModel):
    """Mirrors Java's `AuditEventRequest` — deliberately metadata-only. No question/answer text, no raw
    PII: just enough to reconstruct *what happened* (which agent/workflow, which model, what was
    retrieved, what guardrails fired, how long it took, whether it succeeded), per the master spec's
    "avoid storing unnecessary student personal information."
    """

    request_id: str
    actor_id: str | None = None
    agent_name: str
    workflow_name: str
    model_name: str | None = None
    prompt_version: str | None = None
    tool_invocations: list[str] = Field(default_factory=list)
    retrieved_document_ids: list[str] = Field(default_factory=list)
    guardrail_decisions: list[str] = Field(default_factory=list)
    response_status: str
    execution_duration_ms: int | None = None
