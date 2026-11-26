import json

import httpx
import pytest

from app.core.config import Settings
from app.integration.clients.java_audit_client import post_audit_event
from app.quality.auditing.schemas import AuditEvent

_RealAsyncClient = httpx.AsyncClient


def _event() -> AuditEvent:
    return AuditEvent(
        request_id="req-1",
        agent_name="teacher_agent",
        workflow_name="teacher_graph",
        model_name="claude-sonnet-5",
        prompt_version="teacher-v1",
        tool_invocations=[],
        retrieved_document_ids=["doc-1"],
        guardrail_decisions=["input:prompt_injection:block"],
        response_status="success",
        execution_duration_ms=120,
    )


def _patch_transport(monkeypatch, handler) -> None:
    def fake_async_client(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return _RealAsyncClient(*args, **kwargs)

    monkeypatch.setattr("app.integration.clients.java_audit_client.httpx.AsyncClient", fake_async_client)


@pytest.mark.asyncio
async def test_post_audit_event_sends_expected_payload_and_header(monkeypatch):
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["headers"] = dict(request.headers)
        captured["body"] = json.loads(request.content)
        return httpx.Response(201)

    _patch_transport(monkeypatch, handler)

    settings = Settings(
        _env_file=None, java_backend_base_url="http://java-app:8080", internal_api_key="secret-key"
    )

    await post_audit_event(settings, _event())

    assert captured["url"] == "http://java-app:8080/internal/v1/audit-events"
    assert captured["headers"]["x-internal-api-key"] == "secret-key"
    assert captured["body"]["requestId"] == "req-1"
    assert captured["body"]["retrievedDocumentIds"] == ["doc-1"]
    assert captured["body"]["guardrailDecisions"] == ["input:prompt_injection:block"]


@pytest.mark.asyncio
async def test_post_audit_event_swallows_connection_errors(monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    _patch_transport(monkeypatch, handler)

    settings = Settings(_env_file=None)

    await post_audit_event(settings, _event())  # must not raise


@pytest.mark.asyncio
async def test_post_audit_event_does_nothing_when_audit_disabled(monkeypatch):
    called = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(201)

    _patch_transport(monkeypatch, handler)

    settings = Settings(_env_file=None, audit_enabled=False)
    await post_audit_event(settings, _event())

    assert called is False
