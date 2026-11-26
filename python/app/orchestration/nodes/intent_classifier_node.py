from app.orchestration.agents.intent_classifier_agent import IntentClassifierAgent
from app.orchestration.state.assistant_state import AssistantGraphState


class IntentClassifierNode:
    def __init__(self, intent_classifier_agent: IntentClassifierAgent) -> None:
        self._agent = intent_classifier_agent

    async def __call__(self, state: AssistantGraphState) -> dict:
        classification = await self._agent.classify(state["question"])
        return {"intent": classification}


def route_by_intent(state: AssistantGraphState) -> str:
    intent = state["intent"]
    return intent.intent if intent else "unsupported"
