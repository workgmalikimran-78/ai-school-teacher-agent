from langchain.embeddings import init_embeddings
from langchain_core.embeddings import Embeddings

from app.ai.models.providers import validate_embedding_provider
from app.core.config import Settings


def get_embeddings(settings: Settings) -> Embeddings:
    """Build the configured embedding model. Env-driven (`EMBEDDING_PROVIDER`/`EMBEDDING_MODEL`) like
    `get_chat_model`, so swapping embedding providers never requires a code change.

    Note: Anthropic has no embeddings API, so this is intentionally independent of `LLM_PROVIDER` — a
    deployment can use Claude for generation and OpenAI/Gemini embeddings for retrieval at the same time.
    """
    validate_embedding_provider(settings.embedding_provider)
    return init_embeddings(settings.embedding_model, provider=settings.embedding_provider)
