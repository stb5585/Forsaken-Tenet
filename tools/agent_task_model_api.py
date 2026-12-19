"""One credential-bearing, bounded OpenAI HTTP worker; never runs candidate code."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

ENDPOINT = "https://api.openai.com/v1/chat/completions"
MAX_HTTP_BYTES = 512 * 1024


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward the API authorization header to another endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main() -> int:
    """Read a supervisor-owned request; emit only the bounded provider response."""

    try:
        body = sys.stdin.buffer.read(MAX_HTTP_BYTES + 1)
        if len(body) > MAX_HTTP_BYTES:
            raise ValueError("Request exceeds byte cap")
        key = os.environ["OPENAI_API_KEY"]
        request = urllib.request.Request(
            ENDPOINT,
            data=body,
            headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
            method="POST",
        )
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        with opener.open(request, timeout=30) as response:
            raw = response.read(MAX_HTTP_BYTES + 1)
        if len(raw) > MAX_HTTP_BYTES or key.encode() in raw:
            raise ValueError("Oversized response or credential disclosure")
        sys.stdout.buffer.write(raw)
        return 0
    except urllib.error.HTTPError as exc:
        print(json.dumps({"error": f"Provider HTTP {exc.code}"}))
    except (OSError, ValueError, KeyError):
        # Exception messages and HTTP bodies may include sensitive request data.
        print(json.dumps({"error": "Provider transport failed or returned invalid data"}))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
