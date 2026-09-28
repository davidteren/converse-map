import socket

import pytest


class NetworkBlocked(RuntimeError):
    """Raised when a test reaches for the network."""


@pytest.fixture(autouse=True)
def no_key_no_network(monkeypatch):
    """Every test runs with no API key, no socket connects, and no name lookups."""
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    def blocked(*args, **kwargs):
        raise NetworkBlocked("network access is blocked in tests")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
