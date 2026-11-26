from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.orchestration.nodes.blocked_input_node import BlockedAssistantResponseNode
from app.orchestration.nodes.conversational_teacher_node import ConversationalTeacherNode
from app.orchestration.nodes.input_guardrail_node import InputGuardrailNode, route_after_input_guardrail
from app.orchestration.nodes.intent_classifier_node import IntentClassifierNode, route_by_intent
from app.orchestration.nodes.output_guardrail_node import OutputGuardrailNode
from app.orchestration.nodes.quiz_generation_node import QuizGenerationNode
from app.orchestration.nodes.rag_retrieval_node import RagRetrievalNode
from app.orchestration.nodes.unsupported_intent_node import UnsupportedIntentNode
from app.orchestration.state.assistant_state import AssistantGraphState


def build_assistant_graph(
    intent_classifier_node: IntentClassifierNode,
    rag_retrieval_node: RagRetrievalNode,
    conversational_teacher_node: ConversationalTeacherNode,
    quiz_generation_node: QuizGenerationNode,
    unsupported_intent_node: UnsupportedIntentNode,
    checkpointer: BaseCheckpointSaver | None = None,
    input_guardrail_node: InputGuardrailNode | None = None,
    output_guardrail_node: OutputGuardrailNode | None = None,
) -> CompiledStateGraph:
    """Routes a free-text student message to the right specialized agent, with guardrails at both ends.

    input_guardrail -> {blocked -> END, continue -> classify_intent -> {
        explain_concept -> retrieve -> teacher -> output_guardrail -> END,
        generate_quiz -> quiz -> END,
        unsupported -> unsupported -> END,
    }}

    The output guardrail only runs on the explain-concept path for now — see
    ARCHITECTURE_DECISIONS.md for why quiz generation's output isn't guardrail-checked yet (a
    deliberate scope cut, not an oversight).
    """
    input_guardrail_node = input_guardrail_node or InputGuardrailNode()
    output_guardrail_node = output_guardrail_node or OutputGuardrailNode()

    graph = StateGraph(AssistantGraphState)

    graph.add_node("input_guardrail", input_guardrail_node)
    graph.add_node("input_blocked", BlockedAssistantResponseNode())
    graph.add_node("classify_intent", intent_classifier_node)
    graph.add_node("retrieve", rag_retrieval_node)
    graph.add_node("teacher", conversational_teacher_node)
    graph.add_node("output_guardrail", output_guardrail_node)
    graph.add_node("quiz", quiz_generation_node)
    graph.add_node("unsupported", unsupported_intent_node)

    graph.add_edge(START, "input_guardrail")
    graph.add_conditional_edges(
        "input_guardrail", route_after_input_guardrail, {"blocked": "input_blocked", "continue": "classify_intent"}
    )
    graph.add_edge("input_blocked", END)
    graph.add_conditional_edges(
        "classify_intent",
        route_by_intent,
        {"explain_concept": "retrieve", "generate_quiz": "quiz", "unsupported": "unsupported"},
    )
    graph.add_edge("retrieve", "teacher")
    graph.add_edge("teacher", "output_guardrail")
    graph.add_edge("output_guardrail", END)
    graph.add_edge("quiz", END)
    graph.add_edge("unsupported", END)

    return graph.compile(checkpointer=checkpointer)
