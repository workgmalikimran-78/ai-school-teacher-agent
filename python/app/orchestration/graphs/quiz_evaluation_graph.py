from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.orchestration.nodes.evaluation_node import EvaluationNode
from app.orchestration.nodes.recommendation_node import RecommendationNode
from app.orchestration.state.quiz_evaluation_state import QuizEvaluationGraphState


def build_quiz_evaluation_graph(
    evaluation_node: EvaluationNode, recommendation_node: RecommendationNode
) -> CompiledStateGraph:
    """evaluate -> recommend -> END — a sequential multi-agent pipeline: score + explain wrong answers
    (Evaluation Agent, via MCP), then recommend related curriculum content to review (Recommendation
    Agent, reusing the Phase 3 RAG Agent) based on what the student got wrong.
    """
    graph = StateGraph(QuizEvaluationGraphState)
    graph.add_node("evaluate", evaluation_node)
    graph.add_node("recommend", recommendation_node)
    graph.add_edge(START, "evaluate")
    graph.add_edge("evaluate", "recommend")
    graph.add_edge("recommend", END)
    return graph.compile()
