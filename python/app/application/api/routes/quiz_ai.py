from fastapi import APIRouter

from app.ai.schemas import QuizGenerationResponse
from app.application.schemas.quiz_ai import EvaluateQuizRequest, EvaluateQuizResponse, GenerateQuizRequest
from app.core.config import get_settings
from app.integration.mcp.quiz_management_client import generate_quiz
from app.orchestration.workflows.quiz_evaluation_workflow import run_quiz_evaluation
from app.quality.monitoring.tracing import tracer

router = APIRouter(prefix="/quiz", tags=["quiz"])


@router.post("/generate", response_model=QuizGenerationResponse)
async def generate(request: GenerateQuizRequest) -> QuizGenerationResponse:
    with tracer.start_as_current_span("quiz_generation.invoke"):
        return await generate_quiz(
            get_settings(), request.topic, request.grade_level, request.subject, request.question_count
        )


@router.post("/evaluate", response_model=EvaluateQuizResponse)
async def evaluate(request: EvaluateQuizRequest) -> EvaluateQuizResponse:
    with tracer.start_as_current_span("quiz_evaluation.invoke"):
        evaluation, recommendations = await run_quiz_evaluation(
            request.questions, request.submitted_answers, request.grade_level, request.subject
        )
    return EvaluateQuizResponse(evaluation=evaluation, recommendations=recommendations)
