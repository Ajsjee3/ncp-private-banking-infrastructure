"""New portfolio demonstration; not the instructor app or an NCP test result."""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SCENARIOS = ("healthy", "upstream-error", "invalid-response")


def make_server(port=8765, scenario="healthy"):
    """Bind to loopback only; port 0 lets tests select an unused local port."""
    if scenario not in SCENARIOS:
        raise ValueError("invalid scenario")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass  # Do not echo request paths or client information.

        def do_GET(self):
            if self.path == "/health":
                status, payload = 200, {"status": "ok"}
            elif self.path == "/probe":
                if scenario == "upstream-error":
                    status, payload = 503, {"status": "unavailable"}
                elif scenario == "invalid-response":
                    status, payload = 200, {"status": "unexpected"}
                else:
                    status, payload = 200, {"status": "ok", "upstream": "ok"}
            else:
                status, payload = 404, {"status": "not_found"}
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--scenario", choices=SCENARIOS, default="healthy")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    with make_server(args.port, args.scenario) as server:
        print("Local demonstration running. Stop with Ctrl+C.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
