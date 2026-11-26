from app.quality.guardrails.input_guardrails import check_input
from app.quality.monitoring.metrics import guardrail_blocks_total


class InputGuardrailNode:
    """Reusable, independently-testable node: runs deterministic input guardrails on the student's
    question/message before any LLM call is made.
    """

    async def __call__(self, state: dict) -> dict:
        result = check_input(state["question"])
        for violation in result.violations:
            if violation.severity == "block":
                guardrail_blocks_total.labels(direction="input", rule=violation.rule).inc()
        return {"input_guardrail_result": result}


def route_after_input_guardrail(state: dict) -> str:
    result = state.get("input_guardrail_result")
    return "blocked" if result and result.blocked else "continue"
