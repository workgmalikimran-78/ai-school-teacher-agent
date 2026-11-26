import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass

from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore

from app.core.config import Settings
from app.data.ingestion.chunking import split_into_chunks
from app.data.ingestion.document_metadata import DocumentMetadata
from app.data.ingestion.text_extraction import extract_pages


@dataclass
class IngestionResult:
    document_id: str
    chunk_count: int


def _clean(text: str) -> str:
    return re.sub(r"[ \t]+", " ", text).strip()


async def ingest_document(
    filename: str,
    content: bytes,
    metadata: DocumentMetadata,
    vector_store_factory: Callable[[], VectorStore],
    settings: Settings,
) -> IngestionResult:
    """The document ingestion pipeline: validate -> extract -> clean -> chunk -> enrich metadata ->
    embed -> persist to the vector store. Chunking is done per-page so each chunk can be attributed to
    the page it actually came from.

    `vector_store_factory` is resolved lazily, only once there's actually something to embed — it's not
    free to build (it constructs the embedding provider's client, which validates API credentials), so
    an unsupported file type must fail on that cheap, deterministic check first rather than on a
    confusing credentials error from infrastructure that was never needed for this request.
    """
    document_id = str(uuid.uuid4())
    pages = extract_pages(filename, content)

    documents: list[Document] = []
    for page_number, page_text in pages:
        for chunk in split_into_chunks(_clean(page_text), settings):
            chunk_metadata = {
                "document_id": document_id,
                "subject": metadata.subject,
                "grade_level": metadata.grade_level,
                "source": metadata.source or filename,
            }
            if metadata.chapter is not None:
                chunk_metadata["chapter"] = metadata.chapter
            if metadata.topic is not None:
                chunk_metadata["topic"] = metadata.topic
            if metadata.curriculum is not None:
                chunk_metadata["curriculum"] = metadata.curriculum
            if page_number is not None:
                chunk_metadata["page_number"] = page_number

            documents.append(Document(page_content=chunk, metadata=chunk_metadata))

    if documents:
        await vector_store_factory().aadd_documents(documents)

    return IngestionResult(document_id=document_id, chunk_count=len(documents))
