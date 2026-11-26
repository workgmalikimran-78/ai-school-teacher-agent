from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph

from app.ai.llm_factory import get_chat_model
from app.ai.schemas import IntentClassification, TeacherLLMOutput
from app.core.config import Settings
from app.orchestration.agents.intent_classifier_agent import IntentClassifierAgent
from app.orchestration.agents.lazy_rag_agent import LazyRagAgent
from app.orchestration.agents.teacher_agent import TeacherAgent
from app.orchestration.graphs.assistant_graph import build_assistant_graph
from app.orchestration.nodes.conversational_teacher_node import ConversationalTeacherNode
from app.orchestration.nodes.intent_classifier_node import IntentClassifierNode
from app.orchestration.nodes.quiz_generation_node import QuizGenerationNode
from app.orchestration.nodes.rag_retrieval_node import RagRetrievalNode
from app.orchestration.nodes.unsupported_intent_node import UnsupportedIntentNode


def build_assistant_workflow(
    settings: Settings, checkpointer: BaseCheckpointSaver | None = None
) -> CompiledStateGraph:
    chat_model = get_chat_model(settings)

    intent_agent = IntentClassifierAgent(chat_model.with_structured_output(IntentClassification, include_raw=True))
    teacher_agent = TeacherAgent(chat_model.with_structured_output(TeacherLLMOutput, include_raw=True))

    return build_assistant_graph(
        IntentClassifierNode(intent_agent),
        RagRetrievalNode(LazyRagAgent(top_k=settings.rag_top_k)),
        ConversationalTeacherNode(teacher_agent),
        QuizGenerationNode(settings),
        UnsupportedIntentNode(),
        checkpointer=checkpointer,
    )


async def run_assistant(
    graph: CompiledStateGraph, question: str, grade_level: str, subject: str | None, conversation_id: str
) -> dict:
    config = {"configurable": {"thread_id": conversation_id}}
    return await graph.ainvoke(
        {
            "question": question,
            "grade_level": grade_level,
            "subject": subject,
            "history": [],
            "intent": None,
            "retrieved_chunks": None,
            "response": None,
            "quiz_response": None,
            "unsupported_message": None,
            "input_guardrail_result": None,
            "output_guardrail_result": None,
        },
        config=config,
    )
