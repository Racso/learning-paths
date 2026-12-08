"""Rate limits per client IP, in two tiers (D19).

Every request draws from a generous general bucket; requests that can reach an AI provider
also draw from a strict one. Buckets refill continuously (token bucket): `burst` is how many
requests fit at once, `per_minute` the sustained rate. State lives in memory.
"""

import math
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from html import escape

from starlette.types import ASGIApp, Receive, Scope, Send

AI_ROUTES = (
    re.compile(r"^/path/start$"),
    re.compile(r"^/learn/\d+/\d+/exercise/\d+/answer$"),
    re.compile(r"^/me/goal/suggest$"),
    re.compile(r"^/me/cv$"),
    re.compile(r"^/api/transcribe$"),
)
"""POST routes that call a model. Everything else is the general tier only."""


@dataclass(frozen=True, slots=True)
class Limit:
    burst: int
    per_minute: float


@dataclass(slots=True)
class Buckets:
    """One token bucket per key, all with the same limit."""

    limit: Limit
    clock: Callable[[], float] = time.monotonic
    state: dict[str, tuple[float, float]] = field(default_factory=dict)

    def take(self, key: str) -> float:
        """0 if the request may pass, else the seconds until it would."""
        now = self.clock()
        tokens, then = self.state.get(key, (float(self.limit.burst), now))
        rate = self.limit.per_minute / 60
        tokens = min(float(self.limit.burst), tokens + (now - then) * rate)
        if tokens >= 1:
            self.state[key] = (tokens - 1, now)
            return 0.0
        self.state[key] = (tokens, now)
        return (1 - tokens) / rate if rate else math.inf


def client_ip(scope: Scope, proxy_hops: int) -> str:
    """The client's address.

    With no proxy in front, the peer. Behind `proxy_hops` proxies, each one appends the
    address it received from to X-Forwarded-For, so the client is the entry the outermost
    proxy wrote: `proxy_hops` places from the right. Anything left of it is client-supplied.
    """
    client = scope.get("client")
    peer = str(client[0]) if client else "unknown"
    if proxy_hops < 1:
        return peer
    for name, value in scope.get("headers", []):
        if name == b"x-forwarded-for":
            hops = [str(part).strip() for part in value.decode("latin-1").split(",")]
            return hops[-proxy_hops] if len(hops) >= proxy_hops else hops[0]
    return peer


class RateLimit:
    def __init__(self, app: ASGIApp, general: Buckets, ai: Buckets, proxy_hops: int = 0) -> None:
        self.app = app
        self.proxy_hops = proxy_hops
        self.general = general
        self.ai = ai

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"].startswith("/static/"):
            await self.app(scope, receive, send)
            return
        ip = client_ip(scope, self.proxy_hops)
        wait = self.general.take(ip)
        if (
            not wait
            and scope["method"] == "POST"
            and any(r.match(scope["path"]) for r in AI_ROUTES)
        ):
            wait = self.ai.take(ip)
        if wait:
            await _too_many(scope, send, math.ceil(wait))
            return
        await self.app(scope, receive, send)


async def _too_many(scope: Scope, send: Send, seconds: int) -> None:
    htmx = any(name == b"hx-request" for name, _ in scope.get("headers", []))
    message = f"Too many requests. Try again in {seconds} s."
    if htmx:
        # HTMX does not swap error responses, so the notice goes out as a normal fragment.
        body = f'<div class="lp-notice lp-pop" role="status"><p>{escape(message)}</p></div>'
        status, kind = 200, b"text/html; charset=utf-8"
    else:
        body, status, kind = message, 429, b"text/plain; charset=utf-8"
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [(b"content-type", kind), (b"retry-after", str(seconds).encode())],
        }
    )
    await send({"type": "http.response.body", "body": body.encode()})
