"""Minimal, test-only MCP server exposing a single tool that echoes back an environment variable's
value from inside the spawned subprocess — used to prove (or catch a regression in) env var
propagation from the parent process, independent of any real LLM call.

Run directly for local testing: `python -m tests.fixtures.echo_env_mcp_server`
"""

import os

from mcp.server.fastmcp import FastMCP

mcp = FastMCP(name="echo-env-test-server")


@mcp.tool()
async def echo_env(var_name: str) -> str:
    """Returns the value of the given environment variable inside this subprocess, or "" if unset."""
    return os.environ.get(var_name, "")


if __name__ == "__main__":
    mcp.run(transport="stdio")
