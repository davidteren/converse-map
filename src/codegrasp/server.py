"""The local stdio MCP server (F-11).

Each tool calls the same core as its command and returns that JSON as one text block.
"""

import hashlib
import json
import sqlite3
import sys
from importlib.metadata import PackageNotFoundError
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import CallToolResult, TextContent, ToolAnnotations

from codegrasp import CodegraspError, chunk
from codegrasp import exact as exact_core
from codegrasp import index as index_core
from codegrasp import search as search_core

_READ_ONLY = ToolAnnotations(
    read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)
_SEARCH = ToolAnnotations(
    read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True
)
_INDEX = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=True
)


RESTART = "CodeGrasp changed on disk after this server started; restart the client to load the new version"

_SOURCE = Path(__file__).parent


def _code() -> str:
    """A digest of what a new server would load: the CodeGrasp source and the installed parser.

    A file or a package that an upgrade has not put back yet changes the digest too.
    """
    try:
        parser = chunk.installed_parser()
    except PackageNotFoundError:
        parser = "no parser installed"
    digest = hashlib.sha256(parser.encode())
    for path in sorted(_SOURCE.glob("*.py")):
        if path.name.startswith("."):  # an editor's lock file, such as `.#server.py`
            continue
        try:
            text = path.read_bytes()
        except OSError:
            text = b"unreadable"
        digest.update(path.name.encode() + b"\0" + text)
    return digest.hexdigest()


def outside(message: str) -> str:
    """The tool error for a server started outside a git repo."""
    return f"{message}; start the client inside a repo, or register the server with --repo"


def _result(payload: dict, *, is_error: bool = False) -> CallToolResult:
    """One compact JSON text block and no structured content, so the model reads one copy."""
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(payload, separators=(",", ":")))],
        is_error=is_error,
    )


def _lens_result(result: dict) -> CallToolResult:
    """A lens result. It is an error when no lens answered, and it still holds each lens reason."""
    return _result(result, is_error=not any(lens["status"] == "answered" for lens in result["lenses"]))


def _from_core(fn):
    """Run a core call. A core error (exit 1 or 2) becomes a tool error that keeps the core message.

    OSError and sqlite3.Error are bad setup, the same as the command. The tool keeps that text.
    """
    try:
        return fn()
    except CodegraspError as error:
        raise ToolError(error.message) from None
    except (OSError, sqlite3.Error) as error:
        raise ToolError(str(error)) from None


def build_server(repo: str | None, problem: str | None = None) -> MCPServer:
    """A server whose tools are bound to one repo. With no repo, every tool returns `problem`."""
    loaded = _code()

    def bound() -> str:
        # A newer CodeGrasp may chunk, deny, or embed in another way, and the index it built
        # would look like one that needs a rebuild. Only a restart loads the new code (issue #13).
        if _code() != loaded:
            raise ToolError(RESTART)
        if repo is None:
            raise ToolError(problem)
        return repo

    server = MCPServer("codegrasp", instructions=f"CodeGrasp for the git repo at {repo}." if repo else problem)

    @server.tool(
        description="Report the index state for this repo, including the embedding model and the time of the last index. "
        "Its repo field names the repo this server serves, and its lenses list says whether keyword, vector, "
        "and exact search can be asked. "
        "A person runs a first build or a rebuild in a terminal; an agent reports the reason. "
        "It never changes the index and calls no network.",
        annotations=_READ_ONLY,
    )
    def status() -> CallToolResult:
        return _result(_from_core(lambda: index_core.status(bound())))

    @server.tool(
        description="Find the places that answer a question. Each hit has a path, a line range, and a snippet, "
        "and each lens has a status. It never updates the index. "
        "The vector lens sends the question, and only the question, to OpenRouter, and needs OPENROUTER_API_KEY. "
        "Without the key, or when the vector length does not match the index, keyword hits still come back. "
        "When no lens answers, the result is an error that still holds the JSON with each lens reason. "
        "Without an index, the exact tool still finds a literal string. "
        f"The limit defaults to {search_core.LIMIT} and allows 1 to {search_core.MAX_LIMIT}. "
        "Prefer one focused question that names the behavior you need. "
        "If the first hits miss, ask at most one tighter follow-up, then fall back to grep or reading files. "
        "Do not skip `search` for a blind multi-grep thrash on “where is this handled” questions.",
        annotations=_SEARCH,
    )
    def search(question: str, limit: int = search_core.LIMIT) -> CallToolResult:
        return _lens_result(_from_core(lambda: search_core.search(bound(), question, limit)))

    @server.tool(
        description="Find the lines that hold a literal, case-sensitive string, with ripgrep. "
        "The text is one line; a line break is an error. "
        "Each hit has a path, a line, and the matched line as its snippet. Hits come in path and line order, "
        "cut at the limit, not ranked. "
        "It needs no index and no key, and it writes nothing. Hidden files are searched. "
        "It never searches the files on the deny list (secret-shaped files such as .env*, *.key and database.yml, "
        "dependency and build folders, and tool folders), the .git folder, gitignored files, symlinks, "
        "or files that ripgrep finds to be binary. "
        "When ripgrep fails or times out, the result is an error that still holds the JSON with the lens reason. "
        "Without ripgrep on the PATH, the tool returns an error. "
        f"The limit defaults to {exact_core.LIMIT} and allows 1 to {exact_core.MAX_LIMIT}.",
        annotations=_READ_ONLY,
    )
    def exact(text: str, limit: int = exact_core.LIMIT) -> CallToolResult:
        return _lens_result(_from_core(lambda: exact_core.search(bound(), text, limit)))

    @server.tool(
        description="Refresh an index that already exists. It sends changed chunks to the paid embedding API, "
        "and needs OPENROUTER_API_KEY. "
        "It refuses a first build, and a first build or a rebuild that stopped early. It has no rebuild switch: "
        "a person runs `codegrasp index` "
        "or `codegrasp index --rebuild` in a terminal. "
        "When the index needs a rebuild, this tool says so and does not start, even if the key is missing. "
        "A refresh can outlast the client's wait. Call status afterward. "
        "Status says indexing while a run holds the lock.",
        annotations=_INDEX,
    )
    def index() -> CallToolResult:
        root = _from_core(bound)
        report = _from_core(lambda: index_core.status(root))
        if report["state"] == "missing":
            raise ToolError(index_core.MISSING)
        # The tool cannot rebuild. Say so before the key check, which would hide this reason.
        if report["state"] == "needs_rebuild":
            raise ToolError(report["reason"])
        if report["last_indexed_at"] is None:  # no run has finished: a first build is running or stopped
            raise ToolError(report["reason"] if report["state"] == "indexing" else index_core.UNFINISHED)
        return _result(_from_core(lambda: index_core.run(root, refresh_only=True)))

    return server


def run_stdio(server: MCPServer, line: str) -> None:
    """Print `line` once on stderr, then serve one process over stdio. Only protocol messages reach stdout."""
    # The SDK points fd 1 at stderr while it serves, then restores fd 1 at shutdown.
    # A block-buffered print would flush onto the protocol channel after that restore.
    sys.stdout.reconfigure(line_buffering=True)
    print(line, file=sys.stderr)
    server.run()
