"""Security headers and bounded in-memory rate-limiting middleware."""

import time
from collections import OrderedDict, deque
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

_MAX_API_BODY_BYTES = 16_384

_CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "font-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'; "
    "form-action 'self'"
)


class SlidingWindowRateLimiter:
    """Bounded per-IP sliding-window rate limiter."""

    def __init__(self, max_requests: int, window_seconds: int, max_clients: int = 2048) -> None:
        """Initialize rate limiter thresholds and client table cap."""
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._max_clients = max_clients
        self._buckets: OrderedDict[str, deque[float]] = OrderedDict()

    def is_allowed(self, client_key: str) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds) for a client identifier."""
        now = time.monotonic()
        cutoff = now - self._window_seconds
        bucket = self._buckets.get(client_key)
        if bucket is None:
            bucket = deque()
            self._buckets[client_key] = bucket
        else:
            self._buckets.move_to_end(client_key)

        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        while len(self._buckets) > self._max_clients:
            self._buckets.popitem(last=False)

        if len(bucket) >= self._max_requests:
            retry_after = max(1, int(self._window_seconds - (now - bucket[0])) + 1)
            return False, retry_after

        bucket.append(now)
        return True, 0


def _client_ip(request: Request) -> str:
    """Extract client IP safely without trusting arbitrary multi-hop spoofing."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first_hop = forwarded.split(",")[0].strip()
        if first_hop:
            return first_hop[:64]
    if request.client and request.client.host:
        return request.client.host[:64]
    return "unknown"


class SecurityAndRateLimitMiddleware(BaseHTTPMiddleware):
    """Apply strict security headers globally and rate limiting on /api/ routes."""

    def __init__(self, app: ASGIApp, limiter: SlidingWindowRateLimiter) -> None:
        """Attach middleware with configured rate limiter."""
        super().__init__(app)
        self._limiter = limiter

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Enforce body cap, rate limit on API routes, and security headers."""
        is_api = request.url.path.startswith("/api/")
        if is_api:
            content_length = request.headers.get("content-length")
            too_large = (
                content_length is not None
                and content_length.isdigit()
                and int(content_length) > _MAX_API_BODY_BYTES
            )
            if too_large:
                return self._apply_headers(
                    JSONResponse(status_code=413, content={"detail": "Request payload too large."}),
                    is_api=True,
                )
            allowed, retry_after = self._limiter.is_allowed(_client_ip(request))
            if not allowed:
                response: Response = JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please wait a moment and try again."},
                    headers={"Retry-After": str(retry_after)},
                )
                return self._apply_headers(response, is_api=True)

        response = await call_next(request)
        return self._apply_headers(response, is_api=is_api)

    @staticmethod
    def _apply_headers(response: Response, is_api: bool) -> Response:
        """Attach defense-in-depth HTTP security headers."""
        response.headers["Content-Security-Policy"] = _CSP_POLICY
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(self), microphone=(), camera=()"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        if is_api:
            response.headers["Cache-Control"] = "no-store"
        return response
