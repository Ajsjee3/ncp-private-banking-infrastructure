"""New local validation demonstration; never evidence of a live NCP test."""

import argparse
from dataclasses import dataclass
import http.client
import json
import math
import socket
import ssl
from urllib import error, parse, request

MAX_BODY_BYTES = 4096


@dataclass(frozen=True)
class Result:
    name: str
    passed: bool
    category: str


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_config(url, timeout):
    """Accept a loopback origin only. Never accept auth, query or fragment."""
    if not math.isfinite(timeout) or not 0 < timeout <= 10:
        raise ValueError("invalid timeout")
    if any(character.isspace() or ord(character) < 32 for character in url):
        raise ValueError("invalid URL")
    parts = parse.urlsplit(url)
    if (parts.scheme not in ("http", "https")
            or parts.hostname not in ("localhost", "127.0.0.1", "::1")
            or parts.username is not None or parts.password is not None
            or parts.path not in ("", "/") or parts.query or parts.fragment
            or "?" in url or "#" in url or "\\" in url):
        raise ValueError("invalid origin")
    port = parts.port  # Also rejects malformed or out-of-range ports.
    if port is not None and not 1 <= port <= 65535:
        raise ValueError("invalid port")
    return parse.urlunsplit((parts.scheme, parts.netloc, "", "", ""))


def _connection_category(reason):
    if isinstance(reason, (TimeoutError, socket.timeout)):
        return "timeout"
    if isinstance(reason, ssl.SSLError):
        return "tls_error"
    return "connection_error"


def check_endpoint(opener, origin, name, expected, timeout):
    req = request.Request(origin + "/" + name, headers={"Accept": "application/json"}, method="GET")
    try:
        with opener.open(req, timeout=timeout) as response:
            if response.status != 200:
                return Result(name, False, "unexpected_status")
            if response.headers.get_content_type() != "application/json":
                return Result(name, False, "invalid_response")
            body = response.read(MAX_BODY_BYTES + 1)
            if len(body) > MAX_BODY_BYTES:
                return Result(name, False, "invalid_response")
            payload = json.loads(body.decode("utf-8"))
            passed = payload == expected
            return Result(name, passed, "ok" if passed else "invalid_response")
    except error.HTTPError as exc:
        exc.close()
        return Result(name, False, "unexpected_status")
    except error.URLError as exc:
        return Result(name, False, _connection_category(exc.reason))
    except (TimeoutError, socket.timeout):
        return Result(name, False, "timeout")
    except (UnicodeError, ValueError, http.client.HTTPException):
        return Result(name, False, "invalid_response")
    except OSError as exc:
        return Result(name, False, _connection_category(exc))


def run_checks(url, timeout=2.0):
    origin = validate_config(url, timeout)
    # Ignore proxy environment variables; redirects are never followed.
    opener = request.build_opener(request.ProxyHandler({}), NoRedirect())
    expectations = {"health": {"status": "ok"}, "probe": {"status": "ok", "upstream": "ok"}}
    return [check_endpoint(opener, origin, name, expected, timeout)
            for name, expected in expectations.items()]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8765")
    parser.add_argument("--timeout", type=float, default=2.0)
    args = parser.parse_args(argv)
    try:
        results = run_checks(args.url, args.timeout)
    except (ValueError, TypeError):
        print("configuration: FAIL (invalid_config)")
        return 2
    for result in results:
        print(f"{result.name}: {'PASS' if result.passed else 'FAIL'} ({result.category})")
    passed = sum(result.passed for result in results)
    print(f"Summary: {passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
