import structlog
from langchain_core.runnables import Runnable

from app.ai.prompts.intent_prompts import CURRENT_INTENT_PROMPT, IntentPromptVersion
from app.ai.schemas import IntentClassification

logger = structlog.get_logger(__name__)


class IntentClassifierAgent:
    """Classifies a free-text student message so the assistant graph can route it to the right agent."""

    def __init__(
        self, structured_model: Runnable, prompt_version: IntentPromptVersion = CURRENT_INTENT_PROMPT
    ) -> None:
        self._structured_model = structured_model
        self._prompt_version = prompt_version

    async def classify(self, message: str) -> IntentClassification:
        messages = self._prompt_version.build_messages(message)
        result = await self._structured_model.ainvoke(messages)
        classification = result["parsed"]
        logger.info("intent_classified", prompt_version=self._prompt_version.version, intent=classification.intent)
        return classification
