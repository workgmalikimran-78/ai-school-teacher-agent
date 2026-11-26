from app.ai.schemas import TeacherExplanationResponse
from app.quality.guardrails.output_guardrails import check_output
from app.quality.monitoring.metrics import guardrail_blocks_total

SAFE_FALLBACK_MESSAGE = (
    "I'm not able to share that response. Let's try rephrasing your question."
)


class OutputGuardrailNode:
    """Reusable, independently-testable node: runs deterministic output guardrails on the Teacher
    Agent's generated explanation. Only applied to the explain-concept path for now — not quiz
    generation (see ARCHITECTURE_DECISIONS.md for why that's a deliberate scope cut, not an oversight).

    When the output is blocked, the response is replaced with a safe fallback rather than ever letting
    the offending text reach the API consumer.
    """

    async def __call__(self, state: dict) -> dict:
        response: TeacherExplanationResponse | None = state.get("response")
        if response is None:
            return {"output_guardrail_result": None}

        retrieved_chunks = state.get("retrieved_chunks") or []
        retrieved_document_ids = {chunk.document_id for chunk in retrieved_chunks}

        result = check_output(
            response.explanation,
            grade_level=state.get("grade_level"),
            citations=response.citations,
            retrieved_document_ids=retrieved_document_ids,
        )

        if result.blocked:
            for violation in result.violations:
                if violation.severity == "block":
                    guardrail_blocks_total.labels(direction="output", rule=violation.rule).inc()
            return {
                "response": TeacherExplanationResponse(explanation=SAFE_FALLBACK_MESSAGE, key_points=[]),
                "output_guardrail_result": result,
            }

        return {"output_guardrail_result": result}
