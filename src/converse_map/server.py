"""The local stdio MCP server (F-11).

Each tool calls the same core as its command. The model reads one compact JSON text block.
The same object is `structuredContent`, for a client that wants data rather than text.
A failure the model can act on is that JSON with `isError` set, `message` from the core,
and `next` naming the exact next call. A bug still becomes the SDK's tool error.
"""

import hashlib
import json
import sqlite3
import sys
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from typing import Annotated

import anyio
from mcp.server.mcpserver import Context, MCPServer
from mcp_types import CallToolResult, TextContent, ToolAnnotations
from pydantic import Field

from converse_map import MapError, chunk, embed, store, walk
from converse_map import exact as exact_core
from converse_map import index as index_core
from converse_map import search as search_core

_READ_ONLY = ToolAnnotations(
    read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)
_SEARCH = ToolAnnotations(
    read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True
)
# A rebuild deletes the index, and every build or rebuild is a paid call, so a client should ask first.
_INDEX = ToolAnnotations(
    read_only_hint=False, destructive_hint=True, idempotent_hint=False, open_world_hint=True
)


RESTART = "conv-map changed on disk after this server started; restart the client to load the new version"
CONFIRM = "rebuild"

NEXT_RESTART = "Restart the client, then call the tool again."
NEXT_PASS_REPO = (
    "Pass repo set to a folder inside a git repo that is not the home folder and does not hold it. "
    "A relative path is resolved from the server's working directory. "
    "Or start the server with --repo."
)
NEXT_KEY = (
    "Export OPENROUTER_API_KEY in the shell that starts the client, then restart the client and call index again. "
    "Do not put the key in a config file."
)
NEXT_BAD_KEY = (
    "Set OPENROUTER_API_KEY again without a space or a line break, in the shell that starts the client, "
    "then restart the client and call index again."
)
NEXT_WAIT = "Wait, then call status. When state is not indexing, call index again."
NEXT_SEARCH_LATER = "Wait, then call status. When state is not indexing, call search again."
NEXT_CREDITS = (
    "Add credits to the OpenRouter account, then call index again. "
    "Read report when this attempt embedded any chunks."
)
# Every next step that starts a first build or a rebuild says to ask the person first (PRD v1.10).
ASK = "Ask the person first, and go on only when they say yes in this session. "
NEXT_REBUILD = ASK + (
    'Call index again with rebuild set to true and confirm set to the exact string "rebuild". '
    "That deletes this index and re-embeds every chunk, which sends the repo's code to OpenRouter and costs money. "
    "This call did not start."
)
NEXT_REBUILD_AFTER = ASK + (
    'Call index again with rebuild set to true and confirm set to the exact string "rebuild". '
    "That deletes this index and re-embeds every chunk, which sends the repo's code to OpenRouter and costs money. "
    "Read report for the tokens and cost of this attempt."
)
NEXT_REBUILD_THEN_SEARCH = ASK + (
    'Call index with rebuild set to true and confirm set to the exact string "rebuild", then call search again. '
    "The rebuild deletes this index and re-embeds every chunk, which sends the repo's code to OpenRouter and costs money. "
    "This search did not start that rebuild."
)
NEXT_FORBIDDEN = (
    "Check the OpenRouter account settings for permissions, guardrails, or moderation, then call index again. "
    "Read report when this attempt embedded any chunks."
)
NEXT_CONFIRM = ASK + (
    'Call index again with rebuild set to true and confirm set to the exact string "rebuild". '
    "This call did not start."
)
NEXT_RESUME_NOT_REBUILD = (
    "Call index again for this repo without rebuild. It resumes and keeps the chunks already paid for. "
    "This call did not start."
)
NEXT_RESUME = "Call index again for this repo. It resumes. Read report for the tokens and cost of this attempt."
NEXT_FIRST_BUILD = ASK + (
    "A first build sends the repo's code to OpenRouter and costs money. On a yes, call index for this repo."
)
NEXT_SEARCH_INDEX = NEXT_FIRST_BUILD + " Then call search again."
NEXT_LIMIT = f"Call search again with limit set from 1 to {search_core.MAX_LIMIT}."
NEXT_EXACT_LIMIT = f"Call exact again with limit set from 1 to {exact_core.MAX_LIMIT}."
NEXT_TEXT = 'Call exact again with one line of literal text, such as "def total".'
NEXT_QUESTION = 'Call search again with a question, such as "where are invoices totalled".'
NEXT_NO_LENS = "Read each lens reason and follow it. Do not repeat the same question unchanged."
NEXT_SETUP = "Read the message and do what it says, then call the tool again."
NEXT_UNTRACK = ASK + (
    "Run the git rm command in the message, then call index with rebuild set to true "
    'and confirm set to the exact string "rebuild". This call did not start.'
)

_REPO = Annotated[
    str | None,
    Field(
        description="A folder inside the git repo this call should use. "
        "Omit it to use the repo this server was started for. "
        "A relative path is resolved from the server's working directory."
    ),
]

_SOURCE = Path(__file__).parent


def _code() -> str:
    """A digest of what a new server would load: the conv-map source and the installed parser.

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
    """The tool error for a server started outside a git repo, when the call passes no repo."""
    return (
        f"{message}; pass repo on the tool call, start the client inside a repo, "
        "or register the server with --repo"
    )


class _ToolFailure(Exception):
    """A failure the model can correct. It becomes a tool result, not a protocol error."""

    def __init__(self, message: str, nxt: str, report: dict | None = None):
        super().__init__(message)
        self.message = message
        self.nxt = nxt
        self.report = report


def _result(payload: dict, *, is_error: bool = False) -> CallToolResult:
    """One compact JSON text block, and the same object as structured content.

    The text is what the model reads. Structured content is the same object for client code.
    F-21 counts the text block. There is no second wording.
    """
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(payload, separators=(",", ":")))],
        structured_content=payload,
        is_error=is_error,
    )


def _failure(message: str, nxt: str, report: dict | None = None) -> CallToolResult:
    payload: dict = {"message": message, "next": nxt}
    if report is not None:
        payload["report"] = index_core.present_report(report)
    return _result(payload, is_error=True)


def _classify(error: MapError, tool: str) -> str:
    """The next call for a core error. The message stays the core's, word for word."""
    message = error.message
    if embed.NO_KEY in message:
        return NEXT_KEY
    if embed.BAD_KEY in message:
        return NEXT_BAD_KEY
    if "no credits" in message or "HTTP 402" in message:
        return NEXT_CREDITS
    # 403 is account settings, not a missing key. A rejected key mid-run still says "run again to resume".
    if "HTTP 403" in message:
        return NEXT_FORBIDDEN
    if isinstance(error, embed.KeyRejected) or "HTTP 401" in message or "rejected the key" in message:
        return NEXT_KEY
    if message == index_core.INDEXING:
        return NEXT_SEARCH_LATER if tool == "search" else NEXT_WAIT
    if message == store.BUSY:
        return NEXT_WAIT
    if message == index_core.MISSING:
        return NEXT_SEARCH_INDEX if tool == "search" else NEXT_FIRST_BUILD
    if message.startswith("--limit must be"):
        return NEXT_EXACT_LIMIT if tool == "exact" else NEXT_LIMIT
    if message.startswith("the question is empty"):
        return NEXT_QUESTION
    if tool == "exact" and message.startswith("the text "):
        return NEXT_TEXT
    if isinstance(error, walk.NotARepo) or "home folder" in message or message.startswith("not a folder"):
        return NEXT_PASS_REPO
    if message.startswith("no such folder") or message.startswith("git cannot use"):
        return NEXT_PASS_REPO
    if index_core.PAID_INCOMPLETE in message:
        return NEXT_RESUME_NOT_REBUILD
    if "git rm" in message:
        return NEXT_UNTRACK
    if isinstance(error, store.NeedsRebuild) or "conv-map index --rebuild" in message:
        if tool == "search":
            return NEXT_REBUILD_THEN_SEARCH
        if error.report is not None:
            return NEXT_REBUILD_AFTER
        return NEXT_REBUILD
    if error.exit_code == 1 or "again to resume" in message:
        return NEXT_RESUME
    return NEXT_SETUP


def _lens_result(result: dict) -> CallToolResult:
    """A lens result. When no lens answered, it is an error that still holds each lens reason, plus next."""
    if any(lens["status"] == "answered" for lens in result["lenses"]):
        return _result(result)
    return _result({**result, "message": "no lens answered", "next": NEXT_NO_LENS}, is_error=True)


def _call(fn, tool: str):
    """Run a core call. A core error becomes a tool failure that keeps the core message.

    OSError and sqlite3.Error are bad setup, the same as the command. The tool keeps that text.
    """
    try:
        return fn()
    except _ToolFailure:
        raise
    except MapError as error:
        raise _ToolFailure(error.message, _classify(error, tool), error.report) from None
    except (OSError, sqlite3.Error) as error:
        raise _ToolFailure(str(error), NEXT_SETUP) from None


class _Steps:
    """Progress values for one index call. Each notification uses a higher number."""

    def __init__(self) -> None:
        self.n = 0

    def bump(self) -> float:
        self.n += 1
        return float(self.n)


async def _tell(ctx: Context | None, steps: _Steps, line: str) -> None:
    """One progress notification. A client that did not ask gets nothing, and a failure here does not stop the run."""
    if ctx is None:
        return
    try:
        await ctx.report_progress(steps.bump(), message=line)
    except Exception:
        return


def build_server(repo: str | None, problem: str | None = None) -> MCPServer:
    """A server whose tools default to one repo. A call can pass another folder."""
    loaded = _code()

    def resolve(repo_arg: str | None) -> str:
        # A newer conv-map may chunk, deny, or embed in another way, and the index it built
        # would look like one that needs a rebuild. Only a restart loads the new code (issue #13).
        if _code() != loaded:
            raise _ToolFailure(RESTART, NEXT_RESTART)
        # Blank means "not given". A real path keeps its spaces: a folder name can start or end with one.
        if repo_arg and repo_arg.strip():
            return str(walk.repo_root(repo_arg))
        if repo is None:
            raise _ToolFailure(problem or "no repo", NEXT_PASS_REPO)
        return repo

    if repo:
        instructions = (
            f"conv-map for the git repo at {repo}. "
            "Pass repo on index, search, exact, or status to use a different git repo on this machine."
        )
    else:
        instructions = problem or "no repo"
    server = MCPServer("conv-map", instructions=instructions)

    @server.tool(
        description="Report the index state for one git repo, including the embedding model and the time of the last index. "
        "Pass repo to choose the repo. Omit it to use the repo this server was started for. "
        "The repo field names the repo this call used, and the lenses list says whether keyword, vector, "
        "and exact search can be asked. "
        "When state is missing, estimate gives the file count and the byte size from git's listing. "
        "That estimate is not a price: tokens and cost stay unknown until index runs. "
        "It never changes the index and calls no network. "
        "Read state and reason. On an error, follow next.",
        annotations=_READ_ONLY,
    )
    def status(repo: _REPO = None) -> CallToolResult:
        try:
            root = _call(lambda: resolve(repo), "status")
            report = _call(lambda: index_core.status(root), "status")
        except _ToolFailure as error:
            return _failure(error.message, error.nxt, error.report)
        if report["state"] == "missing":
            report = dict(report)
            try:
                report["estimate"] = index_core.rough_size(root)
            except (MapError, OSError) as error:
                unknown = dict.fromkeys(("files", "bytes", "unreadable", "tokens", "cost"), "unknown")
                report["estimate"] = {**unknown, "note": f"the size estimate failed: {error}. {index_core.ESTIMATE_NOTE}"}
        return _result(report)

    @server.tool(
        description="Find the places that answer a question. Each hit has a path, a line range, and a snippet, "
        "and each lens has a status. It never updates the index. "
        "Pass repo to choose the repo. Omit it to use the repo this server was started for. "
        "The vector lens sends the question, and only the question, to OpenRouter, and needs OPENROUTER_API_KEY. "
        "Without the key, or when the vector length does not match the index, keyword hits still come back. "
        "When no lens answers, the result is an error that still holds each lens reason, plus next. "
        "Without an index, the exact tool still finds a literal string. "
        f"The limit defaults to {search_core.LIMIT} and allows 1 to {search_core.MAX_LIMIT}. "
        "Prefer one focused question that names the behavior you need. "
        "If the first hits miss, ask at most one tighter follow-up, then fall back to grep or reading files. "
        "Do not skip `search` for a blind multi-grep thrash on “where is this handled” questions.",
        annotations=_SEARCH,
    )
    def search(question: str, limit: int = search_core.LIMIT, repo: _REPO = None) -> CallToolResult:
        try:
            root = _call(lambda: resolve(repo), "search")
            result = _call(lambda: search_core.search(root, question, limit), "search")
        except _ToolFailure as error:
            return _failure(error.message, error.nxt, error.report)
        return _lens_result(result)

    @server.tool(
        description="Find the lines that hold a literal, case-sensitive string, with ripgrep. "
        "The text is one line; a line break is an error. "
        "Each hit has a path, a line, and the matched line as its snippet. Hits come in path and line order, "
        "cut at the limit, not ranked. "
        "It needs no index and no key, and it writes nothing. Hidden files are searched. "
        "Pass repo to choose the repo. Omit it to use the repo this server was started for. "
        "It never searches the files on the deny list (secret-shaped files such as .env*, *.key and database.yml, "
        "dependency and build folders, and tool folders), the .git folder, gitignored files, symlinks, "
        "or files that ripgrep finds to be binary. "
        "When ripgrep fails or times out, the result is an error that still holds the lens reason, plus next. "
        "Without ripgrep on the PATH, the tool returns an error. "
        f"The limit defaults to {exact_core.LIMIT} and allows 1 to {exact_core.MAX_LIMIT}.",
        annotations=_READ_ONLY,
    )
    def exact(text: str, limit: int = exact_core.LIMIT, repo: _REPO = None) -> CallToolResult:
        try:
            root = _call(lambda: resolve(repo), "exact")
            result = _call(lambda: exact_core.search(root, text, limit), "exact")
        except _ToolFailure as error:
            return _failure(error.message, error.nxt, error.report)
        return _lens_result(result)

    @server.tool(
        description="Build or refresh the index for one git repo. "
        "It sends new and changed chunks to the paid embedding API and needs OPENROUTER_API_KEY "
        "in the environment that started this server. The key is never stored or printed. "
        "Pass repo to choose the repo. Omit it to use the repo this server was started for. "
        "A first build or a rebuild sends the repo's code to OpenRouter and costs money, "
        "so start one only when the person asked for it in this session. "
        "Pass rebuild true only after the person said yes to a rebuild, "
        'and also pass confirm as the exact string "rebuild". '
        "That deletes the index and re-embeds every chunk. Any other confirm does not start. "
        "A stopped build resumes when you call index again without rebuild, so chunks already paid for stay. "
        "When the index needs a rebuild, this tool says so and does not start, even if the key is missing. "
        "The result includes tokens and cost in USD, or \"unknown\" when OpenRouter does not report them. "
        "A run that stops partway returns the same figures for the work it did, on report. "
        "While the call runs it sends a progress notification per step when the client asked for progress. "
        "If the client stops waiting, call status. State indexing means the run still holds the lock.",
        annotations=_INDEX,
    )
    async def index(
        repo: _REPO = None,
        rebuild: Annotated[
            bool,
            Field(
                description="Delete the index and embed every chunk again. A paid call. "
                'Refused unless confirm is the exact string "rebuild".'
            ),
        ] = False,
        confirm: Annotated[
            str | None,
            Field(description='Required with rebuild. Must be the exact string "rebuild". Anything else does not start.'),
        ] = None,
        ctx: Context | None = None,
    ) -> CallToolResult:
        # The SDK injects ctx and hides it from the model. A missing context only skips progress.
        steps = _Steps()

        def on_line(line: str) -> None:
            try:
                anyio.from_thread.run(_tell, ctx, steps, line)
            except Exception:
                return

        def prepare_and_run():
            # Status, the size estimate, and the run all block. They run off the event loop so one
            # repo's walk cannot stall progress for another call on this server.
            root = resolve(repo)
            report = index_core.status(root)
            if report["state"] == "indexing" and report["last_indexed_at"] is None:
                # A first build holds the lock. Say so before the key check, which would hide it.
                raise _ToolFailure(report["reason"], NEXT_WAIT)
            # A second rebuild would delete chunks already paid for. Resume instead.
            if rebuild and index_core.unfinished_paid_run(Path(root)):
                raise _ToolFailure(index_core.PAID_INCOMPLETE, NEXT_RESUME_NOT_REBUILD)
            if report["state"] == "needs_rebuild" and not rebuild:
                # A tracked index needs `git rm` before a rebuild can help. Confirm alone does not.
                nxt = NEXT_UNTRACK if "git rm" in (report["reason"] or "") else NEXT_REBUILD
                raise _ToolFailure(report["reason"], nxt)
            if rebuild and confirm != CONFIRM:
                raise _ToolFailure(
                    "rebuild deletes this index and re-embeds every chunk, which sends the repo's code to OpenRouter and costs money",
                    NEXT_CONFIRM,
                )
            if report["state"] == "missing":
                try:
                    size = index_core.rough_size(root)
                except (MapError, OSError):
                    size = None
                if size is not None:
                    on_line(
                        f"first build: {size['files']} files, {size['bytes']} bytes; "
                        "the result reports tokens and cost in USD, or unknown when OpenRouter does not"
                    )
            return index_core.run(root, rebuild=rebuild, progress=on_line)

        try:
            built = await anyio.to_thread.run_sync(lambda: _call(prepare_and_run, "index"))
        except _ToolFailure as error:
            return _failure(error.message, error.nxt, error.report)
        return _result(index_core.present_report(built))

    return server


def run_stdio(server: MCPServer, line: str) -> None:
    """Print `line` once on stderr, then serve one process over stdio. Only protocol messages reach stdout."""
    # The SDK points fd 1 at stderr while it serves, then restores fd 1 at shutdown.
    # A block-buffered print would flush onto the protocol channel after that restore.
    sys.stdout.reconfigure(line_buffering=True)
    print(line, file=sys.stderr)
    server.run()
