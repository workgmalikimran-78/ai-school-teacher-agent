from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.orchestration.nodes.blocked_input_node import BlockedTeacherResponseNode
from app.orchestration.nodes.input_guardrail_node import InputGuardrailNode, route_after_input_guardrail
from app.orchestration.nodes.output_guardrail_node import OutputGuardrailNode
from app.orchestration.nodes.rag_retrieval_node import RagRetrievalNode
from app.orchestration.nodes.teacher_node import TeacherNode
from app.orchestration.state.teacher_state import TeacherGraphState


def build_teacher_graph(
    rag_retrieval_node: RagRetrievalNode,
    teacher_node: TeacherNode,
    input_guardrail_node: InputGuardrailNode | None = None,
    output_guardrail_node: OutputGuardrailNode | None = None,
) -> CompiledStateGraph:
    """The Teacher Agent's LangGraph workflow: check input safety, retrieve relevant curriculum
    content, explain, then check output safety.

    input_guardrail -> {blocked -> END, continue -> retrieve -> teacher -> output_guardrail -> END}

    Guardrail nodes default to real instances rather than being required — every production caller gets
    them automatically, while tests that don't care about guardrail behavior can omit them with no
    boilerplate.
    """
    input_guardrail_node = input_guardrail_node or InputGuardrailNode()
    output_guardrail_node = output_guardrail_node or OutputGuardrailNode()

    graph = StateGraph(TeacherGraphState)
    graph.add_node("input_guardrail", input_guardrail_node)
    graph.add_node("blocked", BlockedTeacherResponseNode())
    graph.add_node("retrieve", rag_retrieval_node)
    graph.add_node("teacher", teacher_node)
    graph.add_node("output_guardrail", output_guardrail_node)

    graph.add_edge(START, "input_guardrail")
    graph.add_conditional_edges(
        "input_guardrail", route_after_input_guardrail, {"blocked": "blocked", "continue": "retrieve"}
    )
    graph.add_edge("blocked", END)
    graph.add_edge("retrieve", "teacher")
    graph.add_edge("teacher", "output_guardrail")
    graph.add_edge("output_guardrail", END)
    return graph.compile()
