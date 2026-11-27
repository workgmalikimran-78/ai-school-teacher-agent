from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.core.config import Settings


def configure_tracing(settings: Settings) -> None:
    """Wires up OpenTelemetry tracing: a TracerProvider exporting spans via OTLP/gRPC, httpx
    auto-instrumentation (outgoing calls, e.g. the audit POST to Java), and a module-level tracer for the
    few manual spans this app adds by hand.

    Incoming request (server) spans are *not* instrumented here with the community
    `opentelemetry-instrumentation-fastapi` package — `fastapi==0.165.0` (pinned since Phase 4 for an
    unrelated MCP compatibility reason, see AD-25) ships its own native, built-in request tracing, enabled
    by default, that already creates server spans from this same global TracerProvider and extracts
    incoming W3C trace context (continuing any trace Java started) with zero extra code. Layering the
    community instrumentor on top double-wraps the ASGI app and was found, via real Docker testing, to
    produce a noisy (though harmless to the actual response) `ExceptionGroup`/`create_collapsing_task_group`
    crash log whenever an exception occurs deep in the stack — see ARCHITECTURE_DECISIONS.md AD-42.

    Exporting is asynchronous (`BatchSpanProcessor` on a background thread) and fails silently (logged, not
    raised) if the collector is unreachable — tracing must never be able to block or fail a user-facing
    request, the same rule already applied to audit persistence (see ARCHITECTURE_DECISIONS.md AD-27).
    Respects the standard `OTEL_SDK_DISABLED` env var (set in tests — see tests/conftest.py) to avoid any
    network activity or export-thread noise during the test suite.
    """
    resource = Resource.create({SERVICE_NAME: settings.service_name})
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint, insecure=True)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)

    HTTPXClientInstrumentor().instrument()


tracer = trace.get_tracer("ai-school-teacher-ai-engine")
