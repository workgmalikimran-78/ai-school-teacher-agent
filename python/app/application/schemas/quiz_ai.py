from pydantic import BaseModel, Field

from app.ai.schemas import GeneratedQuizQuestion, QuizEvaluationResult, RecommendationItem


class GenerateQuizRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=200)
    grade_level: str = Field(min_length=1, max_length=50)
    subject: str = Field(min_length=1, max_length=100)
    question_count: int = Field(default=5, ge=1, le=20)


class EvaluateQuizRequest(BaseModel):
    questions: list[GeneratedQuizQuestion] = Field(min_length=1)
    submitted_answers: list[int]
    grade_level: str = Field(min_length=1, max_length=50)
    subject: str | None = Field(default=None, max_length=100)


class EvaluateQuizResponse(BaseModel):
    evaluation: QuizEvaluationResult
    recommendations: list[RecommendationItem]
