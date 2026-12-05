"""Minimal MCP client reaching the server over Streamable HTTP.
Start the server first (see README), then: python http_client_example.py
"""
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

URL = "http://127.0.0.1:8000/mcp"


async def main():
    async with streamablehttp_client(URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("TOOLS:", [t.name for t in tools.tools])
            r = await session.call_tool("get_latest_cot", {})
            print("get_latest_cot ->", r.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
