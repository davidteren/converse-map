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
from codegrasp import corpus as corpus_core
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
        "Its repo field names the repo this server serves. "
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
        "Set keyword_only=true for local search with no network calls, even when a key exists. "
        "Set profile=documents to rank code and notes equally. path_prefix is a relative file or folder. "
        "When no lens answers, the result is an error that still holds the JSON with each lens reason. "
        f"The limit defaults to {search_core.LIMIT} and allows 1 to {search_core.MAX_LIMIT}. "
        "Prefer one focused question that names the behavior you need. "
        "If the first hits miss, ask at most one tighter follow-up, then fall back to grep or reading files. "
        "Do not skip `search` for a blind multi-grep thrash on “where is this handled” questions.",
        annotations=_SEARCH,
    )
    def search(question: str, limit: int = search_core.LIMIT, keyword_only: bool = False,
               profile: str = "code", path_prefix: str | None = None) -> CallToolResult:
        result = _from_core(lambda: search_core.search(bound(), question, limit, keyword_only=keyword_only,
                                                      profile=profile, path_prefix=path_prefix))
        answered = any(lens["status"] == "answered" for lens in result["lenses"])
        return _result(result, is_error=not answered)

    @server.tool(
        description="Refresh an index that already exists. It sends changed chunks to the paid embedding API, "
        "and needs OPENROUTER_API_KEY. "
        "Set keyword_only=true to refresh locally without embedding or network calls. "
        "A local-only first build does not authorize a paid refresh: a person must complete "
        "an embedding build in a terminal before this tool can send source text. "
        "It refuses a first build, and a first build or a rebuild that stopped early. It has no rebuild switch: "
        "a person runs `codegrasp index` "
        "or `codegrasp index --rebuild` in a terminal. "
        "When the index needs a rebuild, this tool says so and does not start, even if the key is missing. "
        "A refresh can outlast the client's wait. Call status afterward. "
        "Status says indexing while a run holds the lock.",
        annotations=_INDEX,
    )
    def index(keyword_only: bool = False) -> CallToolResult:
        root = _from_core(bound)
        report = _from_core(lambda: index_core.status(root))
        if report["state"] == "missing":
            raise ToolError(index_core.MISSING)
        # The tool cannot rebuild. Say so before the key check, which would hide this reason.
        if report["state"] == "needs_rebuild":
            raise ToolError(report["reason"])
        if report["last_indexed_at"] is None:  # no run has finished: a first build is running or stopped
            raise ToolError(report["reason"] if report["state"] == "indexing" else index_core.UNFINISHED)
        if not keyword_only and report.get("last_embedded_at") is None:
            raise ToolError(index_core.NO_EMBEDDING_BUILD)
        return _result(_from_core(lambda: index_core.run(root, refresh_only=True, keyword_only=keyword_only)))

    @server.tool(
        description="Show a bounded map of immediate files and folders at a relative prefix. "
        "Headings and hashes come from the existing index, not inferred topics. "
        "Coverage counts indexed, skipped, denied, and unindexed files in the current Git listing. "
        "Use prefix to drill down, and offset to page. File headings are capped; use read for source details. "
        "Does not refresh the index or call the network. Source freshness is checked by read.",
        annotations=_READ_ONLY,
    )
    def map(prefix: str = "", limit: int = corpus_core.MAP_LIMIT, offset: int = 0) -> CallToolResult:
        return _result(_from_core(lambda: corpus_core.map(bound(), prefix=prefix, limit=limit, offset=offset)))

    @server.tool(
        description="Read a bounded range from an indexed source path relative to the Git root. "
        "Checks the source SHA256 against the index and refuses changed, excluded, or linked files. "
        f"Defaults to {corpus_core.READ_LINES} lines and {corpus_core.READ_CHARS} characters; "
        f"caps output at {corpus_core.MAX_READ_LINES} lines and {corpus_core.MAX_READ_CHARS} characters. "
        "Returns source hash, actual line range, and truncation details. Never refreshes or calls the network.",
        annotations=_READ_ONLY,
    )
    def read(path: str, start_line: int = 1, end_line: int | None = None,
             max_chars: int = corpus_core.READ_CHARS) -> CallToolResult:
        return _result(_from_core(lambda: corpus_core.read(bound(), path, start_line=start_line,
                                                          end_line=end_line, max_chars=max_chars)))

    return server


def run_stdio(server: MCPServer, line: str) -> None:
    """Print `line` once on stderr, then serve one process over stdio. Only protocol messages reach stdout."""
    # The SDK points fd 1 at stderr while it serves, then restores fd 1 at shutdown.
    # A block-buffered print would flush onto the protocol channel after that restore.
    sys.stdout.reconfigure(line_buffering=True)
    print(line, file=sys.stderr)
    server.run()
