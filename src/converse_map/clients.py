"""Client registration (F-23): register `conv-map serve` with a named MCP client.

Map never edits another tool's config file. For Claude Code, Codex, and Grok it runs the client's
own `mcp add` command. For Cursor and VS Code it prints the block or the line. It reads a client's
config only to find an existing `conv-map` entry, and it never prints a stored value.
"""

import json
import os
import shlex
import shutil
import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from converse_map import MapError, embed, walk

NAME = "conv-map"
TIMEOUT = 60  # seconds for the client's own command
UNCHECKED = "No real client has checked this line yet."


@dataclass
class Plan:
    """What `setup` does for one client: the line, the file it changes, and the undo line."""

    label: str
    scope: str | None
    line: str
    file: str | None
    undo: str
    argv: list[str] | None = None  # None: a print-only client
    cwd: Path | None = None
    config: Path | None = None  # the file setup reads for an existing entry
    entry_path: tuple[str, ...] = ()
    next: list[str] = field(default_factory=list)


def _home(*parts: str) -> Path:
    return Path(os.path.expanduser("~"), *parts)


def serve_args(root: Path | None) -> list[str]:
    return ["serve", "--repo", str(root)] if root else ["serve"]


def plan(client: str, root: Path | None) -> Plan:
    """The plan for `client`. With `root`, the entry runs `conv-map serve --repo ROOT`."""
    args = serve_args(root)
    restart = f"restart the client, then ask it to call the {NAME} status tool"
    if client == "claude":
        scope = "local" if root else "user"
        argv = ["claude", "mcp", "add", "--scope", scope, NAME, "--", NAME, *args]
        undo = shlex.join(["claude", "mcp", "remove", "--scope", scope, NAME])
        line = shlex.join(argv)
        if root:  # local scope belongs to the folder the command runs in, so the lines say where
            line, undo = (f"cd {shlex.quote(str(root))} && {part}" for part in (line, undo))
        where = ("projects", str(root), "mcpServers", NAME) if root else ("mcpServers", NAME)
        config = _home(".claude.json")
        return Plan("Claude Code", scope, line, "~/.claude.json", undo, argv, root, config, where, [restart])
    if client == "grok":
        argv = ["grok", "mcp", "add", "--scope", "user", NAME, NAME, "--", *args]
        undo = shlex.join(["grok", "mcp", "remove", "--scope", "user", NAME])
        config = _home(".grok", "config.toml")
        return Plan("Grok", "user", shlex.join(argv), "~/.grok/config.toml", undo, argv, None, config, ("mcp_servers", NAME), [restart])
    if client == "codex":
        argv = ["codex", "mcp", "add", NAME, "--", NAME, *args]
        codex_home = os.environ.get("CODEX_HOME")
        config = Path(codex_home, "config.toml") if codex_home else _home(".codex", "config.toml")
        shown = str(config) if codex_home else "~/.codex/config.toml"
        key_step = (
            f'add env_vars = ["{embed.KEY}"] under [mcp_servers.{NAME}] in {shown}, '
            "so Codex forwards the key from its environment; set tool_timeout_sec there too, for a long index call"
        )
        undo = shlex.join(["codex", "mcp", "remove", NAME])
        return Plan("Codex", "user", shlex.join(argv), shown, undo, argv, None, config, ("mcp_servers", NAME), [key_step, restart])
    if client == "cursor":
        block = {"mcpServers": {NAME: {"command": NAME, "args": args, "env": {embed.KEY: f"${{env:{embed.KEY}}}"}}}}
        return Plan(
            "Cursor", None, json.dumps(block, indent=2), None,
            f"delete the {NAME} block from ~/.cursor/mcp.json",
            next=[f"merge this block into ~/.cursor/mcp.json. {UNCHECKED}", restart],
        )
    if client == "vscode":
        spec = json.dumps({"name": NAME, "type": "stdio", "command": NAME, "args": args}, separators=(",", ":"))
        return Plan(
            "VS Code", None, shlex.join(["code", "--add-mcp", spec]), None,
            f"remove the {NAME} server in VS Code",
            next=[f"run the line. {UNCHECKED}", restart],
        )
    raise MapError(f"unknown client: {client}")


def existing(p: Plan) -> dict | None:
    """The `conv-map` entry at the scope of this run, or None. A file that does not parse is exit 2."""
    if p.config is None or not p.config.exists():
        return None
    try:
        data = json.loads(p.config.read_bytes()) if p.config.suffix == ".json" else tomllib.loads(p.config.read_text())
    except (ValueError, OSError):  # quote nothing from the file: it can hold secrets
        raise MapError(
            f"cannot read {p.config}, so setup cannot tell if a {NAME} entry is there; nothing changed. "
            f"Fix the file, or register by hand: {p.line}"
        ) from None
    for key in p.entry_path:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data if isinstance(data, dict) else None


def compare(p: Plan, entry: dict, root: Path | None) -> None:
    """Return when `entry` is the entry this run writes: the same program and arguments, and no
    stored key. Other keys, such as env_vars and time limits, do not count. Raise exit 2 when it differs."""
    expected = [NAME, *serve_args(root)]
    stored_key = isinstance(entry.get("env"), dict) and embed.KEY in entry["env"]
    if [entry.get("command"), *(entry.get("args") or [])] == expected and not stored_key:
        return
    # The stored command and arguments are not quoted: they can hold a key or a token.
    scope = f" at {p.scope} scope" if p.scope else ""
    why = f"; it stores a value for {embed.KEY}, which belongs in the environment" if stored_key else ""
    raise MapError(
        f"{p.label} already has a different {NAME} entry{scope}{why}. Nothing changed. "
        f"Remove it with `{p.undo}`, then run setup again"
    )


def run(p: Plan) -> tuple[str, str | None]:
    """Run the client's own command. Returns (outcome, the client's error or None)."""
    try:
        result = subprocess.run(
            p.argv, cwd=p.cwd, env=walk.child_env(), stdin=subprocess.DEVNULL,
            capture_output=True, text=True, errors="replace", timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return "timed_out", f"{p.argv[0]} did not finish in {TIMEOUT} seconds"
    except OSError as error:
        return "client_failed", f"{p.argv[0]} did not run: {error.strerror or error}"
    if result.returncode != 0:
        said = (result.stderr or result.stdout).strip()
        key = os.environ.get(embed.KEY)
        if key:  # the client can quote its own config, which may hold the key
            said = said.replace(key, f"<{embed.KEY}>")
        return "client_failed", f"{p.argv[0]} exited {result.returncode}" + (f": {said}" if said else "")
    return "registered", None


def program_found(p: Plan) -> bool:
    return p.argv is not None and shutil.which(p.argv[0]) is not None
