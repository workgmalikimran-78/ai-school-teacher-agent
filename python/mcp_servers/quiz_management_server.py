"""Quiz Management MCP Server.

Exposes quiz generation and answer evaluation as MCP tools, backed by the same `QuizAgent` /
`EvaluationAgent` classes used elsewhere in the orchestration layer. Runs as an independent process
(stdio transport) — the orchestration layer talks to it only through the Model Context Protocol, never
by importing these tool functions directly, so this server could be swapped, moved, or reimplemented in
another language without the LangGraph nodes that call it ever knowing.

Run directly for local testing: `python -m mcp_servers.quiz_management_server`
"""

from mcp.server.fastmcp import FastMCP

from app.ai.llm_factory import get_chat_model
from app.ai.schemas import (
    GeneratedQuizQuestion,
    QuizEvaluationResult,
    QuizGenerationResponse,
    WrongAnswerExplanations,
)
from app.core.config import get_settings
from app.orchestration.agents.evaluation_agent import EvaluationAgent
from app.orchestration.agents.quiz_agent import QuizAgent

mcp = FastMCP(name="quiz-management")


def _quiz_agent() -> QuizAgent:
    settings = get_settings()
    model = get_chat_model(settings)
    structured_model = model.with_structured_output(QuizGenerationResponse, include_raw=True)
    return QuizAgent(structured_model)


def _evaluation_agent() -> EvaluationAgent:
    settings = get_settings()
    model = get_chat_model(settings)
    structured_model = model.with_structured_output(WrongAnswerExplanations, include_raw=True)
    return EvaluationAgent(structured_model)


@mcp.tool()
async def generate_quiz(
    topic: str, grade_level: str, subject: str, question_count: int, context_text: str | None = None
) -> QuizGenerationResponse:
    """Generate a multiple-choice quiz for a given topic, grade level, and subject."""
    return await _quiz_agent().generate(topic, grade_level, subject, question_count, context_text)


@mcp.tool()
async def evaluate_assignment(
    questions: list[GeneratedQuizQuestion], submitted_answers: list[int], grade_level: str
) -> QuizEvaluationResult:
    """Score a submitted set of multiple-choice answers and explain any wrong ones."""
    return await _evaluation_agent().evaluate(questions, submitted_answers, grade_level)


if __name__ == "__main__":
    mcp.run(transport="stdio")
