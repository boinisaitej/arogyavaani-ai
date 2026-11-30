"""
ArogyaVaani AI - Sliding-Window Rate Limiter Middleware
Protects API endpoints against excessive traffic while allowing smooth interactive demos & tests.
"""
import time
from collections import defaultdict, deque
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Lightweight in-memory per-IP rate limiter (no Redis required)."""

    def __init__(self, app, max_requests: int = 120, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: dict[str, deque] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/api/health", "/", "/api/docs", "/api/redoc"):
            return await call_next(request)

        client_ip = request.client.host if request.client else "local"
        now = time.monotonic()
        bucket = self.requests[client_ip]

        while bucket and now - bucket[0] > self.window_seconds:
            bucket.popleft()

        if len(bucket) >= self.max_requests:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many requests. Please wait a moment before continuing.",
                    "retry_after_seconds": self.window_seconds,
                },
            )

        bucket.append(now)
        return await call_next(request)
