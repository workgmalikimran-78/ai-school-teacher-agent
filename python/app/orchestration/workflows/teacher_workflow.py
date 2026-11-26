from functools import lru_cache

from langgraph.graph.state import CompiledStateGraph

from app.ai.llm_factory import get_chat_model
from app.ai.schemas import TeacherExplanationResponse, TeacherLLMOutput
from app.core.config import Settings, get_settings
from app.orchestration.agents.lazy_rag_agent import LazyRagAgent
from app.orchestration.agents.teacher_agent import TeacherAgent
from app.orchestration.graphs.teacher_graph import build_teacher_graph
from app.orchestration.nodes.rag_retrieval_node import RagRetrievalNode
from app.orchestration.nodes.teacher_node import TeacherNode


def build_teacher_agent(settings: Settings) -> TeacherAgent:
    chat_model = get_chat_model(settings)
    structured_model = chat_model.with_structured_output(TeacherLLMOutput, include_raw=True)
    return TeacherAgent(structured_model)


@lru_cache
def get_teacher_workflow() -> CompiledStateGraph:
    """Builds the graph once, cached — so, per AD-24, `RagAgent` must be constructed lazily: the input
    guardrail (Phase 5) can now short-circuit a request before it ever reaches retrieval, and eagerly
    building the embeddings client here would otherwise fail (or waste an API call) for every blocked
    request, not just legitimate ones that actually need RAG.
    """
    settings = get_settings()
    rag_agent = LazyRagAgent(top_k=settings.rag_top_k)
    teacher_agent = build_teacher_agent(settings)
    return build_teacher_graph(RagRetrievalNode(rag_agent), TeacherNode(teacher_agent))


async def _invoke_teacher_graph(question: str, grade_level: str, subject: str | None = None) -> dict:
    workflow = get_teacher_workflow()
    return await workflow.ainvoke(
        {
            "question": question,
            "grade_level": grade_level,
            "subject": subject,
            "retrieved_chunks": None,
            "response": None,
            "input_guardrail_result": None,
            "output_guardrail_result": None,
        }
    )


async def run_teacher_explanation(
    question: str, grade_level: str, subject: str | None = None
) -> TeacherExplanationResponse:
    result = await _invoke_teacher_graph(question, grade_level, subject)
    return result["response"]


async def run_teacher_explanation_with_diagnostics(
    question: str, grade_level: str, subject: str | None = None
) -> dict:
    """Same graph invocation as `run_teacher_explanation`, but returns the full state dict (guardrail
    results, retrieved chunks included) rather than just the response — used by the API route to build
    an accurate audit event without duplicating the graph invocation.
    """
    return await _invoke_teacher_graph(question, grade_level, subject)
