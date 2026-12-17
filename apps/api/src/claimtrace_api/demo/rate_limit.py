"""In-memory IP sliding-window rate limiter for ``DEMO_MODE=true``.

Designed specifically to shield a single-node public read-only showcase from
burst abuse and inference-cost spikes without adding Redis or logging queries.
Only ephemeral monotonic timestamps per client IP bucket are retained.
"""

from __future__ import annotations

import threading
import time
from collections import deque

from fastapi import Request


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window counter keyed by client IP."""

    def __init__(self, *, max_requests: int, window_seconds: int) -> None:
        self._max_requests = max(1, max_requests)
        self._window_seconds = max(1, window_seconds)
        self._buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    @property
    def max_requests(self) -> int:
        return self._max_requests

    @property
    def window_seconds(self) -> int:
        return self._window_seconds

    def allow(self, key: str, *, now: float | None = None) -> bool:
        """Record one request for ``key`` if under the limit; return whether allowed."""
        current = time.monotonic() if now is None else now
        cutoff = current - self._window_seconds
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                bucket = deque()
                self._buckets[key] = bucket

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self._max_requests:
                return False

            bucket.append(current)
            # Periodically prune empty buckets to prevent unbounded memory growth
            # when many distinct IPs touch the demo over days.
            if len(self._buckets) > 4096:
                stale = [ip for ip, entries in self._buckets.items() if not entries]
                for ip in stale:
                    del self._buckets[ip]
            return True

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


def client_ip_from_request(request: Request) -> str:
    """Extract caller IP, honouring ``X-Forwarded-For`` behind a reverse proxy."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first = forwarded.split(",", 1)[0].strip()
        if first:
            return first
    real_ip = request.headers.get("x-real-ip")
    if real_ip and real_ip.strip():
        return real_ip.strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"
