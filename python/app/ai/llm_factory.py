from langchain.chat_models import init_chat_model
from langchain_core.runnables import Runnable

from app.ai.models.providers import validate_provider
from app.core.config import Settings

# Anthropic removed sampling parameters (temperature/top_p/top_k) entirely for the whole Claude 5 model
# family (Opus 5, Sonnet 5, Fable 5.1, and their variants) — sending `temperature` at all, even the
# default, returns a 400 "`temperature` is deprecated for this model" error. Older models (Claude 4.5 and
# earlier, e.g. Haiku 4.5) still accept and use it normally. Found via a real user's live API testing
# against their own ANTHROPIC_API_KEY — the first genuine LLM call this project has ever made — see
# ARCHITECTURE_DECISIONS.md AD-46.
_MODELS_WITHOUT_TEMPERATURE_SUPPORT = frozenset(
    {
        "claude-sonnet-5",
        "claude-sonnet-5-5",
        "claude-opus-5",
        "claude-fable-5",
        "claude-fable-5-1",
        "claude-mythos-5",
    }
)


def _supports_temperature(model: str) -> bool:
    return model not in _MODELS_WITHOUT_TEMPERATURE_SUPPORT


def _build_model(*, model: str, provider: str, temperature: float, max_tokens: int) -> Runnable:
    kwargs: dict = {"model": model, "model_provider": provider, "max_tokens": max_tokens}
    if _supports_temperature(model):
        kwargs["temperature"] = temperature
    return init_chat_model(**kwargs)


def get_chat_model(settings: Settings) -> Runnable:
    """Build the configured chat model, wrapped with a fallback model when configured.

    Provider/model selection is entirely env-driven (`LLM_PROVIDER`/`LLM_MODEL`), so switching between
    Anthropic, OpenAI, and Gemini never requires a code change in callers of this factory.
    """
    validate_provider(settings.llm_provider)

    primary = _build_model(
        model=settings.llm_model,
        provider=settings.llm_provider,
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
    )

    if settings.llm_fallback_provider and settings.llm_fallback_model:
        validate_provider(settings.llm_fallback_provider)
        fallback = _build_model(
            model=settings.llm_fallback_model,
            provider=settings.llm_fallback_provider,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )
        return primary.with_fallbacks([fallback])

    return primary
