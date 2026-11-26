import pytest
from langchain_core.messages import AIMessage

from app.ai.schemas import GeneratedQuizQuestion, QuizGenerationResponse
from app.orchestration.agents.quiz_agent import QuizAgent


class FakeStructuredModel:
    def __init__(self, parsed: QuizGenerationResponse) -> None:
        self.parsed = parsed
        self.last_messages = None

    async def ainvoke(self, messages):
        self.last_messages = messages
        return {"raw": AIMessage(content="..."), "parsed": self.parsed}


@pytest.mark.asyncio
async def test_generate_returns_parsed_quiz_and_builds_prompt():
    parsed = QuizGenerationResponse(
        title="Fractions Quiz",
        questions=[
            GeneratedQuizQuestion(question_text="What is 1/2 + 1/2?", options=["1", "2"], correct_option_index=0)
        ],
    )
    fake_model = FakeStructuredModel(parsed)
    agent = QuizAgent(fake_model)

    result = await agent.generate(topic="Fractions", grade_level="Grade 5", subject="Math", question_count=1)

    assert result == parsed
    system_message, human_message = fake_model.last_messages
    assert "Grade 5" in system_message.content
    assert "Math" in system_message.content
    assert "1" in system_message.content  # question_count rendered
    assert "Fractions" in human_message.content


@pytest.mark.asyncio
async def test_generate_includes_context_text_when_given():
    parsed = QuizGenerationResponse(title="Quiz", questions=[])
    fake_model = FakeStructuredModel(parsed)
    agent = QuizAgent(fake_model)

    await agent.generate(
        topic="Fractions",
        grade_level="Grade 5",
        subject="Math",
        question_count=3,
        context_text="Fractions represent parts of a whole.",
    )

    system_message, _ = fake_model.last_messages
    assert "Fractions represent parts of a whole." in system_message.content
