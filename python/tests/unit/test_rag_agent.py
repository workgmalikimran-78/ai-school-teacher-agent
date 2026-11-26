import chromadb
import pytest
from langchain_chroma import Chroma
from langchain_core.documents import Document

from app.orchestration.agents.rag_agent import RagAgent
from tests.conftest import FakeEmbeddings


def make_store(collection_name: str) -> Chroma:
    client = chromadb.EphemeralClient()
    store = Chroma(collection_name=collection_name, embedding_function=FakeEmbeddings(), client=client)
    store.add_documents(
        [
            Document(
                page_content="A fraction represents a part of a whole.",
                metadata={
                    "document_id": "doc-math-5",
                    "grade_level": "Grade 5",
                    "subject": "Math",
                    "source": "Math Textbook",
                    "page_number": 10,
                },
            ),
            Document(
                page_content="Photosynthesis converts sunlight into energy.",
                metadata={
                    "document_id": "doc-science-6",
                    "grade_level": "Grade 6",
                    "subject": "Science",
                    "source": "Science Textbook",
                },
            ),
            Document(
                page_content="Multiplying fractions is done by multiplying numerators and denominators.",
                metadata={
                    "document_id": "doc-math-7",
                    "grade_level": "Grade 7",
                    "subject": "Math",
                    "source": "Advanced Math Textbook",
                },
            ),
        ]
    )
    return store


@pytest.mark.asyncio
async def test_retrieve_only_returns_chunks_matching_grade_level():
    store = make_store("test-rag-grade-filter")
    agent = RagAgent(store, top_k=10)

    results = await agent.retrieve("fractions", grade_level="Grade 5")

    assert len(results) == 1
    assert results[0].document_id == "doc-math-5"
    assert results[0].source == "Math Textbook"
    assert results[0].page_number == 10


@pytest.mark.asyncio
async def test_retrieve_filters_by_grade_level_and_subject_together():
    store = make_store("test-rag-grade-subject-filter")
    agent = RagAgent(store, top_k=10)

    results = await agent.retrieve("anything", grade_level="Grade 6", subject="Science")

    assert len(results) == 1
    assert results[0].document_id == "doc-science-6"


@pytest.mark.asyncio
async def test_retrieve_never_returns_a_different_grades_content():
    store = make_store("test-rag-isolation")
    agent = RagAgent(store, top_k=10)

    results = await agent.retrieve("fractions", grade_level="Grade 5", subject="Math")

    document_ids = {chunk.document_id for chunk in results}
    assert "doc-math-7" not in document_ids


@pytest.mark.asyncio
async def test_retrieve_returns_empty_list_when_no_grade_matches():
    store = make_store("test-rag-no-match")
    agent = RagAgent(store, top_k=10)

    results = await agent.retrieve("anything", grade_level="Grade 12")

    assert results == []
