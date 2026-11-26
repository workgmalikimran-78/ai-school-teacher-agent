from app.core.config import Settings
from app.integration.mcp.quiz_management_client import generate_quiz
from app.orchestration.state.assistant_state import AssistantGraphState


class QuizGenerationNode:
    """Calls the Quiz Management MCP server's `generate_quiz` tool over the Model Context Protocol —
    this node never imports `QuizAgent` directly; it only knows how to call an MCP tool.
    """

    def __init__(self, settings: Settings, question_count: int | None = None) -> None:
        self._settings = settings
        self._question_count = question_count or settings.quiz_default_question_count

    async def __call__(self, state: AssistantGraphState) -> dict:
        quiz = await generate_quiz(
            self._settings,
            topic=state["question"],
            grade_level=state["grade_level"],
            subject=state.get("subject") or "General Studies",
            question_count=self._question_count,
        )
        return {"quiz_response": quiz}
