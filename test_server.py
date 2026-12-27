"""These tests connect a real MCP client, as an AI app would."""
import asyncio
import os
import sys
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters

from notes import Notes
from server import make_server


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "router.md").write_text("Hold the reset button for 10 seconds.", encoding="utf-8")
    return tmp_path


def use(target, *calls):
    """Connect, make the calls, and return the tool names and the replies."""
    async def talk():
        async with Client(target) as client:
            tools = [t.name for t in (await client.list_tools()).tools]
            return tools, [await client.call_tool(name, values) for name, values in calls]
    return asyncio.run(talk())


def test_an_app_can_search_read_and_add(folder):
    tools, replies = use(make_server(Notes(folder)),
                         ("search_notes", {"question": "reset the router"}), ("read_note", {"name": "router.md"}),
                         ("add_note", {"title": "Wifi", "text": "Channel 6"}), ("list_notes", {}))
    assert tools == ["list_notes", "search_notes", "read_note", "outline_note", "list_tags", "recent_notes", "add_note"]
    assert not any(r.is_error for r in replies)
    assert replies[0].structured_content["result"][0]["note"] == "router.md"
    assert "10 seconds" in replies[1].content[0].text
    assert replies[3].structured_content["result"] == ["router.md", "wifi.md"]


def test_mistakes_reach_the_app_as_clear_errors(folder):
    _, replies = use(make_server(Notes(folder)), ("read_note", {"name": "../secret.txt"}), ("add_note", {"title": "", "text": "x"}))
    assert all(r.is_error for r in replies)
    assert "There is no note called" in replies[0].content[0].text and "needs a title" in replies[1].content[0].text


def test_read_only_offers_no_way_to_write(folder):
    tools, replies = use(make_server(Notes(folder), read_only=True), ("add_note", {"title": "a", "text": "b"}))
    assert "add_note" not in tools and replies[0].is_error
    assert [p.name for p in folder.iterdir()] == ["router.md"]


def test_the_real_program_works(folder):
    program = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).with_name("server.py")), str(folder)])
    _, replies = use(program, ("search_notes", {"question": "reset"}))
    assert replies[0].structured_content["result"] == [{"note": "router.md", "text": "Hold the reset button for 10 seconds."}]


def test_an_app_can_ask_what_changed_last(folder):
    (folder / "old.md").write_text("x", encoding="utf-8")
    os.utime(folder / "old.md", (1_600_000_000, 1_600_000_000))
    _, replies = use(make_server(Notes(folder)), ("recent_notes", {}), ("recent_notes", {"limit": 1}))
    assert [n["note"] for n in replies[0].structured_content["result"]] == ["router.md", "old.md"]
    assert replies[0].structured_content["result"][1]["changed"].startswith("2020-09-1")
    assert len(replies[1].structured_content["result"]) == 1
