from dataclasses import dataclass

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage


@dataclass(frozen=True)
class IntentPromptVersion:
    version: str
    system_template: str

    def build_messages(self, message: str) -> list[BaseMessage]:
        return [SystemMessage(content=self.system_template), HumanMessage(content=message)]


INTENT_PROMPT_V1 = IntentPromptVersion(
    version="intent-v1",
    system_template=(
        "Classify what a K-12 student is asking for. Respond with exactly one intent: "
        "'explain_concept' if they're asking what/why/how about an academic topic, "
        "'generate_quiz' if they're asking to create/make/get a quiz, test, or practice questions, "
        "'unsupported' for anything else (off-topic, inappropriate, or not educational)."
    ),
)

CURRENT_INTENT_PROMPT = INTENT_PROMPT_V1
