from __future__ import annotations

import asyncio
from contextlib import AsyncExitStack
from typing import Any, Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPToolClient:
    """
    Minimal MCP stdio client that spawns a local server script.
    """

    def __init__(self, server_script_path: str) -> None:
        self.server_script_path = server_script_path
        self._exit_stack = AsyncExitStack()
        self.session: Optional[ClientSession] = None

    async def __aenter__(self) -> "MCPToolClient":
        server_params = StdioServerParameters(
            command="python",
            args=[self.server_script_path],
            env=None,
        )
        stdio_transport = await self._exit_stack.enter_async_context(stdio_client(server_params))
        read_stream, write_stream = stdio_transport

        self.session = await self._exit_stack.enter_async_context(ClientSession(read_stream, write_stream))
        await self.session.initialize()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self._exit_stack.aclose()

    async def list_tools(self) -> list[str]:
        assert self.session is not None
        resp = await self.session.list_tools()
        return [t.name for t in resp.tools]

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        assert self.session is not None
        result = await self.session.call_tool(name, arguments)
        # result.content est souvent une liste de "content blocks"
        # mais pour un tool qui retourne du JSON, c’est généralement déjà exploitable.
        return result
