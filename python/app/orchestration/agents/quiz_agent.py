import structlog
from langchain_core.runnables import Runnable

from app.ai.prompts.quiz_prompts import CURRENT_QUIZ_PROMPT, QuizPromptVersion
from app.ai.schemas import QuizGenerationResponse

logger = structlog.get_logger(__name__)


class QuizAgent:
    """Generates a multiple-choice quiz for a topic/grade/subject.

    Same injected-`Runnable` pattern as `TeacherAgent`: never depends on a concrete LLM provider.
    """

    def __init__(self, structured_model: Runnable, prompt_version: QuizPromptVersion = CURRENT_QUIZ_PROMPT) -> None:
        self._structured_model = structured_model
        self._prompt_version = prompt_version

    async def generate(
        self,
        topic: str,
        grade_level: str,
        subject: str,
        question_count: int,
        context_text: str | None = None,
    ) -> QuizGenerationResponse:
        messages = self._prompt_version.build_messages(topic, grade_level, subject, question_count, context_text)
        result = await self._structured_model.ainvoke(messages)

        raw_message = result.get("raw")
        usage = getattr(raw_message, "usage_metadata", None) if raw_message is not None else None
        logger.info(
            "quiz_agent_llm_call",
            prompt_version=self._prompt_version.version,
            grade_level=grade_level,
            subject=subject,
            question_count=question_count,
            input_tokens=usage.get("input_tokens") if usage else None,
            output_tokens=usage.get("output_tokens") if usage else None,
            total_tokens=usage.get("total_tokens") if usage else None,
        )

        return result["parsed"]
