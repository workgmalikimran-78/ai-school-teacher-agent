from pydantic import BaseModel


class DocumentMetadata(BaseModel):
    subject: str
    grade_level: str
    chapter: str | None = None
    topic: str | None = None
    curriculum: str | None = None
    source: str | None = None
