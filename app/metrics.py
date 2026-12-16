"""Prometheus metrics for the sentiment service.

CPU and memory come from the default process collector of prometheus_client,
which reads /proc: they are only exported on Linux (Docker), not on Windows.
"""

import time

from prometheus_client import Counter, Gauge, Histogram
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from app.config import LOW_CONFIDENCE_THRESHOLD

# Not tracked, so Prometheus scrapes don't skew the traffic numbers.
EXCLUDED_PATHS = {"/metrics"}

REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds.",
    labelnames=("method", "endpoint"),
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5),
)

REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "HTTP requests by endpoint and status code.",
    labelnames=("method", "endpoint", "status_code"),
)

PREDICTION_ERRORS = Counter(
    "prediction_errors_total",
    "Failed predictions by type: validation (bad input) or model (inference failure).",
    labelnames=("type",),
)

PREDICTIONS_TOTAL = Counter(
    "predictions_total",
    "Successful predictions by sentiment.",
    labelnames=("sentiment",),
)

PREDICTION_CONFIDENCE = Histogram(
    "prediction_confidence",
    "Confidence of the predicted class.",
    buckets=(0.35, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0),
)

LOW_CONFIDENCE_PREDICTIONS = Counter(
    "predictions_low_confidence_total",
    "Predictions with confidence below LOW_CONFIDENCE_THRESHOLD.",
)

MODEL_LOADED = Gauge("model_loaded", "1 if the model is loaded, 0 otherwise.")

# Initialise the error series at 0, otherwise they don't exist until the first error.
for error_type in ("validation", "model"):
    PREDICTION_ERRORS.labels(type=error_type)


def record_prediction(sentiment: str, confidence: float) -> None:
    PREDICTIONS_TOTAL.labels(sentiment=sentiment).inc()
    PREDICTION_CONFIDENCE.observe(confidence)
    if confidence < LOW_CONFIDENCE_THRESHOLD:
        LOW_CONFIDENCE_PREDICTIONS.inc()


def endpoint_label(request: Request) -> str:
    # Route template instead of the raw path, to keep label cardinality bounded.
    route = request.scope.get("route")
    return getattr(route, "path", "unmatched")


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Record latency and status code of every request."""

    async def dispatch(self, request: Request, call_next):
        if request.url.path in EXCLUDED_PATHS:
            return await call_next(request)

        start = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            endpoint = endpoint_label(request)
            REQUEST_LATENCY.labels(request.method, endpoint).observe(time.perf_counter() - start)
            REQUESTS_TOTAL.labels(request.method, endpoint, str(status_code)).inc()
