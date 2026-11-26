import httpx
import structlog

from app.core.config import Settings
from app.quality.auditing.schemas import AuditEvent
from app.quality.monitoring.metrics import audit_events_total

logger = structlog.get_logger(__name__)


async def post_audit_event(settings: Settings, event: AuditEvent) -> None:
    """POSTs an audit event to the Java application, which owns the `audit_events` table (see
    ARCHITECTURE_DECISIONS.md AD-3 and AD-27) — Python never writes to Postgres directly.

    Deliberately fire-and-forget from the caller's point of view: a failure here is logged but never
    propagated, so a Java/network outage degrades auditing, not the student-facing AI response.
    """
    if not settings.audit_enabled:
        return

    # camelCase to match Java's AuditEventRequest record field names.
    payload = {
        "requestId": event.request_id,
        "actorId": event.actor_id,
        "agentName": event.agent_name,
        "workflowName": event.workflow_name,
        "modelName": event.model_name,
        "promptVersion": event.prompt_version,
        "toolInvocations": event.tool_invocations,
        "retrievedDocumentIds": event.retrieved_document_ids,
        "guardrailDecisions": event.guardrail_decisions,
        "responseStatus": event.response_status,
        "executionDurationMs": event.execution_duration_ms,
    }

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(
                f"{settings.java_backend_base_url}/internal/v1/audit-events",
                json=payload,
                headers={"X-Internal-Api-Key": settings.internal_api_key},
            )
            response.raise_for_status()
        audit_events_total.labels(outcome="delivered").inc()
    except httpx.HTTPError as exc:
        audit_events_total.labels(outcome="failed").inc()
        logger.warning(
            "audit_event_delivery_failed",
            workflow_name=event.workflow_name,
            agent_name=event.agent_name,
            error=str(exc),
        )
