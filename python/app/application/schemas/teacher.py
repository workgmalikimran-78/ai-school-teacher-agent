from pydantic import BaseModel, Field


class TeacherExplainRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    grade_level: str = Field(min_length=1, max_length=50)
    subject: str | None = Field(default=None, max_length=100)
