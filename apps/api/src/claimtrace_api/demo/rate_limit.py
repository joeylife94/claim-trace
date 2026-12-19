"""In-memory IP sliding-window rate limiter for ``DEMO_MODE=true``.

Designed specifically to shield a single-node public read-only showcase from
burst abuse and inference-cost spikes without adding Redis or logging queries.
Only ephemeral monotonic timestamps per client IP bucket are retained.
"""

from __future__ import annotations

import ipaddress
import threading
import time
from collections import deque

from fastapi import Request

#: Hard ceiling on tracked client keys so distinct-IP scans cannot grow memory
#: without bound even within a single sliding window.
_MAX_TRACKED_BUCKETS = 4096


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
            if len(self._buckets) >= _MAX_TRACKED_BUCKETS and key not in self._buckets:
                self._evict_expired(cutoff)
                if len(self._buckets) >= _MAX_TRACKED_BUCKETS:
                    oldest_key = min(
                        self._buckets,
                        key=lambda k: self._buckets[k][-1] if self._buckets[k] else 0.0,
                    )
                    del self._buckets[oldest_key]

            bucket = self._buckets.get(key)
            if bucket is None:
                bucket = deque()
                self._buckets[key] = bucket

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self._max_requests:
                return False

            bucket.append(current)
            if len(self._buckets) > 1024:
                self._evict_expired(cutoff)
            return True

    def _evict_expired(self, cutoff: float) -> None:
        stale = [
            ip for ip, entries in self._buckets.items() if not entries or entries[-1] <= cutoff
        ]
        for ip in stale:
            del self._buckets[ip]

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


_TRUSTED_PROXY_NETWORKS = (
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
)


def _is_trusted_proxy_peer(host: str | None) -> bool:
    """Return True when the immediate TCP peer is a local/private reverse proxy."""
    if not host:
        return False
    if host in {"testclient", "localhost"}:
        return True
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        return False
    return any(addr in network for network in _TRUSTED_PROXY_NETWORKS)


def client_ip_from_request(request: Request) -> str:
    """Extract caller IP, honouring proxy headers only from trusted local/private peers.

    When multiple hops appear in ``X-Forwarded-For``, selects the rightmost
    untrusted address (the hop appended by the edge reverse proxy) rather than
    the leftmost address, preventing clients from rotating fake leading headers
    to bypass per-IP throttling.
    """
    peer_host = request.client.host if request.client else None
    if _is_trusted_proxy_peer(peer_host):
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            hops = [part.strip() for part in forwarded.split(",") if part.strip()]
            for hop in reversed(hops):
                if not _is_trusted_proxy_peer(hop):
                    return hop
            if hops:
                return hops[-1]
        real_ip = request.headers.get("x-real-ip")
        if real_ip and real_ip.strip():
            return real_ip.strip()
    return peer_host or "unknown"
