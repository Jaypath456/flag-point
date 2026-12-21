"""Local web page for Flagpoint. Standard library only, bound to 127.0.0.1.

Start from flagpoint/ with `uv run python -m ui.server`. The server never opens .env.
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from flagpoint.errors import PathViolation
from flagpoint.paths import REPO_ROOT, safe_join
from ui import api, jobs, projects

HOST = "127.0.0.1"
DEFAULT_PORT = 8770
MAX_BODY = 8192
STATIC_DIR = Path(__file__).resolve().parent / "static"
CONTENT_TYPES = {".html": "text/html", ".css": "text/css", ".js": "text/javascript"}
CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
       "connect-src 'self'; frame-ancestors 'none'")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64  # the page asks for all its files at once

    def __init__(self, port: int = DEFAULT_PORT, root: Path = REPO_ROOT,
                 runner: jobs.Runner | None = None) -> None:
        super().__init__((HOST, port), Handler)
        self.root = root
        self.projects_dir, self.logs_dir = root / "projects", root / "logs"
        self.results_dir = root / "evaluation" / "results"
        self.runner = runner or jobs.Runner(root, self.logs_dir)


class Handler(BaseHTTPRequestHandler):
    server: Server
    server_version = "flagpoint-ui"
    sys_version = ""

    def log_message(self, *args) -> None:  # polling twice a second would flood the terminal
        pass

    def _local(self) -> bool:
        """Refuses a page on another host name that points at this address."""
        port = self.server.server_address[1]
        hosts = (f"127.0.0.1:{port}", f"localhost:{port}")
        origin = self.headers.get("Origin")
        return (self.headers.get("Host") in hosts
                and (origin is None or origin in tuple(f"http://{h}" for h in hosts)))

    def _send(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", CSP)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload: object, status: int = 200) -> None:
        self._send(status, "application/json", json.dumps(payload, ensure_ascii=False).encode())

    def _handle(self, route) -> None:
        try:
            if not self._local():
                return self._json({"error": "this page is local only"}, 403)
            route(urlparse(self.path))
        except (BrokenPipeError, ConnectionResetError):
            pass
        except PathViolation:
            self._json({"error": "that path is not allowed"}, 403)
        except (api.NotFound, FileNotFoundError):
            self._json({"error": "not found"}, 404)
        except jobs.BadRequest as error:
            self._json({"error": str(error)}, 400)
        except jobs.Busy as error:
            self._json({"error": str(error)}, 409)
        except Exception as error:  # the page shows the kind of failure, never file contents
            self._json({"error": f"server error: {type(error).__name__}"}, 500)

    def do_GET(self) -> None:  # noqa: N802
        self._handle(self._get)

    def do_POST(self) -> None:  # noqa: N802
        self._handle(self._post)

    def _get(self, url) -> None:
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/" or url.path.startswith("/static/"):
            return self._static(url.path.removeprefix("/static/").lstrip("/") or "index.html")
        if url.path not in api.ROUTES:
            raise api.NotFound
        self._json(api.ROUTES[url.path](self.server, query))

    def _post(self, url) -> None:
        if url.path != "/api/runs":
            raise api.NotFound
        # A form on another page cannot send this type without the browser asking first.
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            raise jobs.BadRequest("expected application/json")
        length = self.headers.get("Content-Length", "")
        if not length.isdigit() or not 0 < int(length) <= MAX_BODY:
            raise jobs.BadRequest("bad request body")
        try:
            body = json.loads(self.rfile.read(int(length)))
        except ValueError:
            raise jobs.BadRequest("body is not JSON") from None
        request = jobs.parse_request(body, set(projects.manifest(self.server.projects_dir)))
        self._json(self.server.runner.start(request), 202)

    def _static(self, name: str) -> None:
        path = safe_join(STATIC_DIR, name)
        if not path.is_file() or path.suffix not in CONTENT_TYPES:
            raise api.NotFound
        self._send(200, CONTENT_TYPES[path.suffix], path.read_bytes())


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Local web page for Flagpoint")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    server = Server(parser.parse_args(argv).port)
    print(f"Flagpoint UI on http://{HOST}:{server.server_address[1]}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.runner.stop()
        server.server_close()


if __name__ == "__main__":
    main()
