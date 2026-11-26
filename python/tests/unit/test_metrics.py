import httpx
import pytest
from httpx import ASGITransport
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route

from app.quality.monitoring.metrics import (
    MetricsMiddleware,
    audit_events_total,
    guardrail_blocks_total,
    http_request_duration_seconds,
    http_requests_total,
    rate_limit_rejections_total,
    render_metrics,
)


def _counter_value(metric, **labels) -> float:
    for sample in metric.collect()[0].samples:
        if sample.name.endswith("_total") and sample.labels == labels:
            return sample.value
    return 0.0


@pytest.mark.asyncio
async def test_metrics_middleware_records_request_count_and_duration_by_route_and_status():
    async def ok_handler(request):
        return PlainTextResponse("ok")

    async def not_found_handler(request):
        return PlainTextResponse("missing", status_code=404)

    app = Starlette(routes=[Route("/widgets", ok_handler), Route("/boom", not_found_handler)])
    app.add_middleware(MetricsMiddleware)

    before = _counter_value(http_requests_total, method="GET", route="/widgets", status_code="200")

    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/widgets")
        assert response.status_code == 200
        response = await client.get("/boom")
        assert response.status_code == 404

    after = _counter_value(http_requests_total, method="GET", route="/widgets", status_code="200")
    assert after == before + 1
    assert _counter_value(http_requests_total, method="GET", route="/boom", status_code="404") >= 1

    histogram_samples = http_request_duration_seconds.collect()[0].samples
    assert any(
        sample.name.endswith("_count") and sample.labels == {"method": "GET", "route": "/widgets"}
        for sample in histogram_samples
    )


def test_render_metrics_exposes_prometheus_text_format_with_all_custom_counters():
    guardrail_blocks_total.labels(direction="input", rule="prompt_injection").inc()
    rate_limit_rejections_total.inc()
    audit_events_total.labels(outcome="delivered").inc()

    response = render_metrics()
    body = response.body.decode()

    assert "guardrail_blocks_total" in body
    assert "rate_limit_rejections_total" in body
    assert "audit_events_total" in body
    assert response.media_type.startswith("text/plain")
