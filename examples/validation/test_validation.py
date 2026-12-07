"""Synthetic loopback tests only; no cloud, financial data or source reuse."""

from contextlib import contextmanager, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import threading
import time
import unittest
from unittest.mock import patch
from urllib.error import URLError

from check_service import main, run_checks, validate_config
from mock_service import make_server


@contextmanager
def running(server):
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


class ValidationTests(unittest.TestCase):
    def test_healthy_requires_both_valid_responses(self):
        with running(make_server(0, "healthy")) as url:
            results = run_checks(url)
            self.assertEqual([(r.name, r.passed) for r in results], [("health", True), ("probe", True)])
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(["--url", url]), 0)
            self.assertIn("2/2 passed", out.getvalue())
            self.assertNotIn(url, out.getvalue())

    def test_health_success_does_not_hide_upstream_failure(self):
        with running(make_server(0, "upstream-error")) as url:
            results = run_checks(url)
            self.assertTrue(results[0].passed)
            self.assertEqual((results[1].passed, results[1].category), (False, "unexpected_status"))
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(["--url", url]), 1)
            self.assertIn("1/2 passed", out.getvalue())
            self.assertNotIn("unavailable", out.getvalue())

    def test_http_200_with_wrong_json_is_failure(self):
        with running(make_server(0, "invalid-response")) as url:
            self.assertEqual(run_checks(url)[1].category, "invalid_response")

    def test_malformed_and_oversized_responses_are_rejected(self):
        for body in [b"{invalid JSON", b" " * 4097]:
            with self.subTest(body_size=len(body)):
                class ResponseHandler(BaseHTTPRequestHandler):
                    def log_message(self, *args):
                        pass

                    def do_GET(self):
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)

                with running(ThreadingHTTPServer(("127.0.0.1", 0), ResponseHandler)) as url:
                    self.assertTrue(all(r.category == "invalid_response" for r in run_checks(url)))

    def test_redirect_is_not_followed(self):
        visited = []

        class RedirectHandler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                visited.append(self.path)
                self.send_response(302)
                self.send_header("Location", "/redirect-destination")
                self.send_header("Content-Length", "0")
                self.end_headers()

        with running(ThreadingHTTPServer(("127.0.0.1", 0), RedirectHandler)) as url:
            self.assertTrue(all(r.category == "unexpected_status" for r in run_checks(url)))
        self.assertEqual(visited, ["/health", "/probe"])

    def test_timeout_is_bounded_and_reported(self):
        class SlowHandler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                time.sleep(0.2)
                self.close_connection = True

        with running(ThreadingHTTPServer(("127.0.0.1", 0), SlowHandler)) as url:
            started = time.monotonic()
            results = run_checks(url, timeout=0.03)
            self.assertTrue(all(r.category == "timeout" for r in results))
            self.assertLess(time.monotonic() - started, 1.0)

    def test_refused_connection_reports_no_endpoint(self):
        # Inject this OS failure: unused-port behavior differs across platforms.
        refusal = URLError(ConnectionRefusedError("private failure detail"))
        with patch("urllib.request.OpenerDirector.open", side_effect=refusal):
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([]), 1)
        self.assertEqual(out.getvalue().count("connection_error"), 2)
        self.assertNotIn("private failure detail", out.getvalue())
        self.assertNotIn("http", out.getvalue())

    def test_invalid_configuration_fails_before_request_and_hides_input(self):
        invalid = [
            "http://user:secret@localhost", "http://localhost/?secret=value",
            "http://localhost/#secret", "http://localhost/health",
            "http://example.invalid", "file:///etc/passwd", "http://localhost:0",
            "http://localhost:99999", "http://localhost?", "http://localhost#",
            "http://localhost\n", "http://localhost\\unexpected",
        ]
        for url in invalid:
            with self.subTest(url=url):
                with redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(main(["--url", url]), 2)
                self.assertEqual(out.getvalue(), "configuration: FAIL (invalid_config)\n")
        for timeout in [0, -1, 11, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                validate_config("http://localhost", timeout)


if __name__ == "__main__":
    unittest.main()
