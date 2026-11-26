import operator
from typing import Annotated, TypedDict

from app.ai.schemas import IntentClassification, QuizGenerationResponse, TeacherExplanationResponse
from app.orchestration.agents.rag_agent import RetrievedChunk
from app.quality.guardrails.schemas import GuardrailResult


class AssistantGraphState(TypedDict):
    question: str
    grade_level: str
    subject: str | None
    history: Annotated[list[tuple[str, str]], operator.add]

    intent: IntentClassification | None
    retrieved_chunks: list[RetrievedChunk] | None
    response: TeacherExplanationResponse | None
    quiz_response: QuizGenerationResponse | None
    unsupported_message: str | None
    input_guardrail_result: GuardrailResult | None
    output_guardrail_result: GuardrailResult | None
