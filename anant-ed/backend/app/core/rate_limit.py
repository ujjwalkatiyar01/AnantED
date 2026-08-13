"""Sliding-window rate limiter, in memory.

Adequate for one process (the stated MVP boundary in 07-SECURITY and the
accepted-risks table of 10-RISK-REGISTER); inadequate for anything real.
Post-MVP this becomes Redis with the same interface.
"""

from __future__ import annotations

import time
from collections import defaultdict, deque

from app.core.errors import RateLimitedError


class SlidingWindow:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, limit: int, window_seconds: int) -> None:
        """Record a hit; raise RateLimitedError with Retry-After when over."""
        now = time.monotonic()
        q = self._hits[key]
        while q and q[0] <= now - window_seconds:
            q.popleft()
        if len(q) >= limit:
            retry_after = max(1, int(q[0] + window_seconds - now) + 1)
            raise RateLimitedError(retry_after=retry_after)
        q.append(now)

    def reset(self) -> None:
        self._hits.clear()


limiter = SlidingWindow()


def check_qa(user_id: str, lecture_id: str, per_minute: int, per_day: int) -> None:
    limiter.check(f"qa:m:{user_id}:{lecture_id}", per_minute, 60)
    limiter.check(f"qa:d:{user_id}:{lecture_id}", per_day, 86400)


def check_upload(user_id: str, per_hour: int) -> None:
    limiter.check(f"upload:{user_id}", per_hour, 3600)


def check_login(ip: str, per_minute: int) -> None:
    limiter.check(f"login:{ip}", per_minute, 60)
