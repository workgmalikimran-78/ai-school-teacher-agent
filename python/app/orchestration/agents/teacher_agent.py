import structlog
from langchain_core.runnables import Runnable

from app.ai.prompts.teacher_prompts import CURRENT_TEACHER_PROMPT, TeacherPromptVersion
from app.ai.schemas import RagCitation, TeacherExplanationResponse
from app.orchestration.agents.rag_agent import RetrievedChunk

logger = structlog.get_logger(__name__)


def _format_context(chunks: list[RetrievedChunk]) -> str:
    parts = []
    for index, chunk in enumerate(chunks, start=1):
        label_bits = [bit for bit in (chunk.source, chunk.chapter) if bit]
        label = f"Source {index}" + (f", {', '.join(label_bits)}" if label_bits else "")
        parts.append(f"[{label}]\n{chunk.content}")
    return "\n\n".join(parts)


def _citations_from(chunks: list[RetrievedChunk]) -> list[RagCitation]:
    return [
        RagCitation(
            document_id=chunk.document_id,
            source=chunk.source,
            chapter=chunk.chapter,
            topic=chunk.topic,
            page_number=chunk.page_number,
        )
        for chunk in chunks
    ]


class TeacherAgent:
    """Understands a student's question and explains the concept at their grade level.

    The chat model is injected as a `Runnable` that returns LangChain's `with_structured_output(...,
    include_raw=True)` shape (`{"raw": AIMessage, "parsed": TeacherLLMOutput}`), so this class never
    depends on a specific LLM provider and is trivial to test with a fake `Runnable`.
    """

    def __init__(
        self,
        structured_model: Runnable,
        prompt_version: TeacherPromptVersion = CURRENT_TEACHER_PROMPT,
    ) -> None:
        self._structured_model = structured_model
        self._prompt_version = prompt_version

    async def explain(
        self,
        question: str,
        grade_level: str,
        subject: str | None = None,
        context_chunks: list[RetrievedChunk] | None = None,
        history: list[tuple[str, str]] | None = None,
    ) -> TeacherExplanationResponse:
        context_text = _format_context(context_chunks) if context_chunks else None
        messages = self._prompt_version.build_messages(question, grade_level, subject, context_text, history)
        result = await self._structured_model.ainvoke(messages)

        raw_message = result.get("raw")
        usage = getattr(raw_message, "usage_metadata", None) if raw_message is not None else None
        logger.info(
            "teacher_agent_llm_call",
            prompt_version=self._prompt_version.version,
            grade_level=grade_level,
            subject=subject,
            grounded=context_chunks is not None,
            retrieved_chunk_count=len(context_chunks) if context_chunks else 0,
            history_turns=len(history) if history else 0,
            input_tokens=usage.get("input_tokens") if usage else None,
            output_tokens=usage.get("output_tokens") if usage else None,
            total_tokens=usage.get("total_tokens") if usage else None,
        )

        llm_output = result["parsed"]
        return TeacherExplanationResponse(
            explanation=llm_output.explanation,
            key_points=llm_output.key_points,
            suggested_follow_up=llm_output.suggested_follow_up,
            citations=_citations_from(context_chunks) if context_chunks else [],
        )
