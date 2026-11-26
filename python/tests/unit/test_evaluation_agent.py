import pytest
from langchain_core.messages import AIMessage

from app.ai.schemas import GeneratedQuizQuestion, WrongAnswerExplanation, WrongAnswerExplanations
from app.orchestration.agents.evaluation_agent import EvaluationAgent


class FakeStructuredModel:
    def __init__(self, parsed: WrongAnswerExplanations) -> None:
        self.parsed = parsed
        self.called = False
        self.last_messages = None

    async def ainvoke(self, messages):
        self.called = True
        self.last_messages = messages
        return {"raw": AIMessage(content="..."), "parsed": self.parsed}


def _question(text: str, correct_index: int, topic: str = "math") -> GeneratedQuizQuestion:
    return GeneratedQuizQuestion(question_text=text, options=["A", "B"], correct_option_index=correct_index, topic=topic)


@pytest.mark.asyncio
async def test_evaluate_never_calls_llm_when_all_answers_are_correct():
    fake_model = FakeStructuredModel(WrongAnswerExplanations(items=[]))
    agent = EvaluationAgent(fake_model)
    questions = [_question("Q1", 0), _question("Q2", 1)]

    result = await agent.evaluate(questions, submitted_answers=[0, 1], grade_level="Grade 5")

    assert fake_model.called is False
    assert result.score == 2
    assert result.total == 2
    assert all(item.is_correct for item in result.feedback)
    assert all(item.explanation == "Correct!" for item in result.feedback)


@pytest.mark.asyncio
async def test_evaluate_calls_llm_only_for_wrong_answers_and_merges_feedback():
    fake_model = FakeStructuredModel(
        WrongAnswerExplanations(items=[WrongAnswerExplanation(question_text="Q2", explanation="B is correct because...")])
    )
    agent = EvaluationAgent(fake_model)
    questions = [_question("Q1", 0), _question("Q2", 1)]

    result = await agent.evaluate(questions, submitted_answers=[0, 0], grade_level="Grade 5")

    assert fake_model.called is True
    assert result.score == 1
    assert result.total == 2
    q1_feedback = next(item for item in result.feedback if item.question_text == "Q1")
    q2_feedback = next(item for item in result.feedback if item.question_text == "Q2")
    assert q1_feedback.is_correct is True
    assert q2_feedback.is_correct is False
    assert q2_feedback.explanation == "B is correct because..."


@pytest.mark.asyncio
async def test_evaluate_falls_back_to_canned_explanation_if_llm_omits_a_question():
    fake_model = FakeStructuredModel(WrongAnswerExplanations(items=[]))
    agent = EvaluationAgent(fake_model)
    questions = [_question("Q1", 0)]

    result = await agent.evaluate(questions, submitted_answers=[1], grade_level="Grade 5")

    assert result.feedback[0].is_correct is False
    assert "A" in result.feedback[0].explanation


@pytest.mark.asyncio
async def test_evaluate_rejects_mismatched_answer_count():
    agent = EvaluationAgent(FakeStructuredModel(WrongAnswerExplanations(items=[])))

    with pytest.raises(ValueError):
        await agent.evaluate([_question("Q1", 0)], submitted_answers=[0, 1], grade_level="Grade 5")
