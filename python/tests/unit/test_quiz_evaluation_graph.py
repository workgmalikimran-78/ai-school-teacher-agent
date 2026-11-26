import pytest

from app.ai.schemas import GeneratedQuizQuestion, QuestionFeedback, QuizEvaluationResult, RecommendationItem
from app.orchestration.graphs.quiz_evaluation_graph import build_quiz_evaluation_graph
from app.orchestration.nodes.recommendation_node import RecommendationNode


class FakeEvaluationNode:
    def __init__(self, result: QuizEvaluationResult) -> None:
        self.result = result

    async def __call__(self, state):
        return {"evaluation": self.result}


class FakeRecommendationAgent:
    def __init__(self, recommendations: list[RecommendationItem]) -> None:
        self.recommendations = recommendations
        self.called_with = None

    async def recommend(self, wrong_feedback, grade_level, subject=None):
        self.called_with = wrong_feedback
        return self.recommendations


@pytest.mark.asyncio
async def test_evaluation_result_flows_into_recommendation_node():
    evaluation = QuizEvaluationResult(
        score=1,
        total=2,
        feedback=[
            QuestionFeedback(question_text="Q1", is_correct=True, explanation="Correct!", topic="addition"),
            QuestionFeedback(question_text="Q2", is_correct=False, explanation="...", topic="fractions"),
        ],
    )
    recommendations = [RecommendationItem(topic="fractions", source="Textbook", snippet="...")]
    fake_recommendation_agent = FakeRecommendationAgent(recommendations)

    graph = build_quiz_evaluation_graph(
        FakeEvaluationNode(evaluation), RecommendationNode(fake_recommendation_agent)
    )

    result = await graph.ainvoke(
        {
            "questions": [GeneratedQuizQuestion(question_text="Q1", options=["A", "B"], correct_option_index=0)],
            "submitted_answers": [0],
            "grade_level": "Grade 5",
            "subject": "Math",
            "evaluation": None,
            "recommendations": None,
        }
    )

    assert result["evaluation"] == evaluation
    assert result["recommendations"] == recommendations
    assert fake_recommendation_agent.called_with == evaluation.feedback
