from fastapi import FastAPI
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.core.config import Settings


def configure_tracing(settings: Settings, app: FastAPI) -> None:
    """Wires up OpenTelemetry tracing: a TracerProvider exporting spans via OTLP/gRPC, auto-instrumentation
    for FastAPI (incoming request spans, continuing any trace Java started) and httpx (outgoing calls, e.g.
    the audit POST to Java), and a module-level tracer for the few manual spans this app adds by hand.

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

    FastAPIInstrumentor.instrument_app(app)
    HTTPXClientInstrumentor().instrument()


tracer = trace.get_tracer("ai-school-teacher-ai-engine")
