from app.ai.schemas import TeacherExplanationResponse

BLOCKED_INPUT_MESSAGE = (
    "I can't help with that request. Please rephrase your question so it's about a school subject."
)


class BlockedTeacherResponseNode:
    """Terminal node for `teacher_graph` when the input guardrail blocks a request — returns a safe,
    well-formed `TeacherExplanationResponse` rather than leaving `response` empty.
    """

    async def __call__(self, state: dict) -> dict:
        return {"response": TeacherExplanationResponse(explanation=BLOCKED_INPUT_MESSAGE, key_points=[])}


class BlockedAssistantResponseNode:
    """Terminal node for `assistant_graph` when the input guardrail blocks a request — reuses the same
    `unsupported_message` field the Intent Classifier's `unsupported` path already sets, since both mean
    "this request could not be fulfilled" from the API consumer's point of view.
    """

    async def __call__(self, state: dict) -> dict:
        return {"unsupported_message": BLOCKED_INPUT_MESSAGE}
