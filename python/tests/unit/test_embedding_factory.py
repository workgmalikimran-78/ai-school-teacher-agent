import pytest

from app.ai.embeddings.embedding_factory import get_embeddings
from app.core.config import Settings


def test_get_embeddings_builds_configured_provider(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-placeholder-key")
    settings = Settings(_env_file=None, embedding_provider="openai", embedding_model="text-embedding-3-small")

    embeddings = get_embeddings(settings)

    assert embeddings.model == "text-embedding-3-small"


def test_get_embeddings_rejects_unsupported_provider():
    settings = Settings(_env_file=None, embedding_provider="anthropic")

    with pytest.raises(ValueError, match="Unsupported embedding provider"):
        get_embeddings(settings)
