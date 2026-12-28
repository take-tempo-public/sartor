"""The browser suite's server: a threaded one, whose exit waits for its own requests.

Item 223's teardown failure, observed in `docs/dev/diagnosis/run-d1-correctness/page228.md`: a
request the page sent goes on in its own thread after the page is closed. Once the `ux_app`
fixture had put the database path back, that thread tried to open the checkout's own database,
and the guard failed whichever test was running by then.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from flask import Flask
from werkzeug.serving import make_server

# In total, not for each request. A handler still running after it is left behind, as every
# handler was before: the wait narrows the hole and can never hang the suite.
HANDLER_DRAIN_S = 5.0


@contextmanager
def serve_app(app: Flask) -> Iterator[str]:
    """Serve `app` on 127.0.0.1:<ephemeral> in a daemon thread; yield its base URL.

    `threaded=True` is load-bearing: the personas-500 regression needs genuine concurrent
    first-select, matching production's threaded dev server. A single-threaded server would let
    that test pass trivially.
    """
    server = make_server("127.0.0.1", 0, app, threaded=True)
    handlers: list[threading.Thread] = []

    def _process_request(request: Any, client_address: Any) -> None:
        # What `socketserver.ThreadingMixIn` does with daemon threads, but keeping each one.
        handler = threading.Thread(
            target=server.process_request_thread,  # type: ignore[attr-defined]
            args=(request, client_address),
            daemon=True,
        )
        handlers.append(handler)
        handler.start()

    server.process_request = _process_request  # type: ignore[method-assign]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)
        deadline = time.monotonic() + HANDLER_DRAIN_S
        for handler in handlers:
            handler.join(timeout=max(0.0, deadline - time.monotonic()))
