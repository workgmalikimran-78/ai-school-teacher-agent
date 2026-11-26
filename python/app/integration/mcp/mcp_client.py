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
    """
    params = StdioServerParameters(command=command, args=args, cwd=cwd)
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
