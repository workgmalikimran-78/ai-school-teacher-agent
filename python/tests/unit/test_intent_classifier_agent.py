import pytest
from langchain_core.messages import AIMessage

from app.ai.schemas import IntentClassification
from app.orchestration.agents.intent_classifier_agent import IntentClassifierAgent


class FakeStructuredModel:
    def __init__(self, parsed: IntentClassification) -> None:
        self.parsed = parsed

    async def ainvoke(self, messages):
        return {"raw": AIMessage(content="..."), "parsed": self.parsed}


@pytest.mark.asyncio
async def test_classify_returns_parsed_intent():
    agent = IntentClassifierAgent(FakeStructuredModel(IntentClassification(intent="generate_quiz")))

    result = await agent.classify("Can you make me a quiz about fractions?")

    assert result.intent == "generate_quiz"
