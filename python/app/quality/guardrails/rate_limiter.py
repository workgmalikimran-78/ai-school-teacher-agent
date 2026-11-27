import time
from collections import defaultdict, deque

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.quality.monitoring.metrics import rate_limit_rejections_total


class InMemoryRateLimiter:
    """A fixed-window-ish rate limiter keyed by an arbitrary string (client IP, by default).

    Deliberately simple and dependency-free. Known limitation, documented rather than hidden: this is
    per-process state, so it does **not** enforce a shared limit across multiple `ai-engine` replicas —
    fine for a single instance, revisit (e.g. Redis-backed) before scaling horizontally.
    """

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def is_allowed(self, key: str) -> bool:
        now = time.monotonic()
        hits = self._hits[key]
        while hits and now - hits[0] > self._window_seconds:
            hits.popleft()

        if len(hits) >= self._max_requests:
            return False

        hits.append(now)
        return True

    def reset(self) -> None:
        """Clears all tracked hits. Exposed for test isolation (the limiter is shared, stateful, process
        lifetime — see `app.state.rate_limiter` — so tests that exercise rate-limited endpoints need a
        way to start each test from a clean slate); also a reasonable thing an ops endpoint could call
        in production to manually clear a client's limit.
        """
        self._hits.clear()


class RateLimitMiddleware:
    """Pure ASGI middleware, not `starlette.middleware.base.BaseHTTPMiddleware` — see
    ARCHITECTURE_DECISIONS.md AD-43 for why (avoids a per-layer `anyio` task group that interacts badly
    with exceptions originating deeper in the stack, e.g. from the MCP client).
    """

    def __init__(self, app: ASGIApp, limiter: InMemoryRateLimiter, protected_path_prefixes: tuple[str, ...]) -> None:
        self.app = app
        self._limiter = limiter
        self._protected_path_prefixes = protected_path_prefixes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"].startswith(self._protected_path_prefixes):
            client = scope.get("client")
            client_key = client[0] if client else "unknown"
            if not self._limiter.is_allowed(client_key):
                rate_limit_rejections_total.inc()
                response = JSONResponse(
                    status_code=429,
                    content={"message": "Too many requests. Please slow down and try again shortly."},
                )
                await response(scope, receive, send)
                return

        await self.app(scope, receive, send)
