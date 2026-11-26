from app.orchestration.agents.teacher_agent import TeacherAgent
from app.orchestration.state.assistant_state import AssistantGraphState


class ConversationalTeacherNode:
    """Like `TeacherNode`, but also reads/writes conversation `history` for multi-turn context.

    Kept separate from `TeacherNode` (used by the Phase 2/3 `/teacher/explain` endpoint) rather than
    modifying it in place — that endpoint is already shipped and tested as stateless; this node is for
    the new conversational assistant flow specifically, so the older one stays untouched.
    """

    def __init__(self, teacher_agent: TeacherAgent) -> None:
        self._teacher_agent = teacher_agent

    async def __call__(self, state: AssistantGraphState) -> dict:
        question = state["question"]
        response = await self._teacher_agent.explain(
            question=question,
            grade_level=state["grade_level"],
            subject=state.get("subject"),
            context_chunks=state.get("retrieved_chunks") or None,
            history=state.get("history") or None,
        )
        return {"response": response, "history": [(question, response.explanation)]}
