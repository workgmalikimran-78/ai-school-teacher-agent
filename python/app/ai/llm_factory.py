from langchain.chat_models import init_chat_model
from langchain_core.runnables import Runnable

from app.ai.models.providers import validate_provider
from app.core.config import Settings


def get_chat_model(settings: Settings) -> Runnable:
    """Build the configured chat model, wrapped with a fallback model when configured.

    Provider/model selection is entirely env-driven (`LLM_PROVIDER`/`LLM_MODEL`), so switching between
    Anthropic, OpenAI, and Gemini never requires a code change in callers of this factory.
    """
    validate_provider(settings.llm_provider)

    primary = init_chat_model(
        model=settings.llm_model,
        model_provider=settings.llm_provider,
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
    )

    if settings.llm_fallback_provider and settings.llm_fallback_model:
        validate_provider(settings.llm_fallback_provider)
        fallback = init_chat_model(
            model=settings.llm_fallback_model,
            model_provider=settings.llm_fallback_provider,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )
        return primary.with_fallbacks([fallback])

    return primary
