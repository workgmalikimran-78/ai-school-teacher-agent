import time

import pytest
import structlog

from app.core.config import Settings
from app.quality.auditing import audit_service


def test_current_request_id_reads_bound_structlog_context():
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id="req-from-middleware")

    assert audit_service.current_request_id() == "req-from-middleware"

    structlog.contextvars.clear_contextvars()


def test_current_request_id_falls_back_to_a_generated_id_outside_a_request():
    structlog.contextvars.clear_contextvars()

    request_id = audit_service.current_request_id()

    assert request_id  # non-empty, some UUID-ish string


@pytest.mark.asyncio
async def test_record_audit_event_builds_event_and_posts_it(monkeypatch):
    captured = {}

    async def fake_post_audit_event(settings, event):
        captured["event"] = event

    monkeypatch.setattr(audit_service, "post_audit_event", fake_post_audit_event)

    started_at = time.monotonic() - 0.05  # ~50ms ago
    await audit_service.record_audit_event(
        Settings(_env_file=None),
        agent_name="teacher_agent",
        workflow_name="teacher_graph",
        started_at=started_at,
        response_status="success",
        request_id="req-explicit",
        model_name="claude-sonnet-5",
        prompt_version="teacher-v1",
        retrieved_document_ids=["doc-1", "doc-2"],
        guardrail_decisions=["output:pii_leakage:block"],
    )

    event = captured["event"]
    assert event.request_id == "req-explicit"
    assert event.agent_name == "teacher_agent"
    assert event.workflow_name == "teacher_graph"
    assert event.response_status == "success"
    assert event.retrieved_document_ids == ["doc-1", "doc-2"]
    assert event.guardrail_decisions == ["output:pii_leakage:block"]
    assert event.execution_duration_ms is not None and event.execution_duration_ms >= 0
