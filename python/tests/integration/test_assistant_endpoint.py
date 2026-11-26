import httpx
import pytest
from httpx import ASGITransport

from app.ai.schemas import IntentClassification, TeacherExplanationResponse
from app.main import app


class FakeCompiledGraph:
    def __init__(self, result: dict) -> None:
        self.result = result
        self.last_config = None

    async def ainvoke(self, state, config=None):
        self.last_config = config
        return self.result


@pytest.mark.asyncio
async def test_ask_returns_explanation_for_explain_intent_and_echoes_conversation_id():
    response = TeacherExplanationResponse(explanation="A fraction is part of a whole.", key_points=["..."])
    app.state.assistant_workflow = FakeCompiledGraph(
        {"intent": IntentClassification(intent="explain_concept"), "response": response, "quiz_response": None, "unsupported_message": None}
    )

    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        http_response = await client.post(
            "/api/v1/assistant/ask",
            json={"message": "What is a fraction?", "grade_level": "Grade 5", "subject": "Math"},
        )

    assert http_response.status_code == 200
    body = http_response.json()
    assert body["intent"] == "explain_concept"
    assert body["explanation"]["explanation"] == response.explanation
    assert body["quiz"] is None
    assert "conversation_id" in body and body["conversation_id"]


@pytest.mark.asyncio
async def test_ask_reuses_provided_conversation_id_as_thread_id():
    fake_graph = FakeCompiledGraph(
        {"intent": IntentClassification(intent="unsupported"), "response": None, "quiz_response": None, "unsupported_message": "..."}
    )
    app.state.assistant_workflow = fake_graph

    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        http_response = await client.post(
            "/api/v1/assistant/ask",
            json={"message": "hi", "grade_level": "Grade 5", "conversation_id": "existing-convo-42"},
        )

    assert http_response.status_code == 200
    assert http_response.json()["conversation_id"] == "existing-convo-42"
    assert fake_graph.last_config == {"configurable": {"thread_id": "existing-convo-42"}}


@pytest.mark.asyncio
async def test_ask_rejects_blank_message():
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/assistant/ask", json={"message": "", "grade_level": "Grade 5"}
        )

    assert response.status_code == 422
