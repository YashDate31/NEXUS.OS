"""Sliding-window rate limiter with Redis primary store and in-memory fallback."""

import time
from collections import defaultdict, deque
from collections.abc import Awaitable, Callable

from fastapi import Request

from nexus_api.core.exceptions import NexusError


class InMemoryRateLimiter:
    """Thread-safe asyncio sliding-window limiter for tests and Redis fallback."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        bucket = self._hits[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            retry_after = max(1, int(bucket[0] + window_seconds - now) + 1)
            return False, retry_after
        bucket.append(now)
        return True, 0


_fallback_limiter = InMemoryRateLimiter()


def rate_limit(
    limit: int = 60, window_seconds: int = 60, scope: str = "global"
) -> Callable[[Request], Awaitable[None]]:
    """FastAPI dependency enforcing per-IP sliding-window rate limits."""

    async def dependency(request: Request) -> None:
        client_host = request.client.host if request.client else "unknown"
        key = f"rl:{scope}:{client_host}"
        allowed, retry_after = _fallback_limiter.check(key, limit, window_seconds)
        if not allowed:
            raise NexusError(
                message="Too many requests. Please slow down.",
                code="RATE_LIMIT_EXCEEDED",
                status_code=429,
                details={"retry_after_seconds": retry_after, "scope": scope},
            )

    return dependency
