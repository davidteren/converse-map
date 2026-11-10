"""The stdio MCP server (F-11): the tools match the commands."""

import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import threading
from importlib.metadata import PackageNotFoundError
from pathlib import Path

import anyio
import pytest
from mcp import Client, StdioServerParameters

from converse_map import MapError, chunk, cli, embed, exact, index, search, server, store, walk
from converse_map.server import build_server
from conftest import FAKE_SECRET, failing, git, http_error
from test_index import db, index_json, run_cli, status_json
from test_index_embed import stop_with_paid_chunks
from test_search import lens, small_repo

HERE = Path(__file__).parent


@pytest.fixture
def anyio_backend():
    return "asyncio"


def tool_payload(result) -> dict:
    assert len(result.content) == 1
    text = result.content[0].text
    parsed = json.loads(text)
    assert "\n" not in text and text == json.dumps(parsed, separators=(",", ":"))
    assert result.structured_content == parsed
    return parsed


def tool_text(result) -> str:
    tool_payload(result)
    return result.content[0].text


def tool_message(result, name: str) -> str:
    """The core message on an error result. `name` stays so a failure says which tool."""
    payload = tool_payload(result)
    assert result.is_error is True, payload
    assert payload["message"] and payload["next"], (name, payload)
    return payload["message"]


def command_message(capsys, *args, code=2) -> str:
    status, out, err = run_cli(capsys, *args)
    assert status == code, err
    if code == 2:
        assert out == ""
    last = err.splitlines()[-1]
    assert last.startswith("conv-map: ")
    return last.removeprefix("conv-map: ")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def two_file_repo(tmp_path):
    return small_repo(tmp_path, {
        "lib/a.rb": "def alpha\n  1\nend\n",
        "lib/b.rb": "def beta\n  2\nend\n",
    })


def child_server(*args, cwd):
    return StdioServerParameters(command=sys.executable, args=["-m", "converse_map", "serve", *args], cwd=cwd)


@pytest.mark.anyio
async def test_status_on_an_indexed_repo_matches_the_command(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    built = build_server(str(sample_repo))
    async with Client(built) as client:
        result = await client.call_tool("status", {})
    assert result.is_error is False
    text = tool_text(result)
    parsed = json.loads(text)
    assert parsed == status_json(capsys, sample_repo)
    assert "\n" not in text and text == json.dumps(parsed, separators=(",", ":"))
    assert parsed["state"] == "ready" and parsed["model"] == embed.MODEL and parsed["last_indexed_at"]
    assert all("available" in entry for entry in parsed["lenses"])


@pytest.mark.anyio
async def test_status_with_no_index_is_a_normal_result(sample_repo):
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("status", {})
    assert result.is_error is False
    parsed = json.loads(tool_text(result))
    assert parsed["state"] == "missing" and "conv-map index" in parsed["reason"]
    estimate = parsed["estimate"]
    assert estimate["files"] >= 1 and estimate["bytes"] > 0
    assert estimate["tokens"] == "unknown" and estimate["cost"] == "unknown"
    assert "does not guess a price" in estimate["note"]


@pytest.mark.anyio
async def test_status_says_unknown_when_the_size_estimate_fails(sample_repo, monkeypatch):
    def fail(_repo):
        raise MapError("git could not list the files")

    monkeypatch.setattr(index, "rough_size", fail)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("status", {})
    assert result.is_error is False
    estimate = tool_payload(result)["estimate"]
    assert {estimate[key] for key in ("files", "bytes", "unreadable", "tokens", "cost")} == {"unknown"}
    assert estimate["note"] == f"the size estimate failed: git could not list the files. {index.ESTIMATE_NOTE}"


@pytest.mark.anyio
async def test_a_child_server_answers_status_without_a_key(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    with anyio.fail_after(30):
        async with Client(child_server("--repo", str(sample_repo), cwd=sample_repo)) as client:
            result = await client.call_tool("status", {})
    assert result.is_error is False
    parsed = json.loads(tool_text(result))
    assert parsed["state"] == "ready" and parsed["model"] == embed.MODEL and parsed["last_indexed_at"]


def test_a_child_with_stdin_closed_writes_nothing_and_exits_0(sample_repo):
    root = str(walk.repo_root(sample_repo))
    proc = subprocess.run(
        [sys.executable, "-m", "converse_map", "serve", "--repo", root],
        input=b"",
        capture_output=True,
        timeout=30,
        cwd=root,
        check=False,
    )
    assert proc.returncode == 0
    assert proc.stdout == b""
    assert proc.stderr.splitlines() == [f"serving {root}".encode()]


def test_a_stray_print_stays_off_the_protocol_channel():
    messages = [
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-11-25",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "0"},
            },
        },
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "stray", "arguments": {}}},
    ]
    payload = "".join(json.dumps(message) + "\n" for message in messages).encode()
    proc = subprocess.run(
        [sys.executable, str(HERE / "fixtures" / "serve_with_print.py")],
        input=payload,
        capture_output=True,
        timeout=30,
        cwd=HERE.parent,
        env={key: value for key, value in os.environ.items() if key != "PYTHONUNBUFFERED"},
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.splitlines()
    assert lines and all(json.loads(line)["jsonrpc"] == "2.0" for line in lines)
    assert b"stray" in proc.stderr and b"stray" not in proc.stdout


def test_serve_refuses_a_repo_flag_that_is_not_a_git_repo(tmp_path, capsys):
    code = cli.main(["serve", "--repo", str(tmp_path)])
    captured = capsys.readouterr()
    assert code == 2 and captured.out == ""
    assert f"not a git repository: {os.path.realpath(tmp_path)}" in captured.err


@pytest.mark.anyio
async def test_a_server_started_outside_a_repo_names_the_folder(tmp_path):
    folder = os.path.realpath(tmp_path)
    with anyio.fail_after(30):
        async with Client(child_server(cwd=tmp_path)) as client:
            instructions = client.instructions
            result = await client.call_tool("status", {})
            exact_result = await client.call_tool("exact", {"text": "x"})
    assert result.is_error is True
    assert tool_message(result, "status") == server.outside(f"not a git repository: {folder}")
    assert exact_result.is_error is True
    assert tool_message(exact_result, "exact") == server.outside(f"not a git repository: {folder}")
    assert instructions == server.outside(f"not a git repository: {folder}")


def test_a_server_started_outside_a_repo_prints_the_startup_line(tmp_path):
    folder = os.path.realpath(tmp_path)
    proc = subprocess.run(
        [sys.executable, "-m", "converse_map", "serve"],
        input=b"",
        capture_output=True,
        timeout=30,
        cwd=tmp_path,
        check=False,
    )
    assert proc.returncode == 0
    assert proc.stdout == b""
    assert proc.stderr.splitlines() == [f"not a git repository: {folder}; the tools will return an error".encode()]


@pytest.mark.anyio
async def test_serve_from_a_subfolder_binds_the_git_root(sample_repo):
    root = str(walk.repo_root(sample_repo))
    sub = sample_repo / "app" / "models"
    with anyio.fail_after(30):
        async with Client(child_server(cwd=sub)) as client:
            result = await client.call_tool("status", {})
    assert result.is_error is False
    parsed = json.loads(tool_text(result))
    assert parsed["repo"] == root
    assert parsed["state"] == "missing"


HOME_FOLDER = (
    "/Users/example is your home folder, and conv-map does not index it, because it holds private "
    "files that no deny list can name; use --repo with a folder that is its own git repo"
)


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("error", "message"),
    [
        (MapError(HOME_FOLDER), HOME_FOLDER),
        (FileNotFoundError(2, "No such file or directory"), "[Errno 2] No such file or directory"),  # a deleted folder
    ],
)
async def test_a_failed_resolution_keeps_its_own_message(monkeypatch, error, message):
    captured = {}

    def fail(_path):
        raise error

    def capture(built, line):
        captured["server"], captured["line"] = built, line

    monkeypatch.setattr(walk, "repo_root", fail)
    monkeypatch.setattr(server, "run_stdio", capture)
    assert cli.main(["serve"]) == 0
    built = captured["server"]
    assert captured["line"] == f"{message}; the tools will return an error"
    async with Client(built) as client:
        result = await client.call_tool("status", {})
    assert result.is_error is True
    assert tool_message(result, "status") == message


@pytest.mark.anyio
async def test_the_tool_list_states_what_each_tool_does(sample_repo):
    async with Client(build_server(str(sample_repo))) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    assert set(tools) == {"status", "search", "index", "exact"}  # test_exact.py checks the exact tool
    assert all(tool.output_schema is None for tool in tools.values())
    status, search_tool, index_tool = tools["status"], tools["search"], tools["index"]
    assert set(status.input_schema["properties"]) == {"repo"}
    assert "repo" not in status.input_schema.get("required", [])
    assert "repo field" in status.description and "estimate" in status.description
    assert "A person runs a first build" not in status.description
    assert status.annotations.read_only_hint is True
    assert status.annotations.idempotent_hint is True
    assert status.annotations.open_world_hint is False
    assert search_tool.annotations.read_only_hint is True
    assert search_tool.annotations.idempotent_hint is True
    assert search_tool.annotations.open_world_hint is True
    assert set(search_tool.input_schema["properties"]) == {"question", "limit", "repo"}
    assert search_tool.input_schema["required"] == ["question"]
    assert "ctx" not in index_tool.input_schema["properties"]
    assert "defaults to 8" in search_tool.description and "1 to 50" in search_tool.description
    assert "OpenRouter" in search_tool.description and "keyword hits still come back" in search_tool.description
    assert (
        "Prefer one focused question that names the behavior you need. "
        "If the first hits miss, ask at most one tighter follow-up, then fall back to grep or reading files. "
        "Do not skip `search` for a blind multi-grep thrash on “where is this handled” questions."
    ) in search_tool.description
    assert "needs a rebuild" in index_tool.description and "indexing" in index_tool.description
    assert 'exact string "rebuild"' in index_tool.description
    assert index_tool.annotations.read_only_hint is False
    assert index_tool.annotations.destructive_hint is True  # a rebuild deletes the index
    assert index_tool.annotations.idempotent_hint is False  # every build is a paid call
    assert index_tool.annotations.open_world_hint is True
    assert set(index_tool.input_schema["properties"]) == {"repo", "rebuild", "confirm"}
    assert index_tool.input_schema.get("required", []) == []


ASK_FIRST_STEPS = [
    server.NEXT_FIRST_BUILD,
    server.NEXT_SEARCH_INDEX,
    server.NEXT_REBUILD,
    server.NEXT_REBUILD_AFTER,
    server.NEXT_REBUILD_THEN_SEARCH,
    server.NEXT_CONFIRM,
    server.NEXT_UNTRACK,
]


@pytest.mark.anyio
async def test_each_text_that_leads_to_a_paid_build_says_to_ask_the_person_first(sample_repo):
    # PRD v1.10: an agent starts a first build or a rebuild only when the person asked for it in this session.
    async with Client(build_server(str(sample_repo))) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}
        searched = await client.call_tool("search", {"question": "invoice"})
    description = tools["index"].description
    assert "A first build or a rebuild sends the repo's code to OpenRouter and costs money" in description
    assert "only when the person asked for it in this session" in description
    for step in ASK_FIRST_STEPS:
        assert step.startswith("Ask the person first, and go on only when they say yes in this session. "), step
    assert "costs money" in server.NEXT_FIRST_BUILD
    assert tool_payload(searched)["next"] == server.NEXT_SEARCH_INDEX
    assert index.MISSING == "no index yet: run `conv-map index` (it uploads the code to OpenRouter and costs money)"
    assert server.NEXT_FIRST_BUILD.startswith("Ask the person first")
    assert "Ask the person before you call the index tool" in index.ESTIMATE_NOTE


@pytest.mark.anyio
async def test_search_through_the_server_matches_the_command(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    question = "sum of the line amounts"
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("search", {"question": question})
    assert result.is_error is False
    text = tool_text(result)
    parsed = json.loads(text)
    command = json.loads(run_cli(capsys, "search", question, "--repo", str(sample_repo), "--json")[1])
    assert parsed["hits"] == command["hits"]
    assert "\n" not in text and result.structured_content == parsed


@pytest.mark.anyio
async def test_the_index_tool_refreshes_one_changed_file_and_search_sees_it(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    path = sample_repo / "app/models/invoice.rb"
    path.write_text(path.read_text().replace("lines.sum(&:amount)", "lines.sum(&:amount) # ledger_marker_ep05"))
    async with Client(build_server(str(sample_repo))) as client:
        refreshed = await client.call_tool("index", {})
        found = await client.call_tool("search", {"question": "ledger_marker_ep05"})
    report = json.loads(tool_text(refreshed))
    hits = json.loads(tool_text(found))["hits"]
    assert refreshed.is_error is False and report["files"]["changed"] == 1
    assert any(hit["path"] == "app/models/invoice.rb" and "ledger_marker_ep05" in hit["snippet"] for hit in hits)


@pytest.mark.anyio
async def test_an_index_run_outside_the_server_is_visible_to_the_next_search(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    path = sample_repo / "app/models/invoice.rb"
    path.write_text(path.read_text().replace("lines.sum(&:amount)", "lines.sum(&:amount) # outside_marker_ep05"))
    index.run(str(sample_repo))
    async with Client(build_server(str(sample_repo))) as client:
        found = await client.call_tool("search", {"question": "outside_marker_ep05"})
    hits = json.loads(tool_text(found))["hits"]
    assert any("outside_marker_ep05" in hit["snippet"] for hit in hits)


@pytest.mark.anyio
async def test_search_without_a_key_keeps_the_keyword_hits(capsys, sample_repo, fake_openrouter, monkeypatch):
    index_json(capsys, sample_repo)
    monkeypatch.delenv(embed.KEY)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("search", {"question": "invoice total"})
    parsed = json.loads(tool_text(result))
    assert result.is_error is False
    assert lens(parsed, "keyword")["status"] == "answered"
    assert lens(parsed, "vector")["status"] == "skipped" and "OPENROUTER_API_KEY" in lens(parsed, "vector")["reason"]


@pytest.mark.anyio
async def test_search_is_an_error_when_no_lens_answered(capsys, sample_repo, fake_openrouter, monkeypatch):
    index_json(capsys, sample_repo)
    monkeypatch.delenv(embed.KEY)
    monkeypatch.setattr(search, "keyword_query", lambda question: ('"unterminated', []))
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("search", {"question": "invoice"})
    assert result.is_error is True
    parsed = json.loads(tool_text(result))
    assert lens(parsed, "keyword")["status"] == "failed" and lens(parsed, "keyword")["reason"]
    assert lens(parsed, "vector")["status"] == "skipped" and lens(parsed, "vector")["reason"]
    assert parsed["message"] == "no lens answered" and parsed["next"] == server.NEXT_NO_LENS


@pytest.mark.anyio
async def test_the_index_tool_builds_the_first_index_and_reports_the_cost(capsys, sample_repo, fake_openrouter):
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    assert result.is_error is False
    report = tool_payload(result)
    assert report["files"]["new"] >= 1 and report["chunks_embedded"] >= 1
    assert report["tokens"] == report["chunks_embedded"] * 10
    assert report["cost_usd"] == pytest.approx(report["chunks_embedded"] * 1e-6)
    assert report["cost"] == f"${report['cost_usd']:.6f}"
    assert report["stopped_early"] is None
    assert "OPENROUTER_API_KEY=" not in tool_text(result)
    assert FAKE_SECRET not in tool_text(result)
    assert status_json(capsys, sample_repo)["state"] == "ready"


KEY_SENTINEL = "sk-or-v1-sentinel-0000-not-a-real-key"


@pytest.mark.anyio
async def test_no_tool_result_or_progress_line_holds_the_key(sample_repo, fake_openrouter, monkeypatch):
    monkeypatch.setenv(embed.KEY, KEY_SENTINEL)
    # OpenRouter's error text echoes the key, so the failing call proves the client removes it.
    fake_openrouter.every = failing(lambda: http_error(401, f"no user for key {KEY_SENTINEL}"))
    seen = []

    async def collect(progress, total, message):
        seen.append(message)

    async with Client(build_server(str(sample_repo))) as client:
        failed = await client.call_tool("index", {}, progress_callback=collect)
        fake_openrouter.every = None
        results = [failed]
        results.append(await client.call_tool("index", {}, progress_callback=collect))
        results.append(await client.call_tool("status", {}))
        results.append(await client.call_tool("search", {"question": "invoice total"}))
        results.append(await client.call_tool("exact", {"text": "def"}))
    assert failed.is_error is True and "HTTP 401" in tool_payload(failed)["message"]
    assert results[1].is_error is False and seen
    for result in results:
        assert KEY_SENTINEL not in tool_text(result)
        assert KEY_SENTINEL not in json.dumps(result.structured_content)
    assert all(KEY_SENTINEL not in line for line in seen)


@pytest.mark.anyio
async def test_the_index_tool_names_a_rebuild_when_the_key_is_missing(capsys, sample_repo, fake_openrouter, monkeypatch):
    index_json(capsys, sample_repo)
    plant_model(sample_repo)
    monkeypatch.delenv("OPENROUTER_API_KEY")
    fake_openrouter.requests.clear()
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    assert result.is_error is True
    payload = tool_payload(result)
    assert "conv-map index --rebuild" in payload["message"]
    assert payload["next"] == server.NEXT_REBUILD
    assert "OPENROUTER_API_KEY" not in tool_text(result)
    assert fake_openrouter.requests == []


@pytest.mark.anyio
@pytest.mark.parametrize(
    "error",
    [PermissionError("read-only file system"), sqlite3.OperationalError("disk I/O error")],
)
async def test_a_setup_error_keeps_its_message(sample_repo, monkeypatch, error):
    def fail(_repo):
        raise error

    monkeypatch.setattr(index, "status", fail)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("status", {})
    assert result.is_error is True
    assert tool_message(result, "status") == str(error)


@pytest.mark.anyio
async def test_the_index_tool_refuses_a_first_build_with_no_key(sample_repo):
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    assert result.is_error is True
    payload = tool_payload(result)
    assert payload["message"] == embed.NO_KEY and payload["next"] == server.NEXT_KEY
    assert "report" not in payload
    assert not (sample_repo / ".conv-map").exists()


@pytest.mark.anyio
async def test_the_index_tool_without_a_key_names_the_variable(capsys, sample_repo, fake_openrouter, monkeypatch):
    index_json(capsys, sample_repo)
    monkeypatch.delenv(embed.KEY)
    before = digest(sample_repo / ".conv-map/index.sqlite")
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    assert result.is_error is True and tool_message(result, "index") == embed.NO_KEY
    assert digest(sample_repo / ".conv-map/index.sqlite") == before


@pytest.mark.anyio
async def test_an_index_that_stops_early_says_how_far_it_got_and_that_it_resumes(
    capsys, tmp_path, fake_openrouter, monkeypatch
):
    repo = two_file_repo(tmp_path)
    index_json(capsys, repo)
    for name in ("lib/a.rb", "lib/b.rb"):
        path = repo / name
        path.write_text(path.read_text().replace("end", "end # edited"))
    twin = tmp_path / "twin"
    shutil.copytree(repo, twin)
    monkeypatch.setattr(embed, "BATCH", 1)
    fake_openrouter.requests.clear()
    fake_openrouter.on[1] = lambda reply: reply
    fake_openrouter.every = failing(lambda: http_error(503, "No instances available"))
    async with Client(build_server(str(repo))) as client:
        result = await client.call_tool("index", {})
    fake_openrouter.requests.clear()
    message = command_message(capsys, "index", "--repo", str(twin), code=1)
    assert result.is_error is True
    # Each run names its own log, under its own repo and start time, so compare the rest word for word.
    tool, tool_log = tool_message(result, "index").split("; the log of this run is at ")
    message, command_log = message.split("; the log of this run is at ")
    assert tool == message
    assert Path(tool_log) == store.latest_log(walk.repo_root(str(repo)))  # this run's log, not the earlier one
    assert Path(command_log) == store.latest_log(walk.repo_root(str(twin)))
    assert "stopped after 1 of 2 changed files" in message and "again to resume" in message
    stopped = tool_payload(result)
    assert stopped["report"]["tokens"] == 10 and stopped["report"]["cost"] == "$0.000001"
    assert stopped["next"] == server.NEXT_RESUME
    fake_openrouter.every = None  # a refresh that stopped is not a first build: the tool finishes it
    async with Client(build_server(str(repo))) as client:
        result = await client.call_tool("index", {})
    assert result.is_error is False
    assert status_json(capsys, repo)["state"] == "ready"


@pytest.mark.anyio
async def test_a_second_index_call_is_busy_while_the_first_request_is_held(capsys, tmp_path, fake_openrouter):
    repo = two_file_repo(tmp_path / "held")
    index_json(capsys, repo)
    path = repo / "lib/a.rb"
    path.write_text(path.read_text().replace("1", "3"))
    release = threading.Event()
    fake_openrouter.hold = release
    fake_openrouter.held.clear()
    built = build_server(str(repo))
    with anyio.fail_after(30):
        async with Client(built) as client:
            found = {}

            async def run_index():
                found["index"] = await client.call_tool("index", {})

            async with anyio.create_task_group() as tg:
                tg.start_soon(run_index)
                try:
                    assert await anyio.to_thread.run_sync(fake_openrouter.held.wait, 20)
                    while_busy = await client.call_tool("status", {})
                    second = await client.call_tool("index", {})
                finally:
                    release.set()
            after = await client.call_tool("status", {})
    assert json.loads(tool_text(while_busy))["state"] == "indexing"
    assert second.is_error is True and tool_message(second, "index") == store.BUSY
    assert found["index"].is_error is False
    assert json.loads(tool_text(after))["state"] == "ready"


@pytest.mark.anyio
async def test_search_before_any_index_matches_the_command(capsys, sample_repo):
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("search", {"question": "invoice"})
    assert result.is_error is True
    assert tool_message(result, "search") == command_message(capsys, "search", "invoice", "--repo", str(sample_repo))


@pytest.mark.anyio
@pytest.mark.parametrize("limit", [0, 51])
async def test_a_limit_outside_the_range_matches_the_command(capsys, sample_repo, fake_openrouter, limit):
    index_json(capsys, sample_repo)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("search", {"question": "invoice", "limit": limit})
    assert result.is_error is True
    assert tool_message(result, "search") == command_message(
        capsys, "search", "invoice", "--repo", str(sample_repo), "--limit", str(limit)
    )


@pytest.mark.anyio
async def test_search_against_another_model_names_the_rebuild(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    plant_model(sample_repo)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("search", {"question": "invoice"})
    assert result.is_error is True
    message = tool_message(result, "search")
    assert "conv-map index --rebuild" in message
    assert message == command_message(capsys, "search", "invoice", "--repo", str(sample_repo))
    assert tool_payload(result)["next"] == server.NEXT_REBUILD_THEN_SEARCH


def plant_model(repo):
    with db(repo) as conn:
        conn.execute("UPDATE meta SET value = 'openai/text-embedding-3-small' WHERE key = 'model'")


@pytest.mark.anyio
async def test_a_first_build_that_stopped_resumes_through_the_index_tool(capsys, sample_repo, fake_openrouter):
    stop_the_first_build(capsys, sample_repo, fake_openrouter)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    assert result.is_error is False
    report = tool_payload(result)
    assert report["tokens"] == report["chunks_embedded"] * 10
    assert report["cost"] == f"${report['cost_usd']:.6f}"
    assert status_json(capsys, sample_repo)["state"] == "ready"


def stop_the_first_build(capsys, repo, fake_openrouter):
    """A first `conv-map index` that stops at its first request: the index exists, and no run finished."""
    fake_openrouter.every = failing(lambda: http_error(503, "No instances available"))
    assert run_cli(capsys, "index", "--repo", str(repo))[0] == 1
    fake_openrouter.every = None
    fake_openrouter.requests.clear()
    report = status_json(capsys, repo)
    assert (report["state"], report["last_indexed_at"]) == ("incomplete", None)


@pytest.mark.anyio
async def test_the_index_tool_refuses_a_second_rebuild_of_a_stopped_first_build(capsys, tmp_path, fake_openrouter, monkeypatch):
    repo = stop_with_paid_chunks(capsys, tmp_path, fake_openrouter, monkeypatch)
    async with Client(build_server(str(repo))) as client:
        result = await client.call_tool("index", {"rebuild": True, "confirm": server.CONFIRM})
    assert result.is_error is True
    payload = tool_payload(result)
    assert payload["message"] == index.PAID_INCOMPLETE
    assert payload["next"] == server.NEXT_RESUME_NOT_REBUILD
    assert fake_openrouter.requests == []


@pytest.mark.anyio
async def test_the_index_tool_rebuilds_a_stopped_first_build_that_paid_for_nothing(capsys, sample_repo, fake_openrouter):
    # The same rule as the index code: with no chunk stored, a rebuild deletes nothing paid for.
    stop_the_first_build(capsys, sample_repo, fake_openrouter)
    with db(sample_repo) as conn:
        assert store.chunk_count(conn) == 0
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {"rebuild": True, "confirm": server.CONFIRM})
    assert result.is_error is False, tool_payload(result)
    assert status_json(capsys, sample_repo)["state"] == "ready"


@pytest.mark.anyio
async def test_a_rejected_key_during_index_does_not_say_only_to_resume(sample_repo, fake_openrouter):
    fake_openrouter.every = failing(lambda: http_error(401, "User not found"))
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    payload = tool_payload(result)
    assert result.is_error is True
    assert "HTTP 401" in payload["message"]
    assert payload["next"] == server.NEXT_KEY


@pytest.mark.anyio
async def test_an_account_with_no_credits_is_not_told_to_resume(sample_repo, fake_openrouter):
    fake_openrouter.every = failing(lambda: http_error(402, "Insufficient credits"))
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    payload = tool_payload(result)
    assert result.is_error is True
    assert payload["next"] == server.NEXT_CREDITS


@pytest.mark.anyio
async def test_search_while_a_first_build_runs_says_to_search_again(sample_repo, monkeypatch):
    monkeypatch.delenv(embed.KEY, raising=False)
    store.ensure_folder(sample_repo)
    with store.run_lock(sample_repo):
        async with Client(build_server(str(sample_repo))) as client:
            result = await client.call_tool("search", {"question": "invoice"})
    assert result.is_error is True
    assert tool_message(result, "search") == index.INDEXING
    assert tool_payload(result)["next"] == server.NEXT_SEARCH_LATER


@pytest.mark.anyio
async def test_a_stale_status_cannot_rebuild_over_paid_chunks(capsys, sample_repo, fake_openrouter, monkeypatch):
    index_json(capsys, sample_repo)
    with db(sample_repo) as conn:
        conn.execute("DELETE FROM meta WHERE key = 'last_indexed_at'")
    missing = {
        "state": "missing",
        "reason": index.MISSING,
        "last_indexed_at": None,
    }
    monkeypatch.setattr(index, "status", lambda _repo: missing)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {"rebuild": True, "confirm": server.CONFIRM})
    assert tool_payload(result)["next"] == server.NEXT_RESUME_NOT_REBUILD
    with db(sample_repo) as conn:
        assert store.get_meta(conn, "model") == embed.MODEL
        assert store.chunk_count(conn) > 0


@pytest.mark.anyio
async def test_the_index_tool_says_wait_while_a_first_build_runs(sample_repo, fake_openrouter, monkeypatch):
    monkeypatch.delenv(embed.KEY)  # the wait comes before the key check
    store.ensure_folder(sample_repo)
    with store.run_lock(sample_repo):  # a first build in a terminal holds the lock
        async with Client(build_server(str(sample_repo))) as client:
            result = await client.call_tool("index", {})
    assert result.is_error is True
    assert tool_message(result, "index") == index.INDEXING
    assert fake_openrouter.requests == []


@pytest.mark.anyio
async def test_the_index_tool_resumes_when_status_was_read_before_the_stop(capsys, sample_repo, fake_openrouter, monkeypatch):
    # Status said ready, then a stopped first build took its place. The run resumes that build.
    stop_the_first_build(capsys, sample_repo, fake_openrouter)
    real_status = index.status
    ready = real_status(str(sample_repo)) | {"state": "ready", "last_indexed_at": "2026-10-16T00:00:00+00:00"}
    monkeypatch.setattr(index, "status", lambda _repo: ready)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    monkeypatch.setattr(index, "status", real_status)
    assert result.is_error is False
    assert tool_payload(result)["chunks_embedded"] >= 1
    assert fake_openrouter.requests
    assert real_status(str(sample_repo))["state"] == "ready"


@pytest.mark.anyio
@pytest.mark.parametrize("change", ["source", "source unreadable", "parser", "parser removed"])
async def test_a_server_asks_for_a_restart_after_the_code_changes_on_disk(
    capsys, sample_repo, fake_openrouter, monkeypatch, tmp_path, change
):
    index_json(capsys, sample_repo)
    fake_openrouter.requests.clear()
    source = tmp_path / "installed"
    source.mkdir()
    (source / "chunk.py").write_text("RULES = 1\n")
    (source / "walk.py").write_text("DENY = ()\n")
    monkeypatch.setattr(server, "_SOURCE", source)
    async with Client(build_server(str(sample_repo))) as client:
        assert client.instructions == (
            f"conv-map for the git repo at {sample_repo}. "
            "Pass repo on index, search, exact, or status to use a different git repo on this machine."
        )
        (source / ".#walk.py").symlink_to(source / "gone")  # an editor's lock file is not code
        assert (await client.call_tool("status", {})).is_error is False
        if change == "source":  # an upgrade replaced the code this server loaded
            (source / "walk.py").write_text("DENY = ('secrets.yml',)\n")
        elif change == "source unreadable":  # halfway through an upgrade; chmod would not stop root
            read = Path.read_bytes

            def unreadable(path):
                if path == source / "walk.py":
                    raise PermissionError(13, "Permission denied")
                return read(path)

            monkeypatch.setattr(Path, "read_bytes", unreadable)
        elif change == "parser":
            monkeypatch.setattr(chunk, "installed_parser", lambda: "tree-sitter 9.9.9, tree-sitter-ruby 9.9.9")
        else:  # halfway through an upgrade
            def gone():
                raise PackageNotFoundError("tree-sitter")

            monkeypatch.setattr(chunk, "installed_parser", gone)
        for name, arguments in (("status", {}), ("search", {"question": "invoice"}), ("index", {}), ("exact", {"text": "x"})):
            result = await client.call_tool(name, arguments)
            assert result.is_error is True
            assert tool_message(result, name) == server.RESTART
            assert tool_payload(result)["next"] == server.NEXT_RESTART
    assert fake_openrouter.requests == []


@pytest.mark.anyio
async def test_a_tracked_index_asks_for_git_rm_before_a_rebuild(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    git(sample_repo, "add", "-f", ".conv-map/index.sqlite")
    fake_openrouter.requests.clear()
    async with Client(build_server(str(sample_repo))) as client:
        refused = await client.call_tool("index", {})
        confirmed = await client.call_tool("index", {"rebuild": True, "confirm": server.CONFIRM})
    assert tool_payload(refused)["next"] == server.NEXT_UNTRACK
    assert "git rm" in tool_message(confirmed, "index")
    assert tool_payload(confirmed)["next"] == server.NEXT_UNTRACK
    assert fake_openrouter.requests == []


@pytest.mark.anyio
async def test_a_call_can_name_another_repo(sample_repo, tmp_path, fake_openrouter):
    other = two_file_repo(tmp_path)
    async with Client(build_server(str(sample_repo))) as client:
        other_status = await client.call_tool("status", {"repo": str(other)})
        built = await client.call_tool("index", {"repo": str(other)})
        found = await client.call_tool("search", {"question": "alpha", "repo": str(other)})
        home = await client.call_tool("status", {})
    root = str(walk.repo_root(other))
    assert tool_payload(other_status)["repo"] == root and tool_payload(other_status)["state"] == "missing"
    assert tool_payload(built)["repo"] == root and tool_payload(built)["files"]["new"] >= 1
    assert any(hit["path"] == "lib/a.rb" for hit in tool_payload(found)["hits"])
    assert tool_payload(home)["repo"] == str(walk.repo_root(sample_repo))
    assert not (sample_repo / ".conv-map").exists()


@pytest.mark.anyio
async def test_a_server_with_no_repo_indexes_the_folder_a_call_names(tmp_path, fake_openrouter):
    other = two_file_repo(tmp_path)
    problem = server.outside("not a git repository: /tmp/none")
    async with Client(build_server(None, problem)) as client:
        missing = await client.call_tool("status", {})
        blank = await client.call_tool("status", {"repo": "  "})
        built = await client.call_tool("index", {"repo": str(other)})
    assert tool_message(missing, "status") == problem and tool_payload(missing)["next"] == server.NEXT_PASS_REPO
    assert tool_message(blank, "status") == problem
    assert tool_payload(built)["files"]["new"] >= 1 and tool_payload(built)["cost"].startswith("$")


@pytest.mark.anyio
async def test_a_blank_repo_uses_the_server_repo(sample_repo):
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("status", {"repo": "  "})
    assert result.is_error is False
    assert tool_payload(result)["repo"] == str(walk.repo_root(sample_repo))


@pytest.mark.anyio
async def test_a_repo_path_keeps_its_spaces(tmp_path, sample_repo):
    spaced = tmp_path / " spaced repo "
    shutil.copytree(sample_repo, spaced)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("status", {"repo": str(spaced)})
    assert result.is_error is False
    assert tool_payload(result)["repo"] == str(walk.repo_root(spaced))


@pytest.mark.anyio
async def test_a_repo_argument_that_is_not_a_git_repo_names_the_folder(tmp_path, sample_repo):
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("status", {"repo": str(tmp_path)})
    assert result.is_error is True
    assert f"not a git repository: {os.path.realpath(tmp_path)}" in tool_message(result, "status")
    assert tool_payload(result)["next"] == server.NEXT_PASS_REPO


@pytest.mark.anyio
async def test_a_call_refuses_the_home_folder(sample_repo, monkeypatch):
    monkeypatch.setenv("HOME", str(sample_repo))
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {"repo": str(sample_repo)})
    assert result.is_error is True
    assert "home folder" in tool_message(result, "index")
    assert tool_payload(result)["next"] == server.NEXT_PASS_REPO
    assert not (sample_repo / ".conv-map").exists()


@pytest.mark.anyio
async def test_a_call_refuses_a_repo_that_holds_the_home_folder(sample_repo, monkeypatch):
    home = sample_repo / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {"repo": str(sample_repo)})
    assert result.is_error is True
    assert "holds your home folder" in tool_message(result, "index")
    assert tool_payload(result)["next"] == server.NEXT_PASS_REPO
    assert not (sample_repo / ".conv-map").exists()


@pytest.mark.anyio
async def test_rebuild_runs_only_when_confirm_is_the_word(capsys, sample_repo, fake_openrouter):
    index_json(capsys, sample_repo)
    plant_model(sample_repo)
    fake_openrouter.requests.clear()
    async with Client(build_server(str(sample_repo))) as client:
        wrong = await client.call_tool("index", {"rebuild": True, "confirm": "yes"})
        assert tool_payload(wrong)["next"] == server.NEXT_CONFIRM
        with db(sample_repo) as conn:
            assert store.get_meta(conn, "model") == "openai/text-embedding-3-small"
        assert fake_openrouter.requests == []
        rebuilt = await client.call_tool("index", {"rebuild": True, "confirm": server.CONFIRM})
    assert rebuilt.is_error is False
    report = tool_payload(rebuilt)
    assert isinstance(report["tokens"], int) and report["tokens"] > 0
    assert report["cost"] == f"${report['cost_usd']:.6f}"
    ready = status_json(capsys, sample_repo)
    assert ready["state"] == "ready" and ready["model"] == embed.MODEL


@pytest.mark.anyio
async def test_the_index_tool_says_unknown_when_usage_is_missing(sample_repo, fake_openrouter):
    fake_openrouter.every = lambda reply: {key: value for key, value in reply.items() if key != "usage"}
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    report = tool_payload(result)
    assert report["tokens"] == "unknown" and report["cost_usd"] == "unknown" and report["cost"] == "unknown"


@pytest.mark.anyio
async def test_index_sends_increasing_progress_when_the_client_asks(capsys, tmp_path, fake_openrouter, monkeypatch):
    repo = two_file_repo(tmp_path)
    index_json(capsys, repo)
    for name in ("lib/a.rb", "lib/b.rb"):
        path = repo / name
        path.write_text(path.read_text().replace("end", "end # edited"))
    monkeypatch.setattr(embed, "BATCH", 1)
    seen = []

    async def collect(progress, total, message):
        seen.append((progress, total, message))

    async with Client(build_server(str(repo))) as client:
        result = await client.call_tool("index", {}, progress_callback=collect)
    assert result.is_error is False and seen
    assert [item[0] for item in seen] == [float(n) for n in range(1, len(seen) + 1)]
    assert all(total is None for _, total, _ in seen)
    assert seen[0][2].startswith("embedding ")
    assert any(message.startswith("embedded ") for _, _, message in seen)


@pytest.mark.anyio
async def test_a_first_build_reports_its_size_before_it_embeds(sample_repo, fake_openrouter):
    seen = []

    async def collect(progress, total, message):
        seen.append((progress, message))

    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {}, progress_callback=collect)
    assert result.is_error is False
    assert seen[0][0] == 1.0 and seen[0][1].startswith("first build: ")
    assert "bytes" in seen[0][1]
    assert [progress for progress, _ in seen] == [float(n) for n in range(1, len(seen) + 1)]
    assert any(message.startswith("embedding ") for _, message in seen)


def _http(fake, status, said):
    """The core's own message for an OpenRouter answer, made by the real client against the fake."""
    fake.every = failing(lambda: http_error(status, said))
    try:
        embed.Client(attempts=1).query("x")
    except MapError as error:
        return error
    raise AssertionError("the fake did not fail")


def _raised(call):
    try:
        call()
    except MapError as error:
        return error
    raise AssertionError("the core did not fail")


RESUME_ERROR = MapError(
    "stopped after 1 of 2 changed files: HTTP 503 from OpenRouter after 5 attempts; run `conv-map index` again to resume",
    exit_code=1,
)


@pytest.mark.parametrize(
    ("make", "tool", "expected"),
    [
        (lambda repo, fake: MapError(embed.NO_KEY), "index", "NEXT_KEY"),
        (lambda repo, fake: embed.KeyRejected(embed.BAD_KEY), "index", "NEXT_BAD_KEY"),
        (lambda repo, fake: _http(fake, 402, "Insufficient credits"), "index", "NEXT_CREDITS"),
        # A 403 is a KeyRejected too. Checked after the 401 rule, it would say to set the key again.
        (lambda repo, fake: _http(fake, 403, "Blocked by guardrail"), "index", "NEXT_FORBIDDEN"),
        (lambda repo, fake: _http(fake, 401, "User not found"), "index", "NEXT_KEY"),
        (lambda repo, fake: MapError(index.INDEXING), "index", "NEXT_WAIT"),
        (lambda repo, fake: MapError(index.INDEXING), "search", "NEXT_SEARCH_LATER"),
        (lambda repo, fake: MapError(store.BUSY), "index", "NEXT_WAIT"),
        (lambda repo, fake: _raised(lambda: search.search(str(repo), "invoice")), "search", "NEXT_SEARCH_INDEX"),
        (lambda repo, fake: MapError(index.MISSING), "index", "NEXT_FIRST_BUILD"),
        (lambda repo, fake: _raised(lambda: search.search(str(repo), "invoice", 0)), "search", "NEXT_LIMIT"),
        (lambda repo, fake: _raised(lambda: exact.search(str(repo), "def", 0)), "exact", "NEXT_EXACT_LIMIT"),
        (lambda repo, fake: _raised(lambda: search.search(str(repo), "  ")), "search", "NEXT_QUESTION"),
        (lambda repo, fake: _raised(lambda: exact.search(str(repo), "a\nb")), "exact", "NEXT_TEXT"),
        (lambda repo, fake: _raised(lambda: walk.repo_root(repo.parent)), "status", "NEXT_PASS_REPO"),
        (lambda repo, fake: MapError(HOME_FOLDER), "index", "NEXT_PASS_REPO"),
        (lambda repo, fake: MapError(index.PAID_INCOMPLETE), "index", "NEXT_RESUME_NOT_REBUILD"),
        (lambda repo, fake: MapError(index.committed(store.FOLDER)), "index", "NEXT_UNTRACK"),
        (lambda repo, fake: store.NeedsRebuild(f"another model; {store.REBUILD}"), "search", "NEXT_REBUILD_THEN_SEARCH"),
        (lambda repo, fake: store.NeedsRebuild(f"another length; {store.REBUILD}", report={}), "index", "NEXT_REBUILD_AFTER"),
        (lambda repo, fake: store.NeedsRebuild(f"another model; {store.REBUILD}"), "index", "NEXT_REBUILD"),
        (lambda repo, fake: RESUME_ERROR, "index", "NEXT_RESUME"),
    ],
)
def test_classify_names_the_next_step_for_each_core_error(sample_repo, fake_openrouter, make, tool, expected):
    error = make(sample_repo, fake_openrouter)
    assert server._classify(error, tool) == getattr(server, expected), error.message
