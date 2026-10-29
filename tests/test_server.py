"""The stdio MCP server (F-11): the tools match the commands."""

import contextlib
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

from codegrasp import CodegraspError, chunk, cli, embed, index, search, server, store, walk
from codegrasp.server import build_server
from conftest import failing, http_error
from test_index import db, index_json, run_cli, status_json
from test_index_embed import run_log
from test_search import lens, small_repo

HERE = Path(__file__).parent


@pytest.fixture
def anyio_backend():
    return "asyncio"


def tool_text(result) -> str:
    assert result.structured_content is None
    assert len(result.content) == 1
    return result.content[0].text


def tool_message(result, name: str) -> str:
    text = tool_text(result)
    prefix = f"Error executing tool {name}: "
    assert text.startswith(prefix), text
    return text.removeprefix(prefix)


def command_message(capsys, *args, code=2) -> str:
    status, out, err = run_cli(capsys, *args)
    assert status == code, err
    if code == 2:
        assert out == ""
    last = err.splitlines()[-1]
    assert last.startswith("codegrasp: ")
    return last.removeprefix("codegrasp: ")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def two_file_repo(tmp_path):
    return small_repo(tmp_path, {
        "lib/a.rb": "def alpha\n  1\nend\n",
        "lib/b.rb": "def beta\n  2\nend\n",
    })


def child_server(*args, cwd):
    # The SDK starts children with a small environment. Bind the tested checkout,
    # even when its interpreter comes from another checkout's virtual environment.
    return StdioServerParameters(command=sys.executable, args=["-m", "codegrasp", "serve", *args], cwd=cwd,
                                 env={"PYTHONPATH": str(HERE.parent / "src")})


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
    assert parsed["state"] == "missing" and "codegrasp index" in parsed["reason"]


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
        [sys.executable, "-m", "codegrasp", "serve", "--repo", root],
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
    assert result.is_error is True
    assert tool_message(result, "status") == server.outside(f"not a git repository: {folder}")
    assert instructions == server.outside(f"not a git repository: {folder}")


def test_a_server_started_outside_a_repo_prints_the_startup_line(tmp_path):
    folder = os.path.realpath(tmp_path)
    proc = subprocess.run(
        [sys.executable, "-m", "codegrasp", "serve"],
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
    "/Users/example is your home folder, and CodeGrasp does not index it, because it holds private "
    "files that no deny list can name; use --repo with a folder that is its own git repo"
)


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("error", "message"),
    [
        (CodegraspError(HOME_FOLDER), HOME_FOLDER),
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
    assert set(tools) == {"status", "search", "index", "map", "read"}
    assert all(tool.output_schema is None for tool in tools.values())
    status, search_tool, index_tool = tools["status"], tools["search"], tools["index"]
    assert status.input_schema["properties"] == {}
    assert "repo field" in status.description and "A person runs a first build or a rebuild" in status.description
    assert status.annotations.read_only_hint is True
    assert status.annotations.idempotent_hint is True
    assert status.annotations.open_world_hint is False
    assert search_tool.annotations.read_only_hint is True
    assert search_tool.annotations.idempotent_hint is True
    assert search_tool.annotations.open_world_hint is True
    assert "repo" not in search_tool.input_schema["properties"]
    assert "defaults to 8" in search_tool.description and "1 to 50" in search_tool.description
    assert "OpenRouter" in search_tool.description and "keyword hits still come back" in search_tool.description
    assert (
        "Prefer one focused question that names the behavior you need. "
        "If the first hits miss, ask at most one tighter follow-up, then fall back to grep or reading files. "
        "Do not skip `search` for a blind multi-grep thrash on “where is this handled” questions."
    ) in search_tool.description
    assert "needs a rebuild" in index_tool.description and "indexing" in index_tool.description
    assert "stopped early" in index_tool.description
    assert index_tool.annotations.read_only_hint is False
    assert index_tool.annotations.destructive_hint is False
    assert index_tool.annotations.idempotent_hint is True
    assert index_tool.annotations.open_world_hint is True
    assert index_tool.input_schema["properties"]["keyword_only"]["default"] is False
    for name in ("map", "read"):
        assert tools[name].annotations.read_only_hint is True
        assert tools[name].annotations.open_world_hint is False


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
    assert "\n" not in text and result.structured_content is None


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


@pytest.mark.anyio
async def test_the_index_tool_refuses_a_first_build(sample_repo, fake_openrouter):
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    assert result.is_error is True
    assert tool_message(result, "index") == index.MISSING
    assert not (sample_repo / ".codegrasp").exists()


@pytest.mark.anyio
async def test_the_index_tool_names_a_rebuild_when_the_key_is_missing(capsys, sample_repo, fake_openrouter, monkeypatch):
    index_json(capsys, sample_repo)
    plant_model(sample_repo)
    monkeypatch.delenv("OPENROUTER_API_KEY")
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    assert result.is_error is True
    message = tool_message(result, "index")
    assert "codegrasp index --rebuild" in message
    assert "OPENROUTER_API_KEY" not in message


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
    assert tool_message(result, "index") == index.MISSING
    assert not (sample_repo / ".codegrasp").exists()


@pytest.mark.anyio
async def test_the_index_tool_without_a_key_names_the_variable(capsys, sample_repo, fake_openrouter, monkeypatch):
    index_json(capsys, sample_repo)
    monkeypatch.delenv(embed.KEY)
    before = digest(sample_repo / ".codegrasp/index.sqlite")
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    assert result.is_error is True and tool_message(result, "index") == embed.NO_KEY
    assert digest(sample_repo / ".codegrasp/index.sqlite") == before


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
    assert "codegrasp index --rebuild" in message
    assert message == command_message(capsys, "search", "invoice", "--repo", str(sample_repo))


def plant_model(repo):
    with db(repo) as conn:
        conn.execute("UPDATE meta SET value = 'openai/text-embedding-3-small' WHERE key = 'model'")


def test_a_refresh_only_run_refuses_an_index_deleted_before_it_took_the_lock(capsys, sample_repo, fake_openrouter, monkeypatch):
    # The index tool checks status first. This check, under the lock, covers an index deleted after that.
    index_json(capsys, sample_repo)
    fake_openrouter.requests.clear()
    real_lock = store.run_lock

    @contextlib.contextmanager
    def lock_then_delete(root):
        with real_lock(root):
            store.delete_index(root)
            yield

    monkeypatch.setattr(store, "run_lock", lock_then_delete)
    with pytest.raises(CodegraspError) as raised:
        index.run(str(sample_repo), refresh_only=True)
    assert raised.value.message == index.MISSING
    assert not (sample_repo / ".codegrasp/index.sqlite").exists()
    assert fake_openrouter.requests == []
    log = run_log(sample_repo)
    assert f"stopped with exit 2: {index.MISSING}" in log  # a refusal under the lock logs (issue #22)


def stop_the_first_build(capsys, repo, fake_openrouter):
    """A first `codegrasp index` that stops at its first request: the index exists, and no run finished."""
    fake_openrouter.every = failing(lambda: http_error(503, "No instances available"))
    assert run_cli(capsys, "index", "--repo", str(repo))[0] == 1
    fake_openrouter.every = None
    fake_openrouter.requests.clear()
    report = status_json(capsys, repo)
    assert (report["state"], report["last_indexed_at"]) == ("incomplete", None)


@pytest.mark.anyio
async def test_the_index_tool_refuses_a_first_build_that_stopped_early(capsys, sample_repo, fake_openrouter, monkeypatch):
    stop_the_first_build(capsys, sample_repo, fake_openrouter)
    monkeypatch.delenv(embed.KEY)  # the refusal comes before the key check, as for a missing index
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    assert result.is_error is True
    assert tool_message(result, "index") == index.UNFINISHED
    assert fake_openrouter.requests == []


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
async def test_the_index_tool_refuses_under_the_lock_when_no_run_finished(capsys, sample_repo, fake_openrouter, monkeypatch):
    # Status said ready, then a stopped first build took its place: the run itself still refuses.
    stop_the_first_build(capsys, sample_repo, fake_openrouter)
    ready = index.status(str(sample_repo)) | {"state": "ready", "last_indexed_at": "2026-10-16T00:00:00+00:00",
                                             "last_embedded_at": "2026-10-16T00:00:00+00:00"}
    monkeypatch.setattr(index, "status", lambda _repo: ready)
    async with Client(build_server(str(sample_repo))) as client:
        result = await client.call_tool("index", {})
    assert tool_message(result, "index") == index.UNFINISHED
    assert fake_openrouter.requests == []
    log = run_log(sample_repo)
    assert f"stopped with exit 2: {index.UNFINISHED}" in log  # a refusal under the lock logs (issue #22)


@pytest.mark.anyio
@pytest.mark.parametrize("change", ["source", "source unreadable", "parser", "parser removed"])
async def test_a_server_asks_for_a_restart_after_codegrasp_changes_on_disk(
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
        assert client.instructions == f"CodeGrasp for the git repo at {sample_repo}."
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
        for name, arguments in (("status", {}), ("search", {"question": "invoice"}), ("index", {})):
            result = await client.call_tool(name, arguments)
            assert result.is_error is True
            assert tool_message(result, name) == server.RESTART
    assert fake_openrouter.requests == []
