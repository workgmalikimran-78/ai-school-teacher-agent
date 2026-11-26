from app.orchestration.agents.teacher_agent import TeacherAgent
from app.orchestration.state.teacher_state import TeacherGraphState


class TeacherNode:
    """Reusable, independently-testable LangGraph node wrapping a `TeacherAgent`."""

    def __init__(self, teacher_agent: TeacherAgent) -> None:
        self._teacher_agent = teacher_agent

    async def __call__(self, state: TeacherGraphState) -> dict:
        response = await self._teacher_agent.explain(
            question=state["question"],
            grade_level=state["grade_level"],
            subject=state.get("subject"),
            context_chunks=state.get("retrieved_chunks") or None,
        )
        return {"response": response}
