"""Keep the local server local.

Vial listens on 127.0.0.1, but a web page open in the same browser can still
send requests to it. Two checks stop that:

- DNS rebinding: a malicious site can point its own domain at 127.0.0.1 and
  then read responses as if same-origin. Its requests still carry its domain
  in the Host header, so only requests addressed to a local name are served.
- Cross-site writes: any site can submit a form to 127.0.0.1. Browsers mark
  such requests with an Origin header (and Sec-Fetch-Site), so requests that
  change data are refused unless they come from Vial's own pages.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse

LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def hostname(value: str) -> str:
    """'localhost:8750' -> 'localhost', '[::1]:8750' -> '::1'."""
    return (urlsplit(f"//{value}").hostname or "").lower()


def install(app: FastAPI, extra_hosts: frozenset[str] = frozenset()) -> None:
    allowed = LOCAL_HOSTS | {h.lower() for h in extra_hosts if h and h not in ("0.0.0.0", "::")}

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        if hostname(request.headers.get("host", "")) not in allowed:
            return PlainTextResponse(
                "Vial only answers requests addressed to this computer.", status_code=400
            )
        if request.method not in SAFE_METHODS:
            origin = request.headers.get("origin")
            cross_site = request.headers.get("sec-fetch-site") == "cross-site"
            if cross_site or (origin and hostname(urlsplit(origin).netloc) not in allowed):
                return PlainTextResponse("Requests from other websites are not allowed.", status_code=403)
        return await call_next(request)
