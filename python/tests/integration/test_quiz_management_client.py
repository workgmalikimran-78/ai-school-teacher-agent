import pytest

from app.ai.schemas import GeneratedQuizQuestion, QuizEvaluationResult
from app.core.config import Settings
from app.integration.mcp.quiz_management_client import evaluate_assignment


@pytest.mark.asyncio
async def test_evaluate_assignment_round_trips_through_real_mcp_server():
    """Exercises the real stdio MCP server process (not a mock) end-to-end, for the one tool that
    doesn't require an LLM call (all-correct scoring is fully deterministic) — proves the typed client
    wrapper's serialization (`GeneratedQuizQuestion.model_dump()` -> MCP -> `QuizEvaluationResult.model_validate()`)
    actually works against the real `quiz_management_server.py`, not just against fakes.
    """
    settings = Settings(_env_file=None)
    questions = [
        GeneratedQuizQuestion(question_text="2+2?", options=["3", "4"], correct_option_index=1, topic="addition")
    ]

    result = await evaluate_assignment(settings, questions, submitted_answers=[1], grade_level="Grade 3")

    assert isinstance(result, QuizEvaluationResult)
    assert result.score == 1
    assert result.total == 1
    assert result.feedback[0].is_correct is True
