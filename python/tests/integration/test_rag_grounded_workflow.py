import chromadb
import pytest
from langchain_chroma import Chroma
from langchain_core.messages import AIMessage

from app.ai.schemas import TeacherLLMOutput
from app.core.config import Settings
from app.data.ingestion.document_metadata import DocumentMetadata
from app.data.ingestion.pipeline import ingest_document
from app.orchestration.agents.rag_agent import RagAgent
from app.orchestration.agents.teacher_agent import TeacherAgent
from app.orchestration.graphs.teacher_graph import build_teacher_graph
from app.orchestration.nodes.rag_retrieval_node import RagRetrievalNode
from app.orchestration.nodes.teacher_node import TeacherNode
from tests.conftest import FakeEmbeddings


class FakeStructuredModel:
    def __init__(self, parsed: TeacherLLMOutput) -> None:
        self.parsed = parsed
        self.last_messages = None

    async def ainvoke(self, messages):
        self.last_messages = messages
        return {"raw": AIMessage(content="..."), "parsed": self.parsed}


@pytest.mark.asyncio
async def test_full_pipeline_ingest_then_retrieve_then_ground_the_answer():
    store = Chroma(
        collection_name="test-full-rag-pipeline",
        embedding_function=FakeEmbeddings(),
        client=chromadb.EphemeralClient(),
    )
    settings = Settings(_env_file=None, chunk_size=1000, chunk_overlap=0)

    ingestion_result = await ingest_document(
        "fractions.txt",
        b"A fraction represents a part of a whole number, written as numerator over denominator.",
        DocumentMetadata(subject="Math", grade_level="Grade 5", chapter="Chapter 3", source="Math Textbook"),
        lambda: store,
        settings,
    )

    rag_agent = RagAgent(store, top_k=4)
    fake_model = FakeStructuredModel(
        TeacherLLMOutput(explanation="A fraction is part of a whole.", key_points=["Has a numerator and denominator"])
    )
    teacher_agent = TeacherAgent(fake_model)
    graph = build_teacher_graph(RagRetrievalNode(rag_agent), TeacherNode(teacher_agent))

    result = await graph.ainvoke(
        {
            "question": "What is a fraction?",
            "grade_level": "Grade 5",
            "subject": "Math",
            "retrieved_chunks": None,
            "response": None,
        }
    )

    response = result["response"]
    assert len(response.citations) == 1
    assert response.citations[0].document_id == ingestion_result.document_id
    assert response.citations[0].source == "Math Textbook"
    assert response.citations[0].chapter == "Chapter 3"

    # Confirm the LLM was actually shown the retrieved textbook content, not just a bare question.
    system_message, _ = fake_model.last_messages
    assert "numerator over denominator" in system_message.content


@pytest.mark.asyncio
async def test_full_pipeline_grade_isolation_prevents_cross_grade_grounding():
    store = Chroma(
        collection_name="test-full-rag-pipeline-isolation",
        embedding_function=FakeEmbeddings(),
        client=chromadb.EphemeralClient(),
    )
    settings = Settings(_env_file=None, chunk_size=1000, chunk_overlap=0)

    await ingest_document(
        "grade7-fractions.txt",
        b"Advanced fraction operations for older students.",
        DocumentMetadata(subject="Math", grade_level="Grade 7"),
        lambda: store,
        settings,
    )

    rag_agent = RagAgent(store, top_k=4)
    fake_model = FakeStructuredModel(TeacherLLMOutput(explanation="...", key_points=["..."]))
    teacher_agent = TeacherAgent(fake_model)
    graph = build_teacher_graph(RagRetrievalNode(rag_agent), TeacherNode(teacher_agent))

    result = await graph.ainvoke(
        {
            "question": "What is a fraction?",
            "grade_level": "Grade 5",
            "subject": "Math",
            "retrieved_chunks": None,
            "response": None,
        }
    )

    assert result["response"].citations == []
