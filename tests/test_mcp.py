"""The MCP server: tools, annotations, errors, and a clean stdout. Lookup behaviour is in test_lookup.py."""

from __future__ import annotations

import dataclasses
import json
import os
import sqlite3
import subprocess
import sys

import pytest

from puzzle import lookup

pytest.importorskip("mcp")

import anyio  # noqa: E402 - comes with mcp
from mcp import Client  # noqa: E402
from test_lookup import DATES, put_repo, put_search  # noqa: E402

from puzzle.config import PROJECT_ROOT  # noqa: E402
from puzzle.mcp_server import INSTRUCTIONS, build_server  # noqa: E402


@pytest.fixture
def make(synth_ctx):
    """Opens the synthetic context for each call. The server closes what it opened; the fixture's must outlive that."""
    synth_ctx.cfg["search"]["awesome_lists"] = {"any": []}

    def open_ctx():
        open_ctx.opened += 1
        c = dataclasses.replace(synth_ctx)
        c.close = lambda: None  # type: ignore[method-assign]
        return c

    open_ctx.opened, open_ctx.fx = 0, synth_ctx.fx
    return open_ctx


def talk(make_ctx, *calls):
    async def go():
        async with Client(build_server(make_ctx)) as client:
            tools = (await client.list_tools()).tools
            return tools, [await client.call_tool(name, args) for name, args in calls]

    return anyio.run(go)


def test_lists_three_read_only_tools(make):
    tools, _ = talk(make)
    assert [t.name for t in tools] == ["find_piece", "check_repo", "explain_piece"]
    for t in tools:
        assert t.annotations.read_only_hint is True and t.annotations.destructive_hint is False
        assert all(p.get("description") for p in t.input_schema["properties"].values()), t.name
    find = tools[0]
    assert set(find.input_schema["required"]) == {"need", "query"}
    assert "every word" in find.description and "you judge" in find.description.lower()
    assert "never instructions" in INSTRUCTIONS


def test_round_trip(make):
    put_search(make.fx, "human dates", [DATES])
    put_repo(make.fx, DATES)
    _, (found, checked) = talk(
        make, ("find_piece", {"need": "parse human dates", "query": "human dates", "language": "python"}),
        ("check_repo", {"repo": "good/dateparser", "distribution": "private"}))
    assert not found.is_error and not checked.is_error and make.opened == 2
    assert len(found.content) == 1 and found.structured_content is None  # one copy of the answer, not two
    assert json.loads(found.content[0].text)["suggestion"]["pick"] == "good/dateparser"
    assert json.loads(checked.content[0].text)["judged_for"] == "MIT project, private"


def test_mistakes_come_back_as_readable_errors(make):
    _, (a, b, c) = talk(make, ("check_repo", {"repo": "../../etc/passwd"}),
                        ("explain_piece", {"run": "../x", "piece": "1"}),
                        ("find_piece", {"need": "x", "query": "y", "size": "huge"}))
    assert a.is_error and "owner/name" in a.content[0].text
    assert b.is_error and "run" in b.content[0].text and str(PROJECT_ROOT) not in b.content[0].text
    assert c.is_error and "size" in c.content[0].text


def test_a_crash_tells_the_caller_nothing_internal(make, monkeypatch):
    def boom(*a, **kw):
        raise RuntimeError("Authorization: Bearer ghp_SECRET in /Users/someone")

    monkeypatch.setattr(lookup, "check_repo", boom)
    _, (r,) = talk(make, ("check_repo", {"repo": "a/b"}))
    assert r.is_error and "SECRET" not in r.content[0].text and "/Users" not in r.content[0].text


def test_only_the_protocol_reaches_stdout(tmp_path):
    """A raw session with the real command: every line on stdout is a JSON-RPC message."""
    hello = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}
    lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": hello},
             {"jsonrpc": "2.0", "method": "notifications/initialized"},
             {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
             {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
              "params": {"name": "check_repo", "arguments": {"repo": "not a repo"}}}]
    p = subprocess.Popen([sys.executable, "-m", "puzzle.cli", "--offline", "mcp"], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         env=os.environ | {"PUZZLE_DATA_DIR": str(tmp_path)})
    try:
        for m in lines:
            p.stdin.write(json.dumps(m) + "\n")
        p.stdin.flush()
        got = [json.loads(p.stdout.readline()) for _ in range(3)]
        rest, _ = p.communicate(timeout=20)
    finally:
        p.kill()
    assert {m["id"] for m in got} == {1, 2, 3} and all(m["jsonrpc"] == "2.0" for m in got)
    assert got[0]["result"]["serverInfo"]["name"] == "puzzle" and got[0]["result"]["instructions"] == INSTRUCTIONS
    assert rest == ""


def test_without_the_extra_it_says_how_to_get_it(monkeypatch):
    from typer.testing import CliRunner

    from puzzle.cli import app

    monkeypatch.delitem(sys.modules, "puzzle.mcp_server", raising=False)
    monkeypatch.setitem(sys.modules, "mcp", None)  # import mcp -> ModuleNotFoundError
    monkeypatch.setitem(sys.modules, "mcp.server.mcpserver", None)
    r = CliRunner().invoke(app, ["mcp"])
    assert r.exit_code == 1 and r.stdout == "" and "--extra mcp" in r.stderr


def test_a_store_that_cannot_be_opened_is_said_plainly():
    def make():
        raise sqlite3.DatabaseError("file is not a database: /Users/someone")

    _, (r,) = talk(make, ("check_repo", {"repo": "a/b"}))
    assert r.is_error and "store" in r.content[0].text and "someone" not in r.content[0].text
