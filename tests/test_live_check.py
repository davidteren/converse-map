import http.client
import importlib.util
import io
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from conftest import FakeResponse

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/openrouter_live_check.py"


def live_check():
    """The manual live check as a module. Its one network call is replaced in each test."""
    spec = importlib.util.spec_from_file_location("openrouter_live_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_live_check_fails_when_openrouter_refuses_no_collection_routing(monkeypatch, capsys):
    live = live_check()
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")

    def call(key, body):
        if "provider" in body:
            return 404, {"error": {"message": "No endpoints found matching your data policy"}}
        vectors = [{"index": n, "embedding": [1.0, float(n)]} for n in range(len(body["input"]))]
        return 200, {"data": vectors, "usage": {"total_tokens": 20, "cost": 1e-6}}

    monkeypatch.setattr(live, "call", call)
    assert live.main() == 1
    assert "refused, HTTP 404: No endpoints found matching your data policy" in capsys.readouterr().out


def test_the_live_check_refuses_a_key_that_a_header_cannot_carry(monkeypatch, capsys):
    live = live_check()
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-sentinel-2222\n")
    monkeypatch.setattr(live, "call", lambda key, body: pytest.fail("no request may go out"))
    assert live.main() == 2
    captured = capsys.readouterr()
    assert "sentinel" not in captured.out + captured.err and "OPENROUTER_API_KEY" in captured.err


def replies(duplicate=False):
    """A fake of the live check's one network call: every request works."""

    def call(key, body):
        count = len(body["input"])
        indexes = [0] * count if duplicate else list(range(count))
        data = [{"index": index, "embedding": [1.0, float(n + 1)]} for n, index in enumerate(indexes)]
        return 200, {"data": data, "usage": {"total_tokens": 20, "cost": 1e-6}}

    return call


def test_the_live_check_passes_when_every_call_works(monkeypatch, capsys):
    live = live_check()
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    monkeypatch.setattr(live, "call", replies())
    assert live.main() == 0


def test_the_live_check_fails_on_a_reply_that_the_client_rejects(monkeypatch, capsys):
    live = live_check()
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    monkeypatch.setattr(live, "call", replies(duplicate=True))
    assert live.main() == 1
    assert "index values are not 0 to 1" in capsys.readouterr().out


def test_the_live_check_reports_no_answer_without_a_traceback(monkeypatch, capsys):
    live = live_check()
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")

    def unreachable(request, timeout=None):
        raise urllib.error.URLError(ConnectionRefusedError(61, "Connection refused"))

    monkeypatch.setattr(urllib.request, "urlopen", unreachable)
    assert live.main() == 1
    assert "1. prefixed texts: no answer: " in capsys.readouterr().out


def test_the_live_check_hides_a_key_that_an_error_echoes(monkeypatch, capsys):
    live = live_check()
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-sentinel-7777")
    monkeypatch.setattr(live, "call", lambda key, body: (401, {"error": {"message": f"no such key {key}"}}))
    assert live.main() == 1
    out = capsys.readouterr().out
    assert "[redacted]" in out and "sk-or-sentinel-7777" not in out


def test_the_live_check_never_forwards_the_key_to_a_redirect(monkeypatch):
    live = live_check()
    sent = []
    monkeypatch.setattr(urllib.request, "urlopen", lambda request, timeout=None: sent.append(request) or FakeResponse({"data": []}))
    assert live.call("test-key-not-real", {"input": []}) == (200, {"data": []})
    [request] = sent
    assert request.unredirected_hdrs["Authorization"] == "Bearer test-key-not-real"
    assert "Authorization" not in request.headers  # urllib copies these headers onto a redirect


class Answer:
    """What `urlopen` returns for a 200: a body to read, used as a context manager."""

    def __init__(self, body: bytes):
        self.status, self._body = 200, io.BytesIO(body)

    def read(self):
        return self._body.read()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


def test_the_live_check_keeps_the_status_of_a_body_that_is_not_json(monkeypatch):
    live = live_check()
    monkeypatch.setattr(urllib.request, "urlopen", lambda request, timeout=None: Answer(b"<html>busy</html>"))
    assert live.call("test-key-not-real", {"input": []}) == (200, {"error": {"message": "a body that is not JSON"}})


def test_the_live_check_reads_an_error_that_is_plain_text(monkeypatch, capsys):
    live = live_check()
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key-not-real")
    monkeypatch.setattr(live, "call", lambda key, body: (401, {"error": "Unauthorized"}))
    assert live.main() == 1
    assert "1. prefixed texts: HTTP 401: Unauthorized" in capsys.readouterr().out


def test_the_live_check_survives_an_error_body_that_is_cut_off(monkeypatch):
    live = live_check()

    class CutOff(io.BytesIO):
        def read(self, *size):
            raise http.client.IncompleteRead(b"{")

    def refused(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, 503, "busy", {}, CutOff())

    monkeypatch.setattr(urllib.request, "urlopen", refused)
    assert live.call("test-key-not-real", {"input": []}) == (503, {"error": {"message": "a body that is not JSON"}})
