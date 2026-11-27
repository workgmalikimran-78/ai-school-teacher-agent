import time

from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram, generate_latest
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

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


def _route_template(scope: Scope) -> str:
    route = scope.get("route")
    return route.path if route is not None else scope["path"]


class MetricsMiddleware:
    """Records request count/duration for every request. Deliberately implemented with `prometheus_client`
    directly rather than a third-party FastAPI instrumentator package — the app also needs its own custom
    counters (guardrail blocks, rate-limit rejections, audit outcomes), so there's no save in pulling in an
    extra abstraction just for the generic HTTP metrics on top of that.

    Pure ASGI middleware, not `starlette.middleware.base.BaseHTTPMiddleware` — see
    ARCHITECTURE_DECISIONS.md AD-43 (avoids a per-layer `anyio` task group that interacts badly with
    exceptions originating deeper in the stack).
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start = time.perf_counter()
        status_code = 500

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        await self.app(scope, receive, send_wrapper)
        duration = time.perf_counter() - start

        route = _route_template(scope)
        http_requests_total.labels(method=scope["method"], route=route, status_code=status_code).inc()
        http_request_duration_seconds.labels(method=scope["method"], route=route).observe(duration)


def render_metrics() -> Response:
    return Response(content=generate_latest(registry), media_type=CONTENT_TYPE_LATEST)
