from typing import TypedDict

from app.ai.schemas import TeacherExplanationResponse
from app.orchestration.agents.rag_agent import RetrievedChunk
from app.quality.guardrails.schemas import GuardrailResult


class TeacherGraphState(TypedDict):
    question: str
    grade_level: str
    subject: str | None
    retrieved_chunks: list[RetrievedChunk] | None
    response: TeacherExplanationResponse | None
    input_guardrail_result: GuardrailResult | None
    output_guardrail_result: GuardrailResult | None
