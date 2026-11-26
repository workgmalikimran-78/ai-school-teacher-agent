import uuid

from fastapi import APIRouter, Request

from app.application.schemas.assistant import AssistantAskRequest, AssistantAskResponse
from app.orchestration.workflows.assistant_workflow import run_assistant
from app.quality.monitoring.tracing import tracer

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/ask", response_model=AssistantAskResponse)
async def ask(request: AssistantAskRequest, http_request: Request) -> AssistantAskResponse:
    conversation_id = request.conversation_id or str(uuid.uuid4())
    workflow = http_request.app.state.assistant_workflow

    with tracer.start_as_current_span("assistant_graph.invoke"):
        result = await run_assistant(
            workflow, request.message, request.grade_level, request.subject, conversation_id
        )

    intent = result["intent"].intent if result.get("intent") else "unsupported"
    return AssistantAskResponse(
        conversation_id=conversation_id,
        intent=intent,
        explanation=result.get("response"),
        quiz=result.get("quiz_response"),
        message=result.get("unsupported_message"),
    )
