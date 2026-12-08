"""
Request context middleware for HTTP metrics collection.

Tracks active requests, total request counts, error counts, and request duration
using Prometheus histograms/counters with bounded-cardinality route labels.
"""

import time

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.observability.metrics import (
    ACTIVE_REQUESTS,
    HTTP_ERROR_TOTAL,
    HTTP_REQUEST_DURATION_SECONDS,
    HTTP_REQUEST_TOTAL,
)


def _get_route_label(request: Request) -> str:
    """Return the matched FastAPI route template when available to avoid high cardinality."""
    route = request.scope.get("route")
    if route is not None and hasattr(route, "path"):
        return str(route.path)
    return request.url.path


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Middleware that records HTTP latency, throughput, active count, and errors."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        start_time = time.perf_counter()
        ACTIVE_REQUESTS.inc()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration = time.perf_counter() - start_time
            ACTIVE_REQUESTS.dec()
            endpoint = _get_route_label(request)
            method = request.method
            status_str = str(status_code)

            HTTP_REQUEST_DURATION_SECONDS.labels(
                method=method, endpoint=endpoint
            ).observe(duration)
            HTTP_REQUEST_TOTAL.labels(
                method=method, endpoint=endpoint, status_code=status_str
            ).inc()
            if status_code >= 400:
                HTTP_ERROR_TOTAL.labels(
                    method=method, endpoint=endpoint, status_code=status_str
                ).inc()
