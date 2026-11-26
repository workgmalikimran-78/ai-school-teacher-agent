import time
import uuid

import structlog

from app.core.config import Settings
from app.integration.clients.java_audit_client import post_audit_event
from app.quality.auditing.schemas import AuditEvent


def current_request_id() -> str:
    """Reads the correlation ID `CorrelationIdMiddleware` bound into structlog's context for this
    request, falling back to a fresh ID when called outside a request (e.g. a test or script).
    """
    return structlog.contextvars.get_contextvars().get("request_id") or str(uuid.uuid4())


async def record_audit_event(
    settings: Settings,
    *,
    agent_name: str,
    workflow_name: str,
    started_at: float,
    response_status: str,
    request_id: str | None = None,
    model_name: str | None = None,
    prompt_version: str | None = None,
    tool_invocations: list[str] | None = None,
    retrieved_document_ids: list[str] | None = None,
    guardrail_decisions: list[str] | None = None,
) -> None:
    event = AuditEvent(
        request_id=request_id or current_request_id(),
        agent_name=agent_name,
        workflow_name=workflow_name,
        model_name=model_name,
        prompt_version=prompt_version,
        tool_invocations=tool_invocations or [],
        retrieved_document_ids=retrieved_document_ids or [],
        guardrail_decisions=guardrail_decisions or [],
        response_status=response_status,
        execution_duration_ms=int((time.monotonic() - started_at) * 1000),
    )
    await post_audit_event(settings, event)
