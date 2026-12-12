"""Privacy-safe, bounded in-process HTTP performance telemetry for ATLAS.

Only route templates, status codes, durations, and allow-listed stage names are
retained. Request/response bodies, query strings, headers, identities and tokens
are never read or stored.
"""
from __future__ import annotations

from collections import defaultdict, deque
from contextvars import ContextVar
from math import ceil
from threading import Lock
from time import perf_counter
from contextlib import contextmanager
from typing import Iterator
from uuid import uuid4

_MAX_SAMPLES = 2000
_ALLOWED_STAGES = {"db", "pool", "llm", "app"}
_request_id: ContextVar[str | None] = ContextVar("atlas_request_id", default=None)
_lock = Lock()
_requests: deque[tuple[str, int, float]] = deque(maxlen=_MAX_SAMPLES)
_stages: deque[tuple[str, str, float]] = deque(maxlen=_MAX_SAMPLES)


def new_request_id() -> str:
    return uuid4().hex


def begin_request(request_id: str):
    return _request_id.set(request_id)


def end_request(token) -> None:
    _request_id.reset(token)


def record_request(route: str, status_code: int, duration_ms: float) -> None:
    # Route must be a framework route template, never request.url or raw path.
    safe_route = route if route.startswith("/") and "?" not in route else "unmatched"
    with _lock:
        _requests.append((safe_route[:160], int(status_code), max(0.0, float(duration_ms))))


@contextmanager
def measure_stage(stage: str) -> Iterator[None]:
    """Measure a dependency stage inside a request; stage is strictly allow-listed."""
    if stage not in _ALLOWED_STAGES:
        raise ValueError("Unsupported telemetry stage.")
    started = perf_counter()
    try:
        yield
    finally:
        request_id = _request_id.get()
        if request_id is not None:
            with _lock:
                _stages.append((request_id, stage, (perf_counter() - started) * 1000.0))


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return round(ordered[max(0, ceil(percentile * len(ordered)) - 1)], 3)


def snapshot() -> dict:
    with _lock:
        requests = list(_requests)
        stages = list(_stages)
    grouped: dict[str, list[tuple[int, float]]] = defaultdict(list)
    for route, status, duration in requests:
        grouped[route].append((status, duration))
    routes = {}
    for route, entries in sorted(grouped.items()):
        durations = [duration for _, duration in entries]
        routes[route] = {
            "count": len(entries),
            "p50_ms": _percentile(durations, 0.50),
            "p95_ms": _percentile(durations, 0.95),
            "p99_ms": _percentile(durations, 0.99),
            "5xx_count": sum(status >= 500 for status, _ in entries),
            "timeout_count": 0,
        }
    stage_groups: dict[str, list[float]] = defaultdict(list)
    for _, stage, duration in stages:
        stage_groups[stage].append(duration)
    stage_summary = {
        stage: {"count": len(values), "p50_ms": _percentile(values, .50),
                "p95_ms": _percentile(values, .95), "p99_ms": _percentile(values, .99)}
        for stage, values in sorted(stage_groups.items())
    }
    return {
        "status": "in_process",
        "sample_capacity": _MAX_SAMPLES,
        "sample_count": len(requests),
        "routes": routes,
        "stages": stage_summary,
        "limitations": [
            "Process-local bounded samples; restart clears history.",
            "Stage metrics appear only after explicit measure_stage instrumentation.",
            "No baseline or improvement is asserted by this endpoint.",
        ],
    }


def clear_samples() -> None:
    """Test helper; never exposed as an HTTP operation."""
    with _lock:
        _requests.clear()
        _stages.clear()
