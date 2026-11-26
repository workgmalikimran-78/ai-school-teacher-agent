import time

from fastapi import APIRouter

from app.ai.schemas import TeacherExplanationResponse
from app.application.schemas.teacher import TeacherExplainRequest
from app.core.config import get_settings
from app.orchestration.workflows.teacher_workflow import run_teacher_explanation_with_diagnostics
from app.quality.auditing.audit_service import record_audit_event
from app.quality.monitoring.tracing import tracer

router = APIRouter(prefix="/teacher", tags=["teacher"])


def _guardrail_decisions(result: dict) -> list[str]:
    decisions = []
    for stage, key in (("input", "input_guardrail_result"), ("output", "output_guardrail_result")):
        guardrail_result = result.get(key)
        if guardrail_result:
            decisions.extend(f"{stage}:{violation.rule}:{violation.severity}" for violation in guardrail_result.violations)
    return decisions


@router.post("/explain", response_model=TeacherExplanationResponse)
async def explain(request: TeacherExplainRequest) -> TeacherExplanationResponse:
    settings = get_settings()
    started_at = time.monotonic()

    with tracer.start_as_current_span("teacher_graph.invoke"):
        result = await run_teacher_explanation_with_diagnostics(
            question=request.question, grade_level=request.grade_level, subject=request.subject
        )

    input_guardrail = result.get("input_guardrail_result")
    response_status = "blocked" if input_guardrail and input_guardrail.blocked else "success"
    retrieved_chunks = result.get("retrieved_chunks") or []

    await record_audit_event(
        settings,
        agent_name="teacher_agent",
        workflow_name="teacher_graph",
        started_at=started_at,
        response_status=response_status,
        model_name=settings.llm_model,
        prompt_version="teacher-v1",
        retrieved_document_ids=[chunk.document_id for chunk in retrieved_chunks if chunk.document_id],
        guardrail_decisions=_guardrail_decisions(result),
    )

    return result["response"]
