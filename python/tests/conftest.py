import os

# Must be set before `app.main` (or anything importing app.quality.monitoring.tracing) is ever imported —
# the OTel SDK reads this once, at TracerProvider-construction time, to become a no-op. Without it, every
# test run would spend each export interval trying (and failing) to dial a collector that doesn't exist in
# the test environment.
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

import pytest
from langchain_core.embeddings import Embeddings


class FakeEmbeddings(Embeddings):
    """Deterministic, offline embeddings for tests — no network call, no API key."""

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return [float(len(text) % 23), float(sum(ord(c) for c in text) % 97)]


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """`app` is a module-level singleton reused across the whole test session, and its rate-limit
    middleware carries real state (hit counts) across every test. Without resetting it, enough
    integration tests hitting `/teacher`, `/assistant`, `/quiz`, or `/knowledge` in one session could
    eventually trip the limiter and fail with an unrelated 429 — purely due to test ordering/count, not
    the thing each test actually checks. Reset before every test so each one starts from a clean slate.
    """
    from app.main import app

    app.state.rate_limiter.reset()
    yield
