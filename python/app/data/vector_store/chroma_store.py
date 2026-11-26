from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import VectorStore

from app.ai.embeddings.embedding_factory import get_embeddings
from app.core.config import Settings, get_settings


def build_vector_store(settings: Settings, embeddings: Embeddings) -> VectorStore:
    """Connects to a Chroma server when `CHROMA_HOST` is set (e.g. the `chromadb` Docker Compose
    service), otherwise falls back to an embedded, disk-persisted Chroma instance for simple local dev.
    """
    if settings.chroma_host:
        return Chroma(
            collection_name=settings.chroma_collection_name,
            embedding_function=embeddings,
            host=settings.chroma_host,
            port=settings.chroma_port,
        )

    return Chroma(
        collection_name=settings.chroma_collection_name,
        embedding_function=embeddings,
        persist_directory=settings.chroma_persist_directory,
    )


@lru_cache
def get_shared_vector_store() -> VectorStore:
    settings = get_settings()
    return build_vector_store(settings, get_embeddings(settings))
