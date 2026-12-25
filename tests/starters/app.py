"""The running app, as far as a starter can tell: `/healthz` on the published port.

    python -m tests.starters.app <state folder> <port> [silent]

`engine.py` starts it for `run`. It ends when the engine removes the `serving` file, when the state
folder goes, or after `SERVE_FOR_S`, so a test that fails halfway leaves nothing behind for long.
`silent` answers 503. It is its own file because `http.server` takes longer to import than all the
rest of an engine call.
"""

from __future__ import annotations

import socketserver
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

SERVE_FOR_S = 300


class Server(HTTPServer):
    def server_bind(self) -> None:
        """Without `HTTPServer`'s search for this computer's name, which can take seconds on a Mac."""
        socketserver.TCPServer.server_bind(self)


def serve(folder: Path, port: int, *, silent: bool) -> None:
    """Answer until the `serving` file is gone."""

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            ok = self.path == "/healthz" and not silent
            body = b'{"app":"sartor","version":"stand-in"}' if ok else b"{}"
            self.send_response(200 if ok else 503)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            """Say nothing: nobody reads this process's output."""

    server = Server(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
    until = time.monotonic() + SERVE_FOR_S
    while (folder / "serving").exists() and time.monotonic() < until:
        time.sleep(0.05)
    server.shutdown()
    server.server_close()


if __name__ == "__main__":
    serve(Path(sys.argv[1]), int(sys.argv[2]), silent="silent" in sys.argv)
