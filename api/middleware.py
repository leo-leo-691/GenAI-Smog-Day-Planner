"""Security headers, streaming request body cap, and bounded rate-limiting middleware."""

import time
from collections import OrderedDict, deque
from collections.abc import Awaitable, Callable, Iterable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

_MAX_API_BODY_BYTES = 16_384
_HTTP_413_TOO_LARGE = 413
_HTTP_429_RATE_LIMITED = 429
_CLIENT_IP_MAX_LEN = 64
_DEFAULT_MAX_CLIENTS = 2048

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


class _BodyTooLargeError(Exception):
    """Internal signal raised when streamed request bytes exceed the cap."""


class SlidingWindowRateLimiter:
    """Bounded per-IP sliding-window rate limiter."""

    def __init__(
        self,
        max_requests: int,
        window_seconds: int,
        max_clients: int = _DEFAULT_MAX_CLIENTS,
    ) -> None:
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


def _extract_forwarded_ip(request: Request, trusted_proxy_count: int) -> str | None:
    """Select the real client IP from right-side trusted proxy hops when configured."""
    if trusted_proxy_count <= 0:
        return None
    forwarded = request.headers.get("x-forwarded-for", "")
    hops = [hop.strip() for hop in forwarded.split(",") if hop.strip()]
    if len(hops) < trusted_proxy_count:
        return None
    selected = hops[-trusted_proxy_count]
    return selected[:_CLIENT_IP_MAX_LEN] if selected else None


def _client_ip(request: Request, trusted_proxy_count: int = 0) -> str:
    """Extract client IP using connection peer by default or trusted right-side proxy hops."""
    forwarded_ip = _extract_forwarded_ip(request, trusted_proxy_count)
    if forwarded_ip:
        return forwarded_ip
    if request.client and request.client.host:
        return request.client.host[:_CLIENT_IP_MAX_LEN]
    return "unknown"


def _content_length_exceeds(headers: Iterable[tuple[bytes, bytes]], max_bytes: int) -> bool:
    """Return True when a Content-Length header exceeds the configured byte cap."""
    for raw_name, raw_val in headers:
        if raw_name.lower() == b"content-length":
            val_str = raw_val.decode("latin-1").strip()
            return val_str.isdigit() and int(val_str) > max_bytes
    return False


async def _buffer_limited_body(receive: Receive, max_bytes: int) -> deque[Message]:
    """Buffer incoming request chunks up to max_bytes or raise _BodyTooLargeError."""
    buffered: deque[Message] = deque()
    total_bytes = 0
    while True:
        message = await receive()
        buffered.append(message)
        if message["type"] == "http.disconnect":
            return buffered
        total_bytes += len(message.get("body", b""))
        if total_bytes > max_bytes:
            raise _BodyTooLargeError
        if message["type"] == "http.request" and not message.get("more_body", False):
            return buffered


def _limited_receive(buffered: deque[Message], receive: Receive) -> Receive:
    """Wrap ASGI receive callable to replay buffered body chunks first."""

    async def replay_receive() -> Message:
        if buffered:
            return buffered.popleft()
        return await receive()

    return replay_receive


def _payload_too_large_response() -> JSONResponse:
    """Build standard HTTP 413 response payload."""
    return JSONResponse(
        status_code=_HTTP_413_TOO_LARGE,
        content={"detail": "Request payload too large."},
    )


class MaxBodySizeMiddleware:
    """Pure ASGI middleware enforcing a hard byte cap on /api/ request bodies."""

    def __init__(self, app: ASGIApp, max_bytes: int = _MAX_API_BODY_BYTES) -> None:
        """Initialize body-size middleware with maximum permitted byte count."""
        self.app = app
        self._max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Reject oversized Content-Length or chunked /api/ payloads with HTTP 413."""
        if scope["type"] != "http" or not str(scope.get("path", "")).startswith("/api/"):
            await self.app(scope, receive, send)
            return

        if _content_length_exceeds(scope.get("headers", []), self._max_bytes):
            await _payload_too_large_response()(scope, receive, send)
            return

        try:
            buffered = await _buffer_limited_body(receive, self._max_bytes)
        except _BodyTooLargeError:
            await _payload_too_large_response()(scope, receive, send)
            return

        await self.app(scope, _limited_receive(buffered, receive), send)


class SecurityAndRateLimitMiddleware(BaseHTTPMiddleware):
    """Apply strict security headers globally and rate limiting on /api/ routes."""

    def __init__(
        self,
        app: ASGIApp,
        limiter: SlidingWindowRateLimiter,
        trusted_proxy_count: int = 0,
    ) -> None:
        """Attach middleware with configured rate limiter and trusted proxy hop count."""
        super().__init__(app)
        self._limiter = limiter
        self._trusted_proxy_count = trusted_proxy_count

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Enforce rate limit on API routes and attach security headers."""
        is_api = request.url.path.startswith("/api/")
        if is_api:
            client_ip = _client_ip(request, self._trusted_proxy_count)
            allowed, retry_after = self._limiter.is_allowed(client_ip)
            if not allowed:
                response: Response = JSONResponse(
                    status_code=_HTTP_429_RATE_LIMITED,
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
