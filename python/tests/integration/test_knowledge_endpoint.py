import chromadb
import httpx
import pytest
from httpx import ASGITransport
from langchain_chroma import Chroma

import app.application.api.routes.knowledge as knowledge_routes
from app.main import app
from tests.conftest import FakeEmbeddings


@pytest.mark.asyncio
async def test_upload_endpoint_ingests_a_txt_file_and_returns_chunk_count(monkeypatch, tmp_path):
    store = Chroma(
        collection_name="test-upload-endpoint",
        embedding_function=FakeEmbeddings(),
        client=chromadb.EphemeralClient(),
    )
    monkeypatch.setattr(knowledge_routes, "get_shared_vector_store", lambda: store)

    fake_storage = type("FakeStorage", (), {"save": lambda self, *a, **kw: str(tmp_path / "saved.txt")})()
    monkeypatch.setattr(knowledge_routes, "get_document_storage", lambda: fake_storage)

    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/knowledge/upload",
            files={"file": ("fractions.txt", b"Fractions are parts of a whole.", "text/plain")},
            data={"subject": "Math", "grade_level": "Grade 5", "chapter": "Fractions"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["chunk_count"] == 1
    assert body["subject"] == "Math"
    assert body["grade_level"] == "Grade 5"
    assert body["filename"] == "fractions.txt"

    stored = store.get(where={"document_id": body["document_id"]})
    assert stored["metadatas"][0]["chapter"] == "Fractions"


@pytest.mark.asyncio
async def test_upload_endpoint_rejects_unsupported_file_type(monkeypatch):
    store = Chroma(
        collection_name="test-upload-endpoint-rejects",
        embedding_function=FakeEmbeddings(),
        client=chromadb.EphemeralClient(),
    )
    monkeypatch.setattr(knowledge_routes, "get_shared_vector_store", lambda: store)

    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/knowledge/upload",
            files={"file": ("image.png", b"not-a-real-document", "image/png")},
            data={"subject": "Math", "grade_level": "Grade 5"},
        )

    assert response.status_code == 400
