import os
import sys

import pytest

from app.integration.mcp.mcp_client import McpToolError, call_mcp_tool

_SERVER_ARGS = ["-m", "mcp_servers.quiz_management_server"]
_ECHO_ENV_SERVER_ARGS = ["-m", "tests.fixtures.echo_env_mcp_server"]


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


@pytest.mark.asyncio
async def test_call_mcp_tool_passes_the_parent_processs_environment_to_the_subprocess(monkeypatch):
    """Regression test for a real bug found via live testing: `StdioServerParameters` with no explicit
    `env` falls back to the MCP SDK's own security allowlist (HOME/LOGNAME/PATH/SHELL/TERM/USER on
    Linux), which silently drops everything our own MCP servers actually need (ANTHROPIC_API_KEY,
    LLM_PROVIDER, etc.) — invisible until the first time anyone ran quiz generation with a real provider
    key configured. `mcp_stdio_session` now passes `env=os.environ.copy()` explicitly.
    """
    monkeypatch.setenv("MCP_TEST_PROBE", "hello-world")

    result = await call_mcp_tool(
        command=sys.executable,
        args=_ECHO_ENV_SERVER_ARGS,
        tool_name="echo_env",
        arguments={"var_name": "MCP_TEST_PROBE"},
    )

    assert result == {"result": "hello-world"}
