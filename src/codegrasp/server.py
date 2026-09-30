"""The local stdio MCP server (F-11).

Each tool calls the same core as its command and returns that JSON as one text block.
"""

import json
import os
import sqlite3
import sys

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import CallToolResult, TextContent, ToolAnnotations

from codegrasp import CodegraspError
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


def _outside(folder: str) -> str:
    return (
        f"not a git repository: {folder}; start the client inside a repo, "
        "or register the server with --repo"
    )


def _result(payload: dict, *, is_error: bool = False) -> CallToolResult:
    """One compact JSON text block and no structured content, so the model reads one copy."""
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(payload, separators=(",", ":")))],
        is_error=is_error,
    )


def _from_core(fn):
    """Run a core call. Exit 1 and exit 2 become a tool error that keeps the core message.

    OSError and sqlite3.Error are bad setup, the same as the command. The tool keeps that text.
    """
    try:
        return fn()
    except CodegraspError as error:
        if error.exit_code in (1, 2):
            raise ToolError(error.message) from None
        raise
    except (OSError, sqlite3.Error) as error:
        raise ToolError(str(error)) from None


def build_server(repo: str | None, unresolved: str | None = None) -> MCPServer:
    """A server whose tools are bound to one repo.

    `repo` is None when serve could not resolve one. Only the plain
    "not a git repository" failure gets the longer hint. Any other failure
    keeps `unresolved` word for word. Callers that pass no message still get the hint.
    """
    if repo is None:
        folder = os.path.realpath(os.getcwd())
        plain = f"not a git repository: {folder}"
        if unresolved is None or unresolved == plain:
            problem = _outside(folder)
            line = f"{plain}; the tools will return an error"
        else:
            problem = unresolved
            line = f"{unresolved}; the tools will return an error"
    else:
        problem = None
        line = f"serving {repo}"

    def bound() -> str:
        if repo is None:
            raise ToolError(problem)
        return repo

    server = MCPServer("codegrasp")
    server._codegrasp_line = line  # run_stdio prints this once, on stderr

    @server.tool(
        description="Report the index state for this repo, including the embedding model and the time of the last index. "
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
        f"The limit defaults to {search_core.LIMIT} and allows 1 to {search_core.MAX_LIMIT}.",
        annotations=_SEARCH,
    )
    def search(question: str, limit: int = search_core.LIMIT) -> CallToolResult:
        result = _from_core(lambda: search_core.search(bound(), question, limit))
        answered = any(lens["status"] == "answered" for lens in result["lenses"])
        return _result(result, is_error=not answered)

    @server.tool(
        description="Refresh an index that already exists. It sends changed chunks to the paid embedding API. "
        "It refuses a first build, and it has no rebuild switch: a person runs `codegrasp index` "
        "or `codegrasp index --rebuild` in a terminal. "
        "When the index needs a rebuild, this tool says so and does not start, even if the key is missing. "
        "A refresh can outlast the client's wait. Call status afterward. "
        "Status says indexing while a run holds the lock.",
        annotations=_INDEX,
    )
    def index() -> CallToolResult:
        root = bound()
        report = _from_core(lambda: index_core.status(root))
        if report["state"] == "missing":
            raise ToolError(index_core.MISSING)
        # The tool cannot rebuild. Say so before the key check, which would hide this reason.
        if report["state"] == "needs_rebuild":
            raise ToolError(report["reason"])
        return _result(_from_core(lambda: index_core.run(root)))

    return server


def run_stdio(server: MCPServer) -> None:
    """Serve one process over stdio. Only protocol messages reach stdout."""
    # The SDK points fd 1 at stderr while it serves, then restores fd 1 at shutdown.
    # A block-buffered print would flush onto the protocol channel after that restore.
    sys.stdout.reconfigure(line_buffering=True)
    print(server._codegrasp_line, file=sys.stderr)
    server.run()
