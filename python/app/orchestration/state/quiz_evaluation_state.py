from typing import TypedDict

from app.ai.schemas import GeneratedQuizQuestion, QuizEvaluationResult, RecommendationItem


class QuizEvaluationGraphState(TypedDict):
    questions: list[GeneratedQuizQuestion]
    submitted_answers: list[int]
    grade_level: str
    subject: str | None

    evaluation: QuizEvaluationResult | None
    recommendations: list[RecommendationItem] | None
