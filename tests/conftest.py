import email.message
import io
import json
import re
import shutil
import socket
import subprocess
import threading
import urllib.error
import zlib
from pathlib import Path

import pytest

from converse_map import embed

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


@pytest.fixture
def anyio_backend():
    """The MCP tests run on asyncio."""
    return "asyncio"


@pytest.fixture(autouse=True)
def own_git_config(monkeypatch, tmp_path_factory):
    """Every test gets an empty home folder and no system git config, so this machine's global
    ignore file or settings cannot change what git or ripgrep sees."""
    monkeypatch.setenv("HOME", str(tmp_path_factory.mktemp("home")))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    monkeypatch.delenv("GIT_CONFIG_GLOBAL", raising=False)


@pytest.fixture(autouse=True)
def no_key_no_network(monkeypatch):
    """Every test runs with no API key, no socket connects, and no name lookups."""
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    def blocked(*args, **kwargs):
        raise NetworkBlocked("network access is blocked in tests")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)


class FakeResponse:
    """What `urlopen` returns: a body to read, used as a context manager."""

    def __init__(self, reply):
        self.status = 200
        self._body = io.BytesIO(reply if isinstance(reply, bytes) else json.dumps(reply).encode())

    def read(self, *size):
        return self._body.read(*size)

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


class FakeOpenRouter:
    """A fake OpenRouter embeddings endpoint, in place of `embed.urlopen`.

    Each word, lower-cased, lands in one of 64 numbers, so texts that share words get similar
    vectors. `synonyms` sends a word to another word's number. `on[n]` scripts request n,
    counted from 1, and `every` scripts the rest: a function that takes the reply and returns
    the reply to send, or raises. With `hold` set to an event, the next request sets `held`
    and waits for `hold`, so a test can overlap a second call.
    """

    def __init__(self):
        self.requests: list[dict] = []
        self.urls: list[str] = []
        self.timeouts: list[float] = []
        self.sleeps: list[float] = []
        self.synonyms: dict[str, str] = {}
        self.on: dict = {}
        self.every = None
        self.hold: threading.Event | None = None  # when set, the next request waits until the event is set
        self.held = threading.Event()

    def __call__(self, request, timeout=None):
        gate = self.hold
        if gate is not None:  # one request waits, so a test can overlap a second call
            self.hold = None
            self.held.set()
            if not gate.wait(30):
                raise TimeoutError("the test did not release the held embedding request")
        body = json.loads(request.data)
        self.requests.append(body)
        self.urls.append(request.full_url)
        self.timeouts.append(timeout)
        count = len(body["input"])
        reply = {
            "data": [{"object": "embedding", "index": n, "embedding": self.vector(text)} for n, text in enumerate(body["input"])],
            "model": body["model"],
            "usage": {"prompt_tokens": 10 * count, "total_tokens": 10 * count, "cost": 1e-6 * count},
        }
        action = self.on.get(len(self.requests), self.every)
        return FakeResponse(action(reply) if action else reply)

    def vector(self, text: str) -> list[float]:
        for prefix in (embed.DOCUMENT_PREFIX, embed.QUERY_PREFIX):
            text = text.removeprefix(prefix)
        vector = [0.0] * 64
        vector[0] = 0.1  # never all zeros
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            word = self.synonyms.get(word, word)
            vector[1 + zlib.crc32(word.encode()) % 63] += 1.0
        return vector


def failing(make):
    """A scripted answer that raises a fresh error each time it is asked."""

    def action(reply):
        raise make()

    return action


def http_error(status: int, message: str = "", retry_after: str | None = None) -> urllib.error.HTTPError:
    """An HTTP error as urllib raises it, with OpenRouter's error body."""
    headers = email.message.Message()
    if retry_after is not None:
        headers["Retry-After"] = retry_after
    body = json.dumps({"error": {"code": status, "message": message}}).encode()
    return urllib.error.HTTPError(embed.URL, status, "error", headers, io.BytesIO(body))


@pytest.fixture
def fake_openrouter(monkeypatch):
    """A dummy key, and a fake OpenRouter in place of the embed module's one network call."""
    fake = FakeOpenRouter()
    monkeypatch.setenv(embed.KEY, "test-key-not-real")
    monkeypatch.setattr(embed, "urlopen", fake)
    monkeypatch.setattr(embed, "sleep", fake.sleeps.append)
    return fake
