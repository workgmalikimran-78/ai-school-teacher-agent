from app.orchestration.agents.recommendation_agent import RecommendationAgent
from app.orchestration.state.quiz_evaluation_state import QuizEvaluationGraphState


class RecommendationNode:
    """Direct in-process call (not MCP) — reuses the Phase 3 `RagAgent` the same way the Teacher
    Agent's retrieval node does.
    """

    def __init__(self, recommendation_agent: RecommendationAgent) -> None:
        self._recommendation_agent = recommendation_agent

    async def __call__(self, state: QuizEvaluationGraphState) -> dict:
        evaluation = state["evaluation"]
        if evaluation is None:
            return {"recommendations": []}

        recommendations = await self._recommendation_agent.recommend(
            evaluation.feedback, grade_level=state["grade_level"], subject=state.get("subject")
        )
        return {"recommendations": recommendations}
