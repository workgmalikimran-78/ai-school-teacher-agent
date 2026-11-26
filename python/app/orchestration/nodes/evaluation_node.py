from app.core.config import Settings
from app.integration.mcp.quiz_management_client import evaluate_assignment
from app.orchestration.state.quiz_evaluation_state import QuizEvaluationGraphState


class EvaluationNode:
    """Calls the Quiz Management MCP server's `evaluate_assignment` tool."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def __call__(self, state: QuizEvaluationGraphState) -> dict:
        evaluation = await evaluate_assignment(
            self._settings,
            questions=state["questions"],
            submitted_answers=state["submitted_answers"],
            grade_level=state["grade_level"],
        )
        return {"evaluation": evaluation}
