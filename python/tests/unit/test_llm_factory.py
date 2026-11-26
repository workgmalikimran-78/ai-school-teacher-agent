import pytest
from langchain_core.runnables.fallbacks import RunnableWithFallbacks

from app.ai.llm_factory import get_chat_model
from app.core.config import Settings


def test_get_chat_model_builds_primary_only_when_no_fallback_configured():
    settings = Settings(_env_file=None, llm_provider="anthropic", llm_model="claude-sonnet-5")

    model = get_chat_model(settings)

    assert not isinstance(model, RunnableWithFallbacks)
    assert model.model == "claude-sonnet-5"


def test_get_chat_model_wraps_with_fallback_when_configured(monkeypatch):
    # Unlike Anthropic's client, OpenAI's eagerly validates that an API key is present at
    # construction time, so the fallback model needs a (fake) key just to be built.
    monkeypatch.setenv("OPENAI_API_KEY", "test-placeholder-key")
    settings = Settings(
        _env_file=None,
        llm_provider="anthropic",
        llm_model="claude-sonnet-5",
        llm_fallback_provider="openai",
        llm_fallback_model="gpt-4o-mini",
    )

    model = get_chat_model(settings)

    assert isinstance(model, RunnableWithFallbacks)


def test_get_chat_model_rejects_unsupported_provider():
    settings = Settings(_env_file=None, llm_provider="unsupported-provider")

    with pytest.raises(ValueError, match="Unsupported LLM provider"):
        get_chat_model(settings)
