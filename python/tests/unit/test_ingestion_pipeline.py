import chromadb
import pytest
from langchain_chroma import Chroma

from app.core.config import Settings
from app.core.exceptions import AppError
from app.data.ingestion.document_metadata import DocumentMetadata
from app.data.ingestion.pipeline import ingest_document
from tests.conftest import FakeEmbeddings


def make_store(collection_name: str) -> Chroma:
    client = chromadb.EphemeralClient()
    return Chroma(collection_name=collection_name, embedding_function=FakeEmbeddings(), client=client)


@pytest.mark.asyncio
async def test_ingest_document_chunks_and_persists_txt_with_metadata():
    store = make_store("test-ingest-txt")
    settings = Settings(_env_file=None, chunk_size=1000, chunk_overlap=0)
    metadata = DocumentMetadata(subject="Math", grade_level="Grade 5", chapter="Fractions", source="Textbook A")

    result = await ingest_document(
        "notes.txt", b"Fractions are parts of a whole number.", metadata, lambda: store, settings
    )

    assert result.chunk_count == 1
    stored = store.get(where={"document_id": result.document_id})
    assert stored["metadatas"][0]["subject"] == "Math"
    assert stored["metadatas"][0]["grade_level"] == "Grade 5"
    assert stored["metadatas"][0]["chapter"] == "Fractions"
    assert stored["metadatas"][0]["source"] == "Textbook A"
    assert "page_number" not in stored["metadatas"][0]


@pytest.mark.asyncio
async def test_ingest_document_defaults_source_to_filename_when_not_provided():
    store = make_store("test-ingest-default-source")
    settings = Settings(_env_file=None, chunk_size=1000, chunk_overlap=0)
    metadata = DocumentMetadata(subject="Science", grade_level="Grade 6")

    result = await ingest_document("photosynthesis.txt", b"Plants use sunlight.", metadata, lambda: store, settings)

    stored = store.get(where={"document_id": result.document_id})
    assert stored["metadatas"][0]["source"] == "photosynthesis.txt"


@pytest.mark.asyncio
async def test_ingest_document_tracks_page_numbers_for_pdf(monkeypatch):
    def fake_extract_pages(filename, content):
        return [(1, "Page one content about fractions."), (2, "Page two content about decimals.")]

    monkeypatch.setattr("app.data.ingestion.pipeline.extract_pages", fake_extract_pages)
    store = make_store("test-ingest-pdf-pages")
    settings = Settings(_env_file=None, chunk_size=1000, chunk_overlap=0)
    metadata = DocumentMetadata(subject="Math", grade_level="Grade 5")

    result = await ingest_document("textbook.pdf", b"irrelevant", metadata, lambda: store, settings)

    assert result.chunk_count == 2
    stored = store.get(where={"document_id": result.document_id})
    page_numbers = sorted(m["page_number"] for m in stored["metadatas"])
    assert page_numbers == [1, 2]


@pytest.mark.asyncio
async def test_ingest_document_never_builds_vector_store_when_file_type_is_rejected():
    """Regression test: the vector store factory constructs the embedding client, which validates API
    credentials — building it before file-type validation turned an unsupported-file-type request into
    a confusing 500 credentials error instead of a clean 400 (caught during manual Docker verification).
    """
    settings = Settings(_env_file=None)
    metadata = DocumentMetadata(subject="Math", grade_level="Grade 5")

    def explode():
        raise AssertionError("vector_store_factory must not be called for a rejected file type")

    with pytest.raises(AppError) as exc_info:
        await ingest_document("image.png", b"not-a-document", metadata, explode, settings)

    assert exc_info.value.status_code == 400
