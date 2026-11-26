from app.ai.schemas import GeneratedQuizQuestion, QuizEvaluationResult, QuizGenerationResponse
from app.core.config import Settings
from app.integration.mcp.mcp_client import call_mcp_tool

_SERVER_ARGS = ["-m", "mcp_servers.quiz_management_server"]


async def generate_quiz(
    settings: Settings,
    topic: str,
    grade_level: str,
    subject: str,
    question_count: int,
    context_text: str | None = None,
) -> QuizGenerationResponse:
    result = await call_mcp_tool(
        command=settings.mcp_python_executable,
        args=_SERVER_ARGS,
        tool_name="generate_quiz",
        arguments={
            "topic": topic,
            "grade_level": grade_level,
            "subject": subject,
            "question_count": question_count,
            "context_text": context_text,
        },
    )
    return QuizGenerationResponse.model_validate(result)


async def evaluate_assignment(
    settings: Settings,
    questions: list[GeneratedQuizQuestion],
    submitted_answers: list[int],
    grade_level: str,
) -> QuizEvaluationResult:
    result = await call_mcp_tool(
        command=settings.mcp_python_executable,
        args=_SERVER_ARGS,
        tool_name="evaluate_assignment",
        arguments={
            "questions": [question.model_dump() for question in questions],
            "submitted_answers": submitted_answers,
            "grade_level": grade_level,
        },
    )
    return QuizEvaluationResult.model_validate(result)
