import os
from contextlib import asynccontextmanager
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class McpToolError(Exception):
    pass


@asynccontextmanager
async def mcp_stdio_session(command: str, args: list[str], cwd: str | None = None):
    """Spawns an MCP server as a subprocess over stdio and yields an initialized `ClientSession`.

    Deliberately independent of the orchestration layer's agent implementations — a node calling
    `call_mcp_tool` has no idea whether the tool is backed by an LLM call, a database, or static logic.

    Passes the full parent environment through explicitly (`env=os.environ.copy()`) rather than relying
    on the MCP SDK's default: `StdioServerParameters` with no `env` falls back to
    `get_default_environment()`, which only inherits a small, deliberate security allowlist
    (`HOME`/`LOGNAME`/`PATH`/`SHELL`/`TERM`/`USER` on Linux) — a sensible default for connecting to
    arbitrary *third-party* MCP servers, but wrong here: the spawned process is our own first-party
    `mcp_servers/` code, running in the same trusted container, and needs the same `ANTHROPIC_API_KEY`/
    `LLM_PROVIDER`/etc. the parent process has. Without this, every tool call that constructs its own LLM
    client (e.g. `generate_quiz`) silently ran with none of that configuration — invisible until the first
    time anyone exercised this path with a real provider API key configured, since a missing key and a
    missing network path both surface as the same generic connection failure.
    """
    params = StdioServerParameters(command=command, args=args, cwd=cwd, env=os.environ.copy())
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


async def call_mcp_tool(
    command: str, args: list[str], tool_name: str, arguments: dict[str, Any], cwd: str | None = None
) -> dict[str, Any]:
    # Raising from inside the `async with mcp_stdio_session(...)` block would propagate through
    # anyio's TaskGroup.__aexit__ (stdio_client manages one internally) and arrive at the caller
    # wrapped in a BaseExceptionGroup instead of a plain McpToolError. Fetching the result inside the
    # block but only inspecting/raising on it after the block has cleanly exited avoids that.
    async with mcp_stdio_session(command, args, cwd) as session:
        result = await session.call_tool(tool_name, arguments)

    if result.isError:
        message = "".join(block.text for block in result.content if hasattr(block, "text"))
        raise McpToolError(f"MCP tool '{tool_name}' returned an error: {message}")

    if result.structuredContent is None:
        raise McpToolError(f"MCP tool '{tool_name}' returned no structured content")

    return result.structuredContent
