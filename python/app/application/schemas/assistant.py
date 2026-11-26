from pydantic import BaseModel, Field

from app.ai.schemas import QuizGenerationResponse, TeacherExplanationResponse


class AssistantAskRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    grade_level: str = Field(min_length=1, max_length=50)
    subject: str | None = Field(default=None, max_length=100)
    conversation_id: str | None = Field(
        default=None, description="Omit to start a new conversation; echoed back to continue it"
    )


class AssistantAskResponse(BaseModel):
    conversation_id: str
    intent: str
    explanation: TeacherExplanationResponse | None = None
    quiz: QuizGenerationResponse | None = None
    message: str | None = Field(default=None, description="Set only when intent could not be handled")
