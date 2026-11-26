import pytest

from app.ai.schemas import TeacherExplanationResponse
from app.orchestration.nodes.conversational_teacher_node import ConversationalTeacherNode


class FakeTeacherAgent:
    def __init__(self, response: TeacherExplanationResponse) -> None:
        self.response = response
        self.called_with = None

    async def explain(self, question, grade_level, subject=None, context_chunks=None, history=None):
        self.called_with = {"question": question, "history": history}
        return self.response


@pytest.mark.asyncio
async def test_node_passes_history_to_agent_and_appends_new_turn():
    response = TeacherExplanationResponse(explanation="A fraction is part of a whole.", key_points=["..."])
    agent = FakeTeacherAgent(response)
    node = ConversationalTeacherNode(agent)
    prior_history = [("What is math?", "Math is the study of numbers.")]

    result = await node(
        {
            "question": "What is a fraction?",
            "grade_level": "Grade 5",
            "subject": "Math",
            "history": prior_history,
            "retrieved_chunks": None,
        }
    )

    assert agent.called_with["history"] == prior_history
    assert result["response"] == response
    assert result["history"] == [("What is a fraction?", "A fraction is part of a whole.")]


@pytest.mark.asyncio
async def test_node_handles_empty_history_on_first_turn():
    response = TeacherExplanationResponse(explanation="...", key_points=["..."])
    agent = FakeTeacherAgent(response)
    node = ConversationalTeacherNode(agent)

    result = await node({"question": "Q1", "grade_level": "Grade 5", "subject": None, "history": []})

    assert agent.called_with["history"] is None
    assert result["history"] == [("Q1", response.explanation)]
