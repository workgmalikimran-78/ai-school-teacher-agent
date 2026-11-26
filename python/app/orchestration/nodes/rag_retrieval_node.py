from app.orchestration.agents.rag_agent import RagRetriever
from app.orchestration.state.teacher_state import TeacherGraphState


class RagRetrievalNode:
    """Reusable, independently-testable LangGraph node wrapping a `RagAgent` (or `LazyRagAgent`)."""

    def __init__(self, rag_agent: RagRetriever) -> None:
        self._rag_agent = rag_agent

    async def __call__(self, state: TeacherGraphState) -> dict:
        chunks = await self._rag_agent.retrieve(
            query=state["question"], grade_level=state["grade_level"], subject=state.get("subject")
        )
        return {"retrieved_chunks": chunks}
