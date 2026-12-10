"""Loopback-only portfolio demo. Run: python server.py"""

import argparse
import hashlib
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from contracts import EXAMPLES
from data_model import DB_PATH, PUBLIC_SCHEMA, create_database
from engine import analyze

ROOT = Path(__file__).resolve().parent


class Handler(BaseHTTPRequestHandler):
    server_version = "QueryGuard/1.0"

    def send(self, status, data, kind="application/json; charset=utf-8"):
        body = (
            json.dumps(data, ensure_ascii=False).encode()
            if isinstance(data, (dict, list))
            else data
        )
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        policy = "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        if urlsplit(self.path).path == "/portfolio-demo" or urlsplit(self.path).path.startswith(
            ("/project-", "/case-study-")
        ):
            policy = "default-src 'none'; style-src 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; script-src 'unsafe-inline' 'unsafe-eval' https://cdn.jsdelivr.net; img-src data:; base-uri 'none'"
        self.send_header("Content-Security-Policy", policy)
        self.end_headers()
        self.wfile.write(body)

    def valid_host(self):
        return self.headers.get("Host") in {
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        }

    def do_GET(self):
        if not self.valid_host():
            return self.send(403, {"error": "Loopback Host required."})
        path = urlsplit(self.path).path
        if path == "/api/meta":
            return self.send(
                200,
                {
                    "name": "QueryGuard",
                    "examples": EXAMPLES,
                    "schema": PUBLIC_SCHEMA,
                    "model_configured": bool(os.getenv("QUERYGUARD_MODEL")),
                    "model": os.getenv("QUERYGUARD_MODEL", ""),
                    "dataset": "2,400 synthetic shipments · 2025 bookings · seed 20261103",
                    "dataset_sha256": hashlib.sha256(DB_PATH.read_bytes()).hexdigest(),
                },
            )
        if path == "/api/evaluation":
            report = ROOT / "reports" / "evaluation.json"
            return self.send(
                200, json.loads(report.read_text()) if report.exists() else {"status": "not_run"}
            )
        files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
        }
        if path not in files:
            return self.send(404, {"error": "Not found."})
        filename, kind = files[path]
        self.send(200, (ROOT / "web" / filename).read_bytes(), kind)

    def do_POST(self):
        if not self.valid_host():
            return self.send(403, {"error": "Loopback Host required."})
        origin = self.headers.get("Origin")
        if origin and origin not in {
            f"http://127.0.0.1:{self.server.server_port}",
            f"http://localhost:{self.server.server_port}",
        }:
            return self.send(403, {"error": "Cross-origin requests are not permitted."})
        if self.path != "/api/query":
            return self.send(404, {"error": "Not found."})
        if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.send(415, {"error": "Use application/json."})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 16000:
                return self.send(413, {"error": "Request size is invalid."})
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("Request must be an object.")
            candidate = data.get("candidate_sql")
            if candidate is not None and not isinstance(candidate, str):
                raise ValueError("Candidate SQL must be text.")
            result = analyze(DB_PATH, data.get("question"), data.get("mode", "baseline"), candidate)
            self.send(200, result)
        except (ValueError, TypeError, UnicodeError) as exc:
            self.send(400, {"error": str(exc)})
        except Exception:
            self.send(500, {"error": "Internal error. See local console for diagnostics."})
            raise

    def log_message(self, fmt, *args):
        # Request paths only; do not log question text or model output.
        super().log_message(fmt, *args)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    create_database()
    app = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    app.daemon_threads = True
    print(f"QueryGuard ready at http://127.0.0.1:{args.port}", flush=True)
    print(
        "Synthetic data only. Baseline mode is deterministic; local-model mode requires Ollama.",
        flush=True,
    )
    try:
        app.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.server_close()
