import time

from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram, generate_latest
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

registry = CollectorRegistry()

http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests handled, by method/route template/status code.",
    ["method", "route", "status_code"],
    registry=registry,
)

http_request_duration_seconds = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds, by method/route template.",
    ["method", "route"],
    registry=registry,
)

guardrail_blocks_total = Counter(
    "guardrail_blocks_total",
    "Requests blocked by a guardrail, by direction (input/output) and rule.",
    ["direction", "rule"],
    registry=registry,
)

rate_limit_rejections_total = Counter(
    "rate_limit_rejections_total",
    "Requests rejected by the rate limiter.",
    registry=registry,
)

audit_events_total = Counter(
    "audit_events_total",
    "Audit events the AI engine attempted to persist to the Java backend, by outcome.",
    ["outcome"],
    registry=registry,
)


def _route_template(request: Request) -> str:
    route = request.scope.get("route")
    return route.path if route is not None else request.url.path


class MetricsMiddleware(BaseHTTPMiddleware):
    """Records request count/duration for every request. Deliberately implemented with `prometheus_client`
    directly rather than a third-party FastAPI instrumentator package — the app also needs its own custom
    counters (guardrail blocks, rate-limit rejections, audit outcomes), so there's no save in pulling in an
    extra abstraction just for the generic HTTP metrics on top of that.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - start

        route = _route_template(request)
        http_requests_total.labels(method=request.method, route=route, status_code=response.status_code).inc()
        http_request_duration_seconds.labels(method=request.method, route=route).observe(duration)
        return response


def render_metrics() -> Response:
    return Response(content=generate_latest(registry), media_type=CONTENT_TYPE_LATEST)
