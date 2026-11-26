from app.data.vector_store.chroma_store import get_shared_vector_store
from app.orchestration.agents.rag_agent import RagAgent, RetrievedChunk


class LazyRagAgent:
    """Defers building the real `RagAgent` (and therefore the embeddings client, which validates API
    credentials at construction time — see AD-19) until something actually calls `retrieve`.

    Any workflow that builds its graph once and caches it (at app startup for the checkpointer-backed
    assistant workflow, or on first request via `lru_cache` for the quiz evaluation workflow) must not
    eagerly construct a `RagAgent` while assembling the graph — a request that never needs RAG (quiz
    generation, or quiz evaluation with zero wrong answers) would otherwise fail, or the app would fail
    to even start, solely because no embeddings API key is configured.
    """

    def __init__(self, top_k: int) -> None:
        self._top_k = top_k
        self._delegate: RagAgent | None = None

    async def retrieve(self, query: str, grade_level: str, subject: str | None = None) -> list[RetrievedChunk]:
        if self._delegate is None:
            self._delegate = RagAgent(get_shared_vector_store(), top_k=self._top_k)
        return await self._delegate.retrieve(query, grade_level, subject)
