"""Usage: python try_it.py "how do I reset the router?" [FOLDER]

Asks the server a question the way an AI app does, so you can check it without one."""
import asyncio
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

HERE = Path(__file__).parent


async def ask(question: str, folder: str):
    server = StdioServerParameters(command=sys.executable, args=[str(HERE / "server.py"), folder])
    async with Client(server) as client:
        print("Tools:", ", ".join(tool.name for tool in (await client.list_tools()).tools))
        reply = await client.call_tool("search_notes", {"question": question, "limit": 3})
        for found in reply.structured_content["result"] or [{"note": "nothing found", "text": ""}]:
            print(f"\n{found['note']}\n  " + found["text"].replace("\n", "\n  "))


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    folder = sys.argv[2] if len(sys.argv) == 3 else str(HERE / "example-notes")
    if not Path(folder).is_dir():
        sys.exit(f"There is no folder called {folder}.")
    asyncio.run(ask(sys.argv[1], folder))
