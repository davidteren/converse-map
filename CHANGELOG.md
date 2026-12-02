# Changelog

Each version has one section. The newest is first. `pyproject.toml` holds the version, and a test checks that this file and `docs/install-lines.json` name the same one.

## 0.2.0

- Install with no checkout: one `uv tool install` line from the git URL at the tag `v0.2.0`, with Python 3.12. A pipx line, the upgrade steps, and the uninstall lines are in the README. The lines live in `docs/install-lines.json`.
- `conv-map doctor` reports what the machine has and lacks: Python, SQLite, git, ripgrep, the key, the index, the `conv-map` command on the PATH, the global git excludes file, and each agent client. It never prints the key.
- `conv-map setup --client NAME` registers the MCP server with Claude Code, Codex, or Grok through the client's own command, and prints the block or the line for Cursor and VS Code. It never stores the key, refuses a different existing entry, and prints the undo line. `--dry-run` shows the line and the file without a change.
- The build backend bound now allows `uv_build` up to 0.13.
- The wheel and the source package now include the MIT `LICENSE` file.

## 0.1.0

- The first build, with no release tag: `index`, `search`, `exact`, `status`, and `serve`.
