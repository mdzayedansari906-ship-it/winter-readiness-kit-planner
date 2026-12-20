#!/usr/bin/env python3
"""Local development server: same engine as the Lambda, no AWS needed.

    python3 local_server.py            # http://127.0.0.1:8000
    python3 local_server.py --port 9000

Serves the static frontend from ../frontend and the API on /api/plan and
/api/health. This is the fastest way to check the whole app before deploying.
"""

import argparse
import json
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(HERE), "frontend")
sys.path.insert(0, HERE)

from planner.engine import build_plan  # noqa: E402

MAX_BODY_BYTES = 16 * 1024


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=FRONTEND_DIR, **kwargs)

    def _json(self, status, body):
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/health":
            self._json(200, {"status": "ok", "service": "winter-readiness-kit-planner", "mode": "local"})
            return
        super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0] != "/api/plan":
            self._json(404, {"status": "not_found", "message": "Use GET /api/health or POST /api/plan."})
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY_BYTES:
            self._json(413, {"status": "invalid_input", "errors": [{"field": "body", "message": "Body too large."}]})
            return
        raw = self.rfile.read(length) if length else b""
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except ValueError:
            self._json(400, {"status": "invalid_input", "errors": [{"field": "body", "message": "Body is not valid JSON."}]})
            return
        result = build_plan(payload)
        self._json(400 if result.get("status") == "invalid_input" else 200, result)

    def log_message(self, fmt, *args):
        sys.stderr.write("[local] %s - %s\n" % (self.address_string(), fmt % args))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print("Winter Readiness Kit Planner running at http://%s:%d" % (args.host, args.port))
    print("Frontend: /   API: POST /api/plan   Health: GET /api/health")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
