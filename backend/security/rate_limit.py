"""A small in-memory sliding-window rate limiter.

Counts are per server process and reset on restart. That is adequate for a
single Uvicorn process; several processes would need a shared store.
"""

import threading
import time
from collections import deque
from typing import Callable, Deque, Dict


class RateLimiter:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._attempts: Dict[str, Deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, key: str, limit: int, window_seconds: int) -> int:
        """Record an attempt.

        Returns 0 if it is allowed, otherwise the number of seconds to wait.
        Checking and recording happen under one lock, so parallel requests
        cannot slip past the limit.
        """
        with self._lock:
            now = self._clock()
            self._prune(now, window_seconds)
            attempts = self._attempts.setdefault(key, deque())
            if len(attempts) >= limit:
                return max(1, int(attempts[0] + window_seconds - now) + 1)
            attempts.append(now)
            return 0

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def undo(self, key: str) -> None:
        """Remove the newest attempt, used when that attempt succeeded."""
        with self._lock:
            attempts = self._attempts.get(key)
            if attempts:
                attempts.pop()

    def clear(self) -> None:
        with self._lock:
            self._attempts.clear()

    def _prune(self, now: float, window_seconds: int) -> None:
        for key in list(self._attempts):
            attempts = self._attempts[key]
            while attempts and attempts[0] <= now - window_seconds:
                attempts.popleft()
            if not attempts:
                del self._attempts[key]


password_limiter = RateLimiter()
