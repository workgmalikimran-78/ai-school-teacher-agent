import sys

import pytest

from app.integration.mcp.mcp_client import McpToolError, call_mcp_tool

_SERVER_ARGS = ["-m", "mcp_servers.quiz_management_server"]


@pytest.mark.asyncio
async def test_call_mcp_tool_returns_structured_content_on_success():
    result = await call_mcp_tool(
        command=sys.executable,
        args=_SERVER_ARGS,
        tool_name="evaluate_assignment",
        arguments={
            "questions": [{"question_text": "2+2?", "options": ["3", "4"], "correct_option_index": 1}],
            "submitted_answers": [1],
            "grade_level": "Grade 3",
        },
    )

    assert result == {
        "score": 1,
        "total": 1,
        "feedback": [{"question_text": "2+2?", "is_correct": True, "explanation": "Correct!", "topic": None}],
    }


@pytest.mark.asyncio
async def test_call_mcp_tool_raises_on_unknown_tool():
    with pytest.raises(McpToolError, match="Unknown tool"):
        await call_mcp_tool(command=sys.executable, args=_SERVER_ARGS, tool_name="does_not_exist", arguments={})
