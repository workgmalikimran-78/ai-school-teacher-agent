from typing import Literal

from pydantic import BaseModel, Field


class RagCitation(BaseModel):
    document_id: str | None = None
    source: str | None = None
    chapter: str | None = None
    topic: str | None = None
    page_number: int | None = None


class TeacherLLMOutput(BaseModel):
    """The schema bound to the model via `with_structured_output`.

    Deliberately excludes citations: the model has no reliable way to know a chunk's real document_id
    or page_number, so asking it to produce that field risks hallucinated metadata. Citations are
    attached afterward, deterministically, from the retrieval results that were actually used.
    """

    explanation: str = Field(description="A clear, grade-appropriate explanation of the concept")
    key_points: list[str] = Field(description="The 2-5 most important takeaways, as short bullet points")
    suggested_follow_up: str | None = Field(
        default=None, description="An optional follow-up question to check the student's understanding"
    )


class TeacherExplanationResponse(BaseModel):
    explanation: str
    key_points: list[str]
    suggested_follow_up: str | None = None
    citations: list[RagCitation] = Field(
        default_factory=list,
        description="Approved curriculum sources the explanation was grounded in, if any were retrieved",
    )


class IntentClassification(BaseModel):
    intent: Literal["explain_concept", "generate_quiz", "unsupported"] = Field(
        description=(
            "explain_concept: the student is asking what/why/how about an academic topic. "
            "generate_quiz: the student/teacher is asking to create a quiz, test, or practice questions. "
            "unsupported: anything else (off-topic, inappropriate, or not an educational request)."
        )
    )


class GeneratedQuizQuestion(BaseModel):
    question_text: str
    options: list[str] = Field(min_length=2, max_length=6)
    correct_option_index: int
    topic: str | None = Field(default=None, description="The specific sub-topic this question tests")


class QuizGenerationResponse(BaseModel):
    title: str
    questions: list[GeneratedQuizQuestion]


class WrongAnswerExplanation(BaseModel):
    question_text: str
    explanation: str = Field(description="A grade-appropriate explanation of why the correct answer is right")


class WrongAnswerExplanations(BaseModel):
    """The schema bound to the model via `with_structured_output` for batch feedback generation."""

    items: list[WrongAnswerExplanation]


class QuestionFeedback(BaseModel):
    question_text: str
    is_correct: bool
    explanation: str = Field(description="Why the correct answer is right, grade-appropriate")
    topic: str | None = None


class QuizEvaluationResult(BaseModel):
    score: int
    total: int
    feedback: list[QuestionFeedback]


class RecommendationItem(BaseModel):
    topic: str | None = None
    source: str | None = None
    chapter: str | None = None
    snippet: str
