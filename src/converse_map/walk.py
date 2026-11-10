"""List a repo's files once, and sort each one into indexable, skipped, or denied.

One deny list lives here. The index, exact search (F-17), and symbol lookup
(F-18) all use it. `scan` checks the deny list before it opens anything, so a
denied file is never read by any lens.
"""

import errno
import hashlib
import os
import stat
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path

from converse_map import MapError

SECRET = "secret"
DEPENDENCY = "dependency or build output"
TOOL = "tool folder"

# Gitignore glob syntax. A leading `**/` matches at any depth. Otherwise a leading
# slash, or a slash inside the pattern, anchors it at the repo root. A pattern with only a trailing slash matches a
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
    ("*.p8", SECRET),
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
    ("database.yml", SECRET),  # at any depth: engines and monorepo apps keep passwords there too
    ("application.yml", SECRET),
    ("secrets.yml", SECRET),
    ("secrets.yaml", SECRET),
    ("secrets.json", SECRET),
    (".htpasswd", SECRET),
    ("*.jks", SECRET),
    ("*.keystore", SECRET),
    ("*.tfvars", SECRET),
    ("*.tfvars.json", SECRET),
    ("*.tfstate*", SECRET),
    ("*credentials*.json", SECRET),
    ("*service-account*.json", SECRET),
    ("*firebase-adminsdk*.json", SECRET),
    (".dockercfg", SECRET),
    (".aws/", SECRET),
    (".ssh/", SECRET),
    (".docker/", SECRET),
    (".kube/", SECRET),
    (".bundle/", SECRET),
    ("**/.kamal/secrets*", SECRET),  # Kamal's secrets files, which may hold passwords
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
    (".conv-map/", TOOL),
    (".codegrasp/", TOOL),  # the index folder under the old name: never search a leftover one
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
GIT_TIMEOUT = 60  # seconds; git lists Miela's files in well under one second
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


# The variables git clears when it moves to another repo (`git rev-parse --local-env-vars`).
# A git hook or a wrapper can export them, and they would point every git call at that repo.
# GIT_CONFIG_PARAMETERS and GIT_CONFIG_COUNT stay: they carry the user's own settings, such
# as a safe.directory exception, and the `-c` settings in `_git` come after them and win.
GIT_REPO_VARS = frozenset(
    {
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_CONFIG",
        "GIT_OBJECT_DIRECTORY",
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_IMPLICIT_WORK_TREE",
        "GIT_GRAFT_FILE",
        "GIT_INDEX_FILE",
        "GIT_NO_REPLACE_OBJECTS",
        "GIT_REPLACE_REF_BASE",
        "GIT_PREFIX",
        "GIT_SHALLOW_FILE",
        "GIT_COMMON_DIR",
    }
)


_NOT_FOR_CHILDREN = frozenset({"OPENROUTER_API_KEY"}) | GIT_REPO_VARS


def child_env() -> dict[str, str]:
    """The environment for a child process: the parent's, without the API key and without
    git's repository variables, so `--repo` alone picks the checkout.

    git, ripgrep, and a language server never need OPENROUTER_API_KEY.
    """
    return {key: value for key, value in os.environ.items() if key not in _NOT_FOR_CHILDREN}


def _stderr(result: subprocess.CompletedProcess) -> str:
    """git's error lines, joined into one line.

    git's advice lines are left out when it prints an error line: for another user's
    checkout, that advice is a command that turns off git's ownership check.
    """
    lines = [line.strip() for line in os.fsdecode(result.stderr).splitlines() if line.strip()]
    return "; ".join([line for line in lines if line.startswith(("fatal:", "error:"))] or lines)


def _git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    try:
        # A repo's own config can name a command that git runs when it reads the index
        # (core.fsmonitor). conv-map may read a folder it did not create, so it turns that off.
        # The empty value does that on every git version; git before 2.36 read `false` as a
        # program to run.
        return subprocess.run(
            ["git", "-c", "core.fsmonitor=", *args],
            cwd=cwd,
            env={**child_env(), "LC_ALL": "C"},  # English messages, which repo_root reads
            capture_output=True,
            timeout=GIT_TIMEOUT,
        )
    except FileNotFoundError:
        raise MapError("git is not installed; conv-map needs git to list a repo's files")
    except subprocess.TimeoutExpired:
        raise MapError(f"git {args[0]} did not finish in {GIT_TIMEOUT} seconds in {cwd}") from None


class NotARepo(MapError):
    """The folder is not inside a git repo. Serve adds a hint for this case only."""


def repo_root(path: str | os.PathLike) -> Path:
    """The git top level of `path`. Exit 2 when it is not inside a git repo."""
    # realpath, unlike Path.resolve, does not raise on a symlink loop; a message never names just "."
    folder = Path(os.path.realpath(os.path.expanduser(path)))
    if not folder.is_dir():
        raise MapError(f"not a folder: {folder}" if folder.exists() else f"no such folder: {folder}")
    result = _git(["rev-parse", "--show-toplevel"], folder)
    if result.returncode != 0:
        detail = _stderr(result)
        if "not a git repository" in detail or not detail:
            raise NotARepo(f"not a git repository: {folder}")
        # For example "detected dubious ownership", when another user owns the checkout.
        raise MapError(f"git cannot use {folder}: {detail}")
    root = Path(os.fsdecode(result.stdout.rstrip(b"\n")))
    home = os.path.expanduser("~")  # "~" itself when there is no home folder to find
    real_home, real_root = Path(os.path.realpath(home)), Path(os.path.realpath(root))
    if home != "~" and real_home.is_relative_to(real_root):
        # A stray `git init` in the home folder, or above it, makes every folder below it "inside a repo".
        where = "is your home folder" if real_home == real_root else "holds your home folder"
        raise MapError(
            f"{root} {where}, and conv-map does not index it, because it holds private "
            "files that no deny list can name; use --repo with a folder that is its own git repo"
        )
    return root


def list_files(root: Path) -> list[str]:
    """Tracked files, plus untracked files that the repo's ignore rules do not exclude."""
    result = _git(["ls-files", "-z", "--cached", "--others", "--exclude-standard"], root)
    if result.returncode != 0:
        raise MapError(f"git could not list the files in {root}: {_stderr(result)}")
    paths = sorted({os.fsdecode(raw) for raw in result.stdout.split(b"\0") if raw})
    # A tracked file deleted from the working tree is gone; lexists keeps a broken symlink.
    return [path for path in paths if os.path.lexists(root / path)]


def _config(root: Path, *args: str) -> str | None:
    """A git config value for `root`, or None when it is not set. Any other failure is an error."""
    result = _git(["config", *args], root)
    if result.returncode == 1:  # git's exit code for a key that is not set
        return None
    if result.returncode != 0:  # fail closed: an unanswered check is not a pass
        raise MapError(f"git could not read its config in {root}: {_stderr(result)}")
    return os.fsdecode(result.stdout.rstrip(b"\n"))


def excludes_file(root: Path) -> Path | None:
    """The global ignore file git reads for `root`, when it exists, or None.

    That is the file core.excludesFile names, from any config git reads (includes, the repo's own
    config, GIT_CONFIG_GLOBAL), or git's default when nothing names one. ripgrep makes its own
    pick, so exact search passes this one on instead.
    """
    named = _config(root, "--path", "--get", "core.excludesFile")
    if named is not None:
        path = root / named  # a relative path is relative to the repo
    else:  # git reads its default
        config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
        path = Path(config) / "git" / "ignore"
    try:
        return path if path.is_file() else None
    except OSError:  # a folder on the way cannot be searched, so git cannot read the file either
        return None


def ignore_case(root: Path) -> bool:
    """Whether git matches ignore rules without regard to letter case (core.ignoreCase, set on macOS)."""
    return _config(root, "--bool", "--get", "core.ignoreCase") == "true"


def tracked_name(root: Path, folder: str) -> str | None:
    """The name under which git tracks `folder` itself or files in it, or None: the repo committed them.

    A case-insensitive file system maps other names onto the folder, such as `.Conv-Map`. Unicode
    can do the same (a long s folds to s). git's `:(icase)` matches ASCII letters only, so the check folds
    each top-level name itself. It prefers the exact name when git tracks several.
    """
    # NOTE: names only, so the check follows no link from the repo. HFS+ also ignores
    # zero-width characters in names, and casefold does not model that; APFS does not.
    result = _git(["ls-files", "-z", "--cached"], root)
    if result.returncode != 0:  # fail closed: an unanswered check is not a pass
        raise MapError(f"git could not list the files in {root}: {_stderr(result)}")
    tops = {os.fsdecode(raw.split(b"/", 1)[0]) for raw in result.stdout.split(b"\0") if raw}
    names = sorted(top for top in tops if top.casefold() == folder.casefold())
    return folder if folder in names else next(iter(names), None)


def _glob_matches(pattern: str, path: str) -> bool:
    if pattern.startswith("**/"):  # the rest of the pattern, anchored, at every depth
        parts = path.split("/")
        return any(_glob_matches(pattern[3:], "/".join(parts[n:])) for n in range(len(parts)))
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
    lowered = path.casefold()  # `.ENV`, `firebaseCredentials.json`, and `ſecrets.yml` are secrets too
    for pattern, category in DENY:
        if _glob_matches(pattern, lowered):
            return pattern, category
    return None


def name_skip(path: str) -> str | None:
    """Why the index skips a file by its name alone, or None. Letter case does not matter."""
    name = os.path.basename(path).casefold()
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


# Search permission is enough for a folder on the way down, as for a path lookup: O_SEARCH on
# macOS, O_PATH on Linux. Without either, the folder opens read-only.
_FOLDER = getattr(os, "O_SEARCH", 0) or getattr(os, "O_PATH", 0)


def _open_inside(root: Path, path: str) -> int:
    """Open `path` below `root` for reading, one folder at a time, following no link.

    A folder or file that became a link after the listing fails to open, so the walk never
    reads outside the repo. O_NONBLOCK: opening a named pipe must not wait for a writer.
    """
    folder = os.open(root, _FOLDER | os.O_DIRECTORY)
    try:
        *parts, name = path.split("/")
        for part in parts:
            below = os.open(part, _FOLDER | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=folder)
            os.close(folder)
            folder = below
        return os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
    finally:
        os.close(folder)


def read_file(root: Path, path: str) -> Entry:
    """Read one listed file that no deny pattern matched. It follows no link."""
    parts = path.split("/")
    if ".." in parts or "" in parts:  # git lists a nested repo as `name/`
        return Entry(path, skip_reason="not a regular file")
    try:
        fd = _open_inside(root, path)
    except FileNotFoundError:
        return Entry(path, vanished=True)
    except OSError as error:
        if error.errno in (errno.ELOOP, errno.ENOTDIR):  # a link, or a folder turned into one
            return Entry(path, skip_reason="not a regular file")
        return Entry(path, skip_reason=f"unreadable ({type(error).__name__})")
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):  # a submodule's folder, or a named pipe
            return Entry(path, skip_reason="not a regular file")
        if info.st_size > MAX_FILE_BYTES:
            return Entry(path, skip_reason="too large")
        with os.fdopen(fd, "rb", closefd=False) as handle:
            data = handle.read(MAX_FILE_BYTES + 1)
    except OSError as error:
        return Entry(path, skip_reason=f"unreadable ({type(error).__name__})")
    finally:
        os.close(fd)
    if len(data) > MAX_FILE_BYTES:  # it grew after the size check
        return Entry(path, skip_reason="too large")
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
