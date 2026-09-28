"""List a repo's files once, and sort each one into indexable, skipped, or denied.

One deny list lives here. The index, exact search (F-17), and symbol lookup
(F-18) all use it. `scan` checks the deny list before it opens anything, so a
denied file is never read by any lens.
"""

import hashlib
import os
import stat
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path

from codegrasp import CodegraspError

SECRET = "secret"
DEPENDENCY = "dependency or build output"
TOOL = "tool folder"

# Gitignore glob syntax. A leading slash, or a slash inside the pattern,
# anchors it at the repo root. A pattern with only a trailing slash matches a
# folder name at any depth. Any other pattern matches a file or folder name at
# any depth, and a matching folder covers everything below it.
# Matching ignores letter case, so every pattern is lower case. The order here is
# the report order.
DENY = (
    (".env*", SECRET),
    ("*.env", SECRET),
    ("*.pem", SECRET),
    ("*.key", SECRET),
    ("*.p12", SECRET),
    ("*.pfx", SECRET),
    ("*.ppk", SECRET),
    ("id_rsa*", SECRET),
    ("id_ed25519*", SECRET),
    ("id_ecdsa*", SECRET),
    ("id_dsa*", SECRET),
    (".npmrc", SECRET),
    (".netrc", SECRET),
    (".pgpass", SECRET),
    (".git-credentials", SECRET),
    (".pypirc", SECRET),
    ("*.yml.enc", SECRET),
    ("config/database.yml", SECRET),
    ("config/application.yml", SECRET),
    ("secrets.yml", SECRET),
    (".htpasswd", SECRET),
    ("*.jks", SECRET),
    ("*.keystore", SECRET),
    ("*.tfvars", SECRET),
    ("*.tfstate*", SECRET),
    ("*credentials*.json", SECRET),
    ("*service-account*.json", SECRET),
    (".aws/", SECRET),
    (".ssh/", SECRET),
    (".docker/", SECRET),
    (".bundle/", SECRET),
    ("/vendor/", DEPENDENCY),
    ("/tmp/", DEPENDENCY),
    ("/log/", DEPENDENCY),
    ("/coverage/", DEPENDENCY),
    ("/build/", DEPENDENCY),
    ("/dist/", DEPENDENCY),
    ("/public/assets/", DEPENDENCY),
    ("/public/packs/", DEPENDENCY),
    ("node_modules/", DEPENDENCY),
    (".git/", TOOL),
    (".codegrasp/", TOOL),
    (".ruby-lsp/", TOOL),
)

LOCKFILES = frozenset(
    {
        "gemfile.lock",
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "uv.lock",
        "poetry.lock",
        "cargo.lock",
        "composer.lock",
    }
)
MAX_FILE_BYTES = 1_000_000
BINARY_SNIFF_BYTES = 8192
# A longer line marks a minified or generated file. It must not exceed chunk.MAX_CHARS,
# or that line would make a chunk over the cap.
MAX_LINE_CHARS = 6000
NAME_NOT_UTF8 = "name not UTF-8"


@dataclass(frozen=True)
class Entry:
    """One listed file and what the walk decided about it."""

    path: str
    category: str | None = None  # the deny category, when the file is denied
    pattern: str | None = None  # the deny pattern that matched
    skip_reason: str | None = None  # why the index skips this file
    text: str | None = None
    sha256: str | None = None
    vanished: bool = False  # listed, but gone by the time it was read


def child_env() -> dict[str, str]:
    """The environment for a child process: the parent's, without the API key.

    git, ripgrep, and a language server never need OPENROUTER_API_KEY.
    """
    env = dict(os.environ)
    env.pop("OPENROUTER_API_KEY", None)
    return env


def _git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", *args], cwd=cwd, env=child_env(), capture_output=True)
    except FileNotFoundError:
        raise CodegraspError("git is not installed; CodeGrasp needs git to list a repo's files")


def repo_root(path: str | os.PathLike) -> Path:
    """The git top level of `path`. Exit 2 when it is not inside a git repo."""
    folder = Path(path).expanduser()
    if not folder.is_dir():
        raise CodegraspError(f"not a folder: {folder}" if folder.exists() else f"no such folder: {folder}")
    result = _git(["rev-parse", "--show-toplevel"], folder)
    if result.returncode != 0:
        raise CodegraspError(f"not a git repository: {folder}")
    return Path(os.fsdecode(result.stdout.rstrip(b"\n")))


def list_files(root: Path) -> list[str]:
    """Tracked files, plus untracked files that the repo's ignore rules do not exclude."""
    result = _git(["ls-files", "-z", "--cached", "--others", "--exclude-standard"], root)
    if result.returncode != 0:
        detail = "; ".join(line.strip() for line in os.fsdecode(result.stderr).splitlines() if line.strip())
        raise CodegraspError(f"git could not list the files in {root}: {detail}")
    paths = sorted({os.fsdecode(raw) for raw in result.stdout.split(b"\0") if raw})
    # A tracked file deleted from the working tree is gone; lexists keeps a broken symlink.
    return [path for path in paths if os.path.lexists(root / path)]


def _glob_matches(pattern: str, path: str) -> bool:
    folder_only = pattern.endswith("/")
    core = pattern.rstrip("/")
    anchored = core.startswith("/") or "/" in core
    wanted = core.lstrip("/").split("/")
    parts = path.split("/")
    if anchored:
        # A folder pattern matches only when the path goes below that folder.
        if len(parts) < len(wanted) or (folder_only and len(parts) == len(wanted)):
            return False
        return all(fnmatchcase(part, want) for part, want in zip(parts, wanted))
    names = parts[:-1] if folder_only else parts
    return any(fnmatchcase(name, wanted[0]) for name in names)


def deny_match(path: str) -> tuple[str, str] | None:
    """The (pattern, category) that denies `path`, or None. Letter case does not matter."""
    lowered = path.lower()  # `.ENV` and `firebaseCredentials.json` are secrets too
    for pattern, category in DENY:
        if _glob_matches(pattern, lowered):
            return pattern, category
    return None


def name_skip(path: str) -> str | None:
    """Why the index skips a file by its name alone, or None. Letter case does not matter."""
    name = os.path.basename(path).lower()
    if name in LOCKFILES:
        return "lockfile"
    if name.endswith((".min.js", ".min.css")):
        return "minified"
    if name.endswith(".map"):
        return "source map"
    if name.endswith(".svg"):
        return "svg"
    return None


def _utf8(path: str) -> bool:
    try:
        path.encode("utf-8")
    except UnicodeEncodeError:  # git listed bytes that are not UTF-8 (possible on Linux)
        return False
    return True


def _inside(root: Path, full: Path) -> bool:
    real_root = os.path.realpath(root)
    return os.path.realpath(full).startswith(real_root + os.sep)


def read_file(root: Path, path: str) -> Entry:
    """Read one listed file that no deny pattern matched."""
    full = root / path
    try:
        info = os.lstat(full)
    except FileNotFoundError:
        return Entry(path, vanished=True)
    except OSError as error:
        return Entry(path, skip_reason=f"unreadable ({type(error).__name__})")
    if not stat.S_ISREG(info.st_mode) or not _inside(root, full):
        return Entry(path, skip_reason="not a regular file")
    if info.st_size > MAX_FILE_BYTES:
        return Entry(path, skip_reason="too large")
    try:
        with open(full, "rb") as handle:
            data = handle.read()
    except FileNotFoundError:
        return Entry(path, vanished=True)
    except OSError as error:
        return Entry(path, skip_reason=f"unreadable ({type(error).__name__})")
    digest = hashlib.sha256(data).hexdigest()
    if b"\0" in data[:BINARY_SNIFF_BYTES]:
        return Entry(path, skip_reason="binary", sha256=digest)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return Entry(path, skip_reason="not UTF-8", sha256=digest)
    if any(len(line) > MAX_LINE_CHARS for line in text.split("\n")):
        return Entry(path, skip_reason="line too long", sha256=digest)
    return Entry(path, text=text, sha256=digest)


def scan(root: Path, paths: list[str] | None = None) -> Iterator[Entry]:
    """Every listed file, labelled, one at a time. A denied file is never opened."""
    for path in list_files(root) if paths is None else paths:
        match = deny_match(path)
        if match:
            yield Entry(path, pattern=match[0], category=match[1])
            continue
        reason = name_skip(path) if _utf8(path) else NAME_NOT_UTF8
        if reason:
            yield Entry(path, skip_reason=reason)
            continue
        yield read_file(root, path)
