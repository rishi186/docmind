import os
import time
import logging
from collections import defaultdict, deque
from typing import Optional

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

logger = logging.getLogger(__name__)

PUBLIC_ENDPOINTS = {"/api/health", "/docs", "/redoc", "/openapi.json"}


class APIKeyMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, api_key: Optional[str] = None, exempt_paths: set = None):
        super().__init__(app)
        self.api_key = api_key
        self.exempt_paths = exempt_paths or PUBLIC_ENDPOINTS

    async def dispatch(self, request: Request, call_next):
        if not self.api_key:
            return await call_next(request)

        path = request.url.path
        if path in self.exempt_paths or path.startswith("/docs") or path.startswith("/redoc"):
            return await call_next(request)

        provided_key = request.headers.get("X-API-Key") or request.query_params.get("api_key")
        if not provided_key or provided_key != self.api_key:
            logger.warning(f"Unauthorized API access attempt from {request.client.host if request.client else 'unknown'}")
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"error": "Invalid or missing API key", "detail": "Provide X-API-Key header"},
            )

        return await call_next(request)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests: int = 60, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, deque] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        if request.method == "GET" and request.url.path in PUBLIC_ENDPOINTS:
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        req_queue = self._requests[client_ip]

        while req_queue and req_queue[0] < now - self.window_seconds:
            req_queue.popleft()

        if len(req_queue) >= self.max_requests:
            logger.warning(f"Rate limit exceeded for {client_ip}")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"error": "Rate limit exceeded", "detail": f"Max {self.max_requests} requests per {self.window_seconds}s"},
            )

        req_queue.append(now)
        return await call_next(request)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        duration_ms = (time.time() - start) * 1000
        logger.info(
            f"{request.method} {request.url.path} -> {response.status_code} ({duration_ms:.0f}ms)"
        )
        return response


async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "Internal server error", "detail": "An unexpected error occurred"},
    )


async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail if isinstance(exc.detail, str) else "Error", "detail": str(exc.detail)},
    )


async def value_error_handler(request: Request, exc: ValueError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"error": "Validation error", "detail": str(exc)},
    )
