from app.orchestration.state.assistant_state import AssistantGraphState

FALLBACK_MESSAGE = (
    "I can help explain academic concepts or create a quiz for you. Could you rephrase your question as "
    "one of those?"
)


class UnsupportedIntentNode:
    async def __call__(self, state: AssistantGraphState) -> dict:
        return {"unsupported_message": FALLBACK_MESSAGE}
