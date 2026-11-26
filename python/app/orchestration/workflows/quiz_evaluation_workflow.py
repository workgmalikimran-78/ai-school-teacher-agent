from functools import lru_cache

from langgraph.graph.state import CompiledStateGraph

from app.ai.schemas import GeneratedQuizQuestion, QuizEvaluationResult, RecommendationItem
from app.core.config import Settings, get_settings
from app.orchestration.agents.lazy_rag_agent import LazyRagAgent
from app.orchestration.agents.recommendation_agent import RecommendationAgent
from app.orchestration.graphs.quiz_evaluation_graph import build_quiz_evaluation_graph
from app.orchestration.nodes.evaluation_node import EvaluationNode
from app.orchestration.nodes.recommendation_node import RecommendationNode


def build_quiz_evaluation_workflow(settings: Settings) -> CompiledStateGraph:
    recommendation_agent = RecommendationAgent(LazyRagAgent(top_k=settings.rag_top_k))
    return build_quiz_evaluation_graph(EvaluationNode(settings), RecommendationNode(recommendation_agent))


@lru_cache
def get_quiz_evaluation_workflow() -> CompiledStateGraph:
    return build_quiz_evaluation_workflow(get_settings())


async def run_quiz_evaluation(
    questions: list[GeneratedQuizQuestion], submitted_answers: list[int], grade_level: str, subject: str | None = None
) -> tuple[QuizEvaluationResult, list[RecommendationItem]]:
    graph = get_quiz_evaluation_workflow()
    result = await graph.ainvoke(
        {
            "questions": questions,
            "submitted_answers": submitted_answers,
            "grade_level": grade_level,
            "subject": subject,
            "evaluation": None,
            "recommendations": None,
        }
    )
    return result["evaluation"], result["recommendations"]
