import uuid

import structlog
from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.constants import CORRELATION_ID_HEADER


class CorrelationIdMiddleware:
    """Pure ASGI middleware, not `starlette.middleware.base.BaseHTTPMiddleware` — see
    ARCHITECTURE_DECISIONS.md AD-43: `BaseHTTPMiddleware`'s `call_next` machinery runs the wrapped app in
    a nested `anyio` task group per layer, which interacts badly with exceptions that originate from
    inside *another* task group deep in the call stack (e.g. the MCP client's `stdio_client`), producing
    a noisy (if ultimately harmless) `ExceptionGroup` crash log. Raw ASGI middleware has no task group at
    all, so there's nothing for a downstream exception to interact with.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        correlation_id = Headers(scope=scope).get(CORRELATION_ID_HEADER) or str(uuid.uuid4())

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=correlation_id)

        async def send_with_correlation_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)[CORRELATION_ID_HEADER] = correlation_id
            await send(message)

        await self.app(scope, receive, send_with_correlation_id)
