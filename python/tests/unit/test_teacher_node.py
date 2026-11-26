import pytest

from app.ai.schemas import TeacherExplanationResponse
from app.orchestration.nodes.teacher_node import TeacherNode


class FakeTeacherAgent:
    def __init__(self, response: TeacherExplanationResponse) -> None:
        self.response = response
        self.called_with = None

    async def explain(self, question, grade_level, subject=None, context_chunks=None):
        self.called_with = {
            "question": question,
            "grade_level": grade_level,
            "subject": subject,
            "context_chunks": context_chunks,
        }
        return self.response


@pytest.mark.asyncio
async def test_teacher_node_delegates_to_agent_and_updates_state():
    response = TeacherExplanationResponse(explanation="...", key_points=["..."])
    agent = FakeTeacherAgent(response)
    node = TeacherNode(agent)

    result = await node(
        {"question": "What is gravity?", "grade_level": "Grade 4", "subject": "Science", "retrieved_chunks": None}
    )

    assert result == {"response": response}
    assert agent.called_with == {
        "question": "What is gravity?",
        "grade_level": "Grade 4",
        "subject": "Science",
        "context_chunks": None,
    }


@pytest.mark.asyncio
async def test_teacher_node_passes_retrieved_chunks_through_to_agent():
    response = TeacherExplanationResponse(explanation="...", key_points=["..."])
    agent = FakeTeacherAgent(response)
    node = TeacherNode(agent)
    chunks = ["placeholder-chunk"]

    await node({"question": "q", "grade_level": "Grade 5", "subject": None, "retrieved_chunks": chunks})

    assert agent.called_with["context_chunks"] == chunks
