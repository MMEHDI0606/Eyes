"""Serves dist/ with clean URLs, as Cloudflare Pages does. Usage: python static_server.py PORT"""
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DIST = Path(__file__).resolve().parents[1] / "dist"


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path: str) -> str:
        found = Path(super().translate_path(path))
        page = found.with_name(f"{found.name}.html")
        return str(page if not found.exists() and page.exists() else found)

    def log_message(self, *args) -> None:
        pass


class Server(ThreadingHTTPServer):
    # Four browsers load pages at once, and the default of 5 waiting connections refuses some.
    request_queue_size = 128


Server(("127.0.0.1", int(sys.argv[1])), partial(Handler, directory=str(DIST))).serve_forever()
