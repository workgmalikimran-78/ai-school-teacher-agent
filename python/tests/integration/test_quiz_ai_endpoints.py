import httpx
import pytest
from httpx import ASGITransport

import app.application.api.routes.quiz_ai as quiz_ai_routes
from app.ai.schemas import (
    GeneratedQuizQuestion,
    QuestionFeedback,
    QuizEvaluationResult,
    QuizGenerationResponse,
    RecommendationItem,
)
from app.main import app


@pytest.mark.asyncio
async def test_generate_endpoint_returns_quiz(monkeypatch):
    quiz = QuizGenerationResponse(
        title="Fractions Quiz",
        questions=[GeneratedQuizQuestion(question_text="1/2 + 1/2?", options=["1", "2"], correct_option_index=0)],
    )

    async def fake_generate_quiz(settings, topic, grade_level, subject, question_count):
        assert topic == "Fractions"
        assert question_count == 3
        return quiz

    monkeypatch.setattr(quiz_ai_routes, "generate_quiz", fake_generate_quiz)

    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/quiz/generate",
            json={"topic": "Fractions", "grade_level": "Grade 5", "subject": "Math", "question_count": 3},
        )

    assert response.status_code == 200
    assert response.json()["title"] == "Fractions Quiz"


@pytest.mark.asyncio
async def test_evaluate_endpoint_returns_evaluation_and_recommendations(monkeypatch):
    evaluation = QuizEvaluationResult(
        score=1, total=1, feedback=[QuestionFeedback(question_text="Q1", is_correct=True, explanation="Correct!")]
    )
    recommendations = [RecommendationItem(topic="fractions", snippet="...")]

    async def fake_run_quiz_evaluation(questions, submitted_answers, grade_level, subject=None):
        return evaluation, recommendations

    monkeypatch.setattr(quiz_ai_routes, "run_quiz_evaluation", fake_run_quiz_evaluation)

    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/quiz/evaluate",
            json={
                "questions": [{"question_text": "Q1", "options": ["A", "B"], "correct_option_index": 0}],
                "submitted_answers": [0],
                "grade_level": "Grade 5",
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["evaluation"]["score"] == 1
    assert body["recommendations"][0]["topic"] == "fractions"


@pytest.mark.asyncio
async def test_evaluate_endpoint_rejects_empty_questions():
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/quiz/evaluate", json={"questions": [], "submitted_answers": [], "grade_level": "Grade 5"}
        )

    assert response.status_code == 422
