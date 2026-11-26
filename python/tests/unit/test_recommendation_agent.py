import pytest

from app.ai.schemas import QuestionFeedback
from app.orchestration.agents.rag_agent import RetrievedChunk
from app.orchestration.agents.recommendation_agent import RecommendationAgent


class FakeRagAgent:
    def __init__(self, chunks_by_query: dict[str, list[RetrievedChunk]]) -> None:
        self.chunks_by_query = chunks_by_query
        self.queries: list[str] = []

    async def retrieve(self, query, grade_level, subject=None):
        self.queries.append(query)
        return self.chunks_by_query.get(query, [])


def _chunk(content: str, source: str = "Textbook") -> RetrievedChunk:
    return RetrievedChunk(
        content=content, document_id="d1", source=source, chapter="Ch1", topic=None, page_number=None, score=0.1
    )


@pytest.mark.asyncio
async def test_recommend_returns_empty_when_no_wrong_answers():
    agent = RecommendationAgent(FakeRagAgent({}))

    result = await agent.recommend(
        [QuestionFeedback(question_text="Q1", is_correct=True, explanation="Correct!", topic="fractions")],
        grade_level="Grade 5",
    )

    assert result == []


@pytest.mark.asyncio
async def test_recommend_queries_once_per_distinct_wrong_topic():
    fake_rag = FakeRagAgent({"fractions": [_chunk("Fractions content")]})
    agent = RecommendationAgent(fake_rag)
    feedback = [
        QuestionFeedback(question_text="Q1", is_correct=False, explanation="...", topic="fractions"),
        QuestionFeedback(question_text="Q2", is_correct=False, explanation="...", topic="fractions"),
    ]

    result = await agent.recommend(feedback, grade_level="Grade 5", subject="Math")

    assert fake_rag.queries == ["fractions"]
    assert len(result) == 1
    assert result[0].topic == "fractions"
    assert result[0].snippet.startswith("Fractions content")


@pytest.mark.asyncio
async def test_recommend_falls_back_to_question_text_when_topic_missing():
    fake_rag = FakeRagAgent({"What is a fraction?": [_chunk("...")]})
    agent = RecommendationAgent(fake_rag)
    feedback = [QuestionFeedback(question_text="What is a fraction?", is_correct=False, explanation="...", topic=None)]

    await agent.recommend(feedback, grade_level="Grade 5")

    assert fake_rag.queries == ["What is a fraction?"]
