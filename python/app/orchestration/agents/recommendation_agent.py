from app.ai.schemas import QuestionFeedback, RecommendationItem
from app.orchestration.agents.rag_agent import RagRetriever


class RecommendationAgent:
    """Recommends approved curriculum content to review, based on topics a student got wrong.

    Reuses the same `RagAgent` built in Phase 3 (RAG) — a recommendation here is just a retrieval query
    scoped to the student's grade (and subject, when known), run once per distinct wrong topic.
    """

    def __init__(self, rag_agent: RagRetriever) -> None:
        self._rag_agent = rag_agent

    async def recommend(
        self, wrong_feedback: list[QuestionFeedback], grade_level: str, subject: str | None = None
    ) -> list[RecommendationItem]:
        topics = {item.topic or item.question_text for item in wrong_feedback if not item.is_correct}

        recommendations: list[RecommendationItem] = []
        for topic in topics:
            chunks = await self._rag_agent.retrieve(topic, grade_level=grade_level, subject=subject)
            for chunk in chunks[:1]:
                recommendations.append(
                    RecommendationItem(
                        topic=topic,
                        source=chunk.source,
                        chapter=chunk.chapter,
                        snippet=chunk.content[:280],
                    )
                )

        return recommendations
