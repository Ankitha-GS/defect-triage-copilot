"""Logs and metrics: what the app is doing, and whether it is healthy.

They never include what people typed, so no personal details can leak here.
"""

import json
import logging
import sys
import time

from prometheus_client import Counter, Histogram

REQUESTS = Counter("requests", "Requests answered", ["route", "status"])
SECONDS = Histogram(
    "request_seconds", "Seconds to answer a request", ["route"],
    buckets=(0.1, 0.5, 1, 3, 10, 30, 60, 300),
)
SUGGESTIONS = Counter("suggestions", "Suggestions made", ["type", "unsure"])
DECISIONS = Counter("decisions", "Decisions people made", ["type", "action"])

log = logging.getLogger("triage")
log.setLevel(logging.INFO)
log.propagate = False
log.addHandler(logging.StreamHandler(sys.stdout))


def write_log(event, **facts):
    """Write one line of JSON, which log tools can search."""
    log.info(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "event": event, **facts}))


async def watch_request(request, answer):
    """Runs around every request: count it, time it and log it."""
    start = time.perf_counter()
    status = 500  # what the user gets if the app fails without an answer
    try:
        response = await answer(request)
        status = response.status_code
        return response
    finally:
        seconds = time.perf_counter() - start
        # The pattern, such as /defects/{defect_id}, and not the address itself.
        route = getattr(request.scope.get("route"), "path", "unknown")
        REQUESTS.labels(route, status).inc()
        SECONDS.labels(route).observe(seconds)
        write_log("request", method=request.method, route=route, status=status, seconds=round(seconds, 3))
