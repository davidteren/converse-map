import importlib.util
from pathlib import Path

import pytest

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
