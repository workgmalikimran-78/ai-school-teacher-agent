import pytest

from app.orchestration.agents.lazy_rag_agent import LazyRagAgent


@pytest.mark.asyncio
async def test_does_not_build_real_rag_agent_until_retrieve_is_called(monkeypatch):
    """Regression test: building the assistant/quiz-evaluation workflows must not eagerly construct
    the embeddings-backed vector store — that broke app startup and quiz evaluation with zero wrong
    answers (see AD-19 / its Phase 4 recurrence) because the embeddings client validates API credentials
    at construction time.
    """
    build_calls = []

    def fake_get_shared_vector_store():
        build_calls.append(1)
        return "fake-store"

    monkeypatch.setattr(
        "app.orchestration.agents.lazy_rag_agent.get_shared_vector_store", fake_get_shared_vector_store
    )

    class FakeRagAgent:
        def __init__(self, vector_store, top_k):
            self.vector_store = vector_store
            self.top_k = top_k

        async def retrieve(self, query, grade_level, subject=None):
            return [f"chunk-for-{query}"]

    monkeypatch.setattr("app.orchestration.agents.lazy_rag_agent.RagAgent", FakeRagAgent)

    lazy_agent = LazyRagAgent(top_k=4)
    assert build_calls == []  # constructing LazyRagAgent itself must not touch the vector store

    result = await lazy_agent.retrieve("fractions", grade_level="Grade 5")

    assert build_calls == [1]
    assert result == ["chunk-for-fractions"]

    await lazy_agent.retrieve("more fractions", grade_level="Grade 5")
    assert build_calls == [1]  # built once, reused on subsequent calls
