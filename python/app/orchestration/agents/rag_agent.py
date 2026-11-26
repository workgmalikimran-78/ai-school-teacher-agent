from dataclasses import dataclass
from typing import Protocol

from langchain_core.vectorstores import VectorStore


@dataclass
class RetrievedChunk:
    content: str
    document_id: str | None
    source: str | None
    chapter: str | None
    topic: str | None
    page_number: int | None
    score: float


class RagRetriever(Protocol):
    """Anything that can retrieve grade/subject-scoped chunks — `RagAgent` or `LazyRagAgent`."""

    async def retrieve(self, query: str, grade_level: str, subject: str | None = None) -> list[RetrievedChunk]: ...


class RagAgent:
    """Retrieves relevant, grade/subject-scoped curriculum content from the vector store.

    Metadata filtering is mandatory, not optional: a query always restricts to the requested grade
    level (and subject, when given) so a student can never be shown content ingested for a different
    grade's curriculum — the retrieval-layer counterpart of the per-teacher data isolation enforced on
    the Java side for quizzes.
    """

    def __init__(self, vector_store: VectorStore, top_k: int = 4) -> None:
        self._vector_store = vector_store
        self._top_k = top_k

    async def retrieve(self, query: str, grade_level: str, subject: str | None = None) -> list[RetrievedChunk]:
        conditions: list[dict] = [{"grade_level": grade_level}]
        if subject:
            conditions.append({"subject": subject})
        filter_ = conditions[0] if len(conditions) == 1 else {"$and": conditions}

        results = await self._vector_store.asimilarity_search_with_score(query, k=self._top_k, filter=filter_)

        return [
            RetrievedChunk(
                content=document.page_content,
                document_id=document.metadata.get("document_id"),
                source=document.metadata.get("source"),
                chapter=document.metadata.get("chapter"),
                topic=document.metadata.get("topic"),
                page_number=document.metadata.get("page_number"),
                score=score,
            )
            for document, score in results
        ]
