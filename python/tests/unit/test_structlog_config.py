from opentelemetry.sdk.trace import TracerProvider

from app.quality.logging.structlog_config import _add_trace_context


def test_add_trace_context_stamps_trace_and_span_ids_for_an_active_span(monkeypatch):
    # The test suite runs with OTEL_SDK_DISABLED=true (see tests/conftest.py) so tracing never tries to
    # export over the network — but that makes every TracerProvider a no-op by default. Unset it just for
    # this test so a locally-constructed provider actually records a real, valid span context.
    monkeypatch.delenv("OTEL_SDK_DISABLED", raising=False)
    tracer = TracerProvider().get_tracer("test")

    with tracer.start_as_current_span("unit-test-span") as span:
        event_dict = _add_trace_context(None, "info", {"event": "something happened"})

    span_context = span.get_span_context()
    assert event_dict["trace_id"] == format(span_context.trace_id, "032x")
    assert event_dict["span_id"] == format(span_context.span_id, "016x")


def test_add_trace_context_leaves_event_dict_unchanged_with_no_active_span():
    event_dict = _add_trace_context(None, "info", {"event": "something happened"})

    assert "trace_id" not in event_dict
    assert "span_id" not in event_dict
