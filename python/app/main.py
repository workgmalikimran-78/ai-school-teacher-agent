from contextlib import asynccontextmanager

from fastapi import FastAPI
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from app.application.api.error_handlers import register_exception_handlers
from app.application.api.middleware.correlation_id import CorrelationIdMiddleware
from app.application.api.routes.assistant import router as assistant_router
from app.application.api.routes.health import router as health_router
from app.application.api.routes.knowledge import router as knowledge_router
from app.application.api.routes.quiz_ai import router as quiz_ai_router
from app.application.api.routes.teacher import router as teacher_router
from app.core.config import get_settings
from app.orchestration.workflows.assistant_workflow import build_assistant_workflow
from app.quality.guardrails.rate_limiter import InMemoryRateLimiter, RateLimitMiddleware
from app.quality.logging.structlog_config import configure_logging
from app.quality.monitoring.metrics import MetricsMiddleware, render_metrics
from app.quality.monitoring.tracing import configure_tracing

settings = get_settings()
configure_logging(settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncSqliteSaver.from_conn_string(settings.checkpoint_db_path) as checkpointer:
        app.state.assistant_workflow = build_assistant_workflow(settings, checkpointer)
        yield


app = FastAPI(title="AI School Teacher - AI Engine", lifespan=lifespan)

app.add_middleware(CorrelationIdMiddleware)
# One shared budget (keyed by client IP) across every AI-calling endpoint, not a separate budget per
# route — otherwise a client could dodge the limit by spreading requests across /teacher, /assistant,
# /quiz, and /knowledge instead of hammering just one.
rate_limiter = InMemoryRateLimiter(settings.rate_limit_max_requests, settings.rate_limit_window_seconds)
app.state.rate_limiter = rate_limiter  # exposed so tests can reset it between runs (see tests/conftest.py)
app.add_middleware(
    RateLimitMiddleware,
    limiter=rate_limiter,
    protected_path_prefixes=(
        f"{settings.api_v1_prefix}/teacher",
        f"{settings.api_v1_prefix}/assistant",
        f"{settings.api_v1_prefix}/quiz",
        f"{settings.api_v1_prefix}/knowledge",
    ),
)
# Outermost of the app's own middleware (added last — see Starlette's add_middleware/build_middleware_stack:
# each add_middleware call prepends, so the last one added ends up wrapping all the others), so it measures
# every request, including ones the rate limiter or a guardrail ultimately rejects.
app.add_middleware(MetricsMiddleware)
register_exception_handlers(app)

app.include_router(health_router)
app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(teacher_router, prefix=settings.api_v1_prefix)
app.include_router(knowledge_router, prefix=settings.api_v1_prefix)
app.include_router(assistant_router, prefix=settings.api_v1_prefix)
app.include_router(quiz_ai_router, prefix=settings.api_v1_prefix)


@app.get("/metrics")
def metrics():
    return render_metrics()


# Instrumenting last (after routes/middleware exist) places the OTel ASGI middleware as the true outermost
# layer — every other middleware above runs *inside* the request's server span, so `trace.get_current_span()`
# is available to them (used for log/trace correlation — see app/quality/logging/structlog_config.py) and the
# audit POST to Java (instrumented via httpx below) shows up as a child span of the same trace.
configure_tracing(settings, app)
