import asyncio
import os
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def load_env(path=".env"):
    env = dict(os.environ)
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


async def main():
    params = StdioServerParameters(
        command=sys.executable, args=["server.py"], env=load_env())
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("TOOLS:", [t.name for t in tools.tools])
            r = await session.call_tool("get_latest_cot", {})
            print("get_latest_cot ->", r.content[0].text)
            s = await session.call_tool(
                "cot_positioning_signal", {"lookback": 52})
            print("cot_positioning_signal ->", s.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
