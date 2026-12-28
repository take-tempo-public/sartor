"""The browser suite's server finishes its requests before its test ends (item 223's cause)."""

from __future__ import annotations

import socket
import threading
import time

import pytest
from flask import Flask

from tests.ux import serving


def _get_and_hang_up(base_url: str, entered: threading.Event) -> None:
    """Send a request, wait until the app is answering it, and leave without the answer."""
    host, port = base_url.removeprefix("http://").split(":")
    with socket.create_connection((host, int(port)), timeout=5) as client:
        client.sendall(b"GET /slow HTTP/1.0\r\n\r\n")
        assert entered.wait(timeout=5)


def test_the_server_waits_for_a_request_its_client_left() -> None:
    app = Flask(__name__)
    entered, finished = threading.Event(), threading.Event()

    @app.get("/slow")
    def slow() -> str:
        entered.set()
        time.sleep(1.5)  # longer than the half second `shutdown()` itself can take
        finished.set()
        return "done"

    with serving.serve_app(app) as base_url:
        _get_and_hang_up(base_url, entered)
        assert not finished.is_set()
    assert finished.is_set()


def test_the_wait_is_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(serving, "HANDLER_DRAIN_S", 0.2)
    app = Flask(__name__)
    entered, release = threading.Event(), threading.Event()

    @app.get("/slow")
    def slow() -> str:
        entered.set()
        release.wait(timeout=30)
        return "done"

    try:
        with serving.serve_app(app) as base_url:
            _get_and_hang_up(base_url, entered)
            began = time.monotonic()
        assert time.monotonic() - began < 10
    finally:
        release.set()
