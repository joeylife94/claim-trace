"""In-memory IP sliding-window rate limiter for ``DEMO_MODE=true``.

Designed specifically to shield a single-node public read-only showcase from
burst abuse and inference-cost spikes without adding Redis or logging queries.
Only ephemeral monotonic timestamps per client IP bucket are retained.
"""

from __future__ import annotations

import ipaddress
import logging
import threading
import time
from collections import deque

from fastapi import Request

logger = logging.getLogger(__name__)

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


_DEFAULT_TRUSTED_PROXY_NETWORKS: tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...] = (
    ipaddress.ip_network("127.0.0.1/32"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("172.16.0.0/12"),
)


def parse_trusted_proxy_networks(
    cidrs: str | list[str] | tuple[str, ...] | None,
) -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    """Parse configured trusted proxy CIDRs, failing closed on invalid entries."""
    if cidrs is None:
        return _DEFAULT_TRUSTED_PROXY_NETWORKS
    items = cidrs.split(",") if isinstance(cidrs, str) else cidrs
    networks: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    for raw in items:
        cleaned = raw.strip()
        if not cleaned:
            continue
        try:
            networks.append(ipaddress.ip_network(cleaned, strict=False))
        except ValueError:
            logger.warning("Ignoring invalid CIDR entry in TRUSTED_PROXY_CIDRS")
            continue
    return tuple(networks)


def _parse_valid_ip(raw: str | None) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    if not raw:
        return None
    cleaned = raw.strip()
    if not cleaned:
        return None
    try:
        addr = ipaddress.ip_address(cleaned)
    except ValueError:
        return None
    # Unwrap IPv4-mapped IPv6 addresses (e.g. ::ffff:172.19.0.3 -> 172.19.0.3)
    # so trusted-proxy checks and rate-limit buckets cannot be split or bypassed.
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        return addr.ipv4_mapped
    return addr


def _is_trusted_proxy_peer(
    host: str | None,
    *,
    trusted_networks: tuple[
        ipaddress.IPv4Network | ipaddress.IPv6Network, ...
    ] = _DEFAULT_TRUSTED_PROXY_NETWORKS,
) -> bool:
    """Return True only when the immediate TCP peer is an explicitly trusted proxy."""
    if not host or not trusted_networks:
        return False
    if host in {"testclient", "localhost"}:
        loopback = ipaddress.ip_address("127.0.0.1")
        return any(loopback in network for network in trusted_networks)
    addr = _parse_valid_ip(host)
    if addr is None:
        return False
    return any(addr in network for network in trusted_networks)


def client_ip_from_request(
    request: Request,
    *,
    trusted_proxy_cidrs: str | list[str] | tuple[str, ...] | None = None,
) -> str:
    """Extract caller IP, honouring proxy headers only from explicitly trusted peers."""
    trusted_networks = parse_trusted_proxy_networks(trusted_proxy_cidrs)
    raw_peer = request.client.host if request.client else None
    parsed_peer = _parse_valid_ip(raw_peer)
    canonical_peer = str(parsed_peer) if parsed_peer is not None else (raw_peer or "unknown")
    if _is_trusted_proxy_peer(raw_peer, trusted_networks=trusted_networks):
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            hops = [part.strip() for part in forwarded.split(",") if part.strip()]
            rightmost_valid: str | None = None
            for hop in reversed(hops):
                addr = _parse_valid_ip(hop)
                if addr is None:
                    return canonical_peer
                canonical = str(addr)
                if rightmost_valid is None:
                    rightmost_valid = canonical
                if not any(addr in network for network in trusted_networks):
                    return canonical
            if rightmost_valid is not None:
                return rightmost_valid
        real_ip = _parse_valid_ip(request.headers.get("x-real-ip"))
        if real_ip is not None:
            return str(real_ip)
    return canonical_peer
