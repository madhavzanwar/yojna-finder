"""Pytest configuration: block all outbound network calls during tests."""
from __future__ import annotations

import socket
import urllib.request
import pytest


@pytest.fixture(autouse=True)
def _block_network(monkeypatch):
    orig_connect = socket.socket.connect

    def _deny_external(self, address):
        host = address[0] if isinstance(address, tuple) and address else ""
        if host in {"127.0.0.1", "::1", "localhost"}:
            return orig_connect(self, address)
        raise RuntimeError(f"Outbound network call blocked in pytest: {address}")

    monkeypatch.setattr(socket.socket, "connect", _deny_external)

    def _deny_http(*args, **kwargs):
        raise RuntimeError("Outbound HTTP call blocked in pytest!")

    monkeypatch.setattr(urllib.request, "urlopen", _deny_http)
    try:
        import httpx

        monkeypatch.setattr(httpx.Client, "request", _deny_http)
        monkeypatch.setattr(httpx.AsyncClient, "request", _deny_http)
    except ImportError:
        pass
    try:
        import requests

        monkeypatch.setattr(requests.Session, "request", _deny_http)
    except ImportError:
        pass
