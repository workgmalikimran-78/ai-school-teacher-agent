import pytest
from langchain_core.messages import AIMessage

from app.ai.schemas import TeacherLLMOutput
from app.orchestration.agents.rag_agent import RetrievedChunk
from app.orchestration.agents.teacher_agent import TeacherAgent


class FakeStructuredModel:
    """Mimics the shape of `chat_model.with_structured_output(Schema, include_raw=True)`."""

    def __init__(self, raw: AIMessage, parsed: TeacherLLMOutput) -> None:
        self.raw = raw
        self.parsed = parsed
        self.last_messages = None

    async def ainvoke(self, messages):
        self.last_messages = messages
        return {"raw": self.raw, "parsed": self.parsed}


@pytest.mark.asyncio
async def test_explain_returns_parsed_response_and_builds_grade_appropriate_prompt():
    parsed = TeacherLLMOutput(
        explanation="Fractions represent parts of a whole.",
        key_points=["A fraction has a numerator and a denominator."],
        suggested_follow_up="Can you give me an example of a fraction?",
    )
    raw = AIMessage(content="...", usage_metadata={"input_tokens": 10, "output_tokens": 20, "total_tokens": 30})
    fake_model = FakeStructuredModel(raw=raw, parsed=parsed)
    agent = TeacherAgent(fake_model)

    result = await agent.explain(question="What is a fraction?", grade_level="Grade 5", subject="Math")

    assert result.explanation == parsed.explanation
    assert result.key_points == parsed.key_points
    assert result.citations == []
    system_message, human_message = fake_model.last_messages
    assert "Grade 5" in system_message.content
    assert "Math" in system_message.content
    assert human_message.content == "What is a fraction?"


@pytest.mark.asyncio
async def test_explain_handles_missing_usage_metadata_gracefully():
    parsed = TeacherLLMOutput(explanation="...", key_points=["..."])
    raw = AIMessage(content="...")
    agent = TeacherAgent(FakeStructuredModel(raw=raw, parsed=parsed))

    result = await agent.explain(question="Why is the sky blue?", grade_level="Grade 3")

    assert result.explanation == parsed.explanation


@pytest.mark.asyncio
async def test_explain_grounds_response_with_citations_when_context_chunks_given():
    parsed = TeacherLLMOutput(explanation="Fractions are parts of a whole.", key_points=["..."])
    raw = AIMessage(content="...")
    fake_model = FakeStructuredModel(raw=raw, parsed=parsed)
    agent = TeacherAgent(fake_model)
    chunks = [
        RetrievedChunk(
            content="A fraction represents a part of a whole number.",
            document_id="doc-1",
            source="Math Grade 5 Textbook",
            chapter="Chapter 3",
            topic="Fractions",
            page_number=42,
            score=0.12,
        )
    ]

    result = await agent.explain(
        question="What is a fraction?", grade_level="Grade 5", subject="Math", context_chunks=chunks
    )

    assert len(result.citations) == 1
    assert result.citations[0].source == "Math Grade 5 Textbook"
    assert result.citations[0].page_number == 42

    system_message, _ = fake_model.last_messages
    assert "Source 1" in system_message.content
    assert "A fraction represents a part of a whole number." in system_message.content


@pytest.mark.asyncio
async def test_explain_has_no_citations_when_no_context_chunks_given():
    parsed = TeacherLLMOutput(explanation="...", key_points=["..."])
    agent = TeacherAgent(FakeStructuredModel(raw=AIMessage(content="..."), parsed=parsed))

    result = await agent.explain(question="What is gravity?", grade_level="Grade 4", context_chunks=[])

    assert result.citations == []
