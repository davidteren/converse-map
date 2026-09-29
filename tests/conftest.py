import shutil
import socket
import subprocess
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
FAKE_SECRET = "cg-fake-secret-7f3a"
SECRET_FILES = (".env", ".envrc", "config/master.key", "config/database.yml")
OUTSIDE_MARKER = "cg-outside-marker"


class NetworkBlocked(RuntimeError):
    """Raised when a test reaches for the network."""


def spans(chunks) -> list[tuple[int, int]]:
    return [(c.start_line, c.end_line) for c in chunks]


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def make_repo(tmp_path: Path) -> Path:
    """Copy the shared fixture repo, add the run-time files, and make it a git repo.

    Secret-shaped files are written here at test time, so this project's own git never
    holds one (AGENTS.md hard rule 5). The temporary repo stages them on purpose, because
    the deny list must hold for tracked files too. No test commits in that repo.
    """
    repo = tmp_path / "repo"
    shutil.copytree(FIXTURES / "sample_repo", repo)
    for name in SECRET_FILES:
        target = repo / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"TOKEN={FAKE_SECRET}\n")
    images = repo / "app/assets/images"
    images.mkdir(parents=True)
    (images / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + bytes(64))
    (repo / "docs/legacy_latin1.txt").write_bytes("Caf\xe9 menu\n".encode("latin-1"))
    outside = tmp_path / "outside.rb"
    outside.write_text(f'OUTSIDE = "{OUTSIDE_MARKER}"\n')
    (repo / "app/models/outside_link.rb").symlink_to(outside)
    (repo / ".gitignore").write_text("ignored_dir/\n")
    (repo / "ignored_dir").mkdir()
    (repo / "ignored_dir/x.rb").write_text("IGNORED = true\n")
    git(repo, "-c", "init.defaultBranch=main", "init", "-q")
    git(repo, "add", "-A")
    return repo


@pytest.fixture
def sample_repo(tmp_path) -> Path:
    return make_repo(tmp_path)


@pytest.fixture(autouse=True)
def no_key_no_network(monkeypatch):
    """Every test runs with no API key, no socket connects, and no name lookups."""
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    def blocked(*args, **kwargs):
        raise NetworkBlocked("network access is blocked in tests")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
