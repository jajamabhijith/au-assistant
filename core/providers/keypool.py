"""
A pool of API keys for one provider.

- Picks keys in turn, skipping any that are cooling down.
- Per-minute limit (HTTP 429)  -> that key rests for `cooldown_s`, the call moves to the next key.
- Daily limit                  -> that key is parked until `daily_reset_s` has passed.
- When every key is resting, `acquire()` raises NoKeyAvailable with the time until the first one is free,
  so the caller can wait or fail gracefully instead of hammering the API.

Keys are never logged: only a short fingerprint (last 4 characters) appears in messages.
"""

import threading
import time
from dataclasses import dataclass


class NoKeyAvailable(RuntimeError):
    def __init__(self, provider: str, wait_s: float, all_daily: bool):
        self.wait_s, self.all_daily = wait_s, all_daily
        what = "all keys hit the daily limit" if all_daily else "all keys are rate-limited"
        super().__init__(f"{provider}: {what}; next key free in {wait_s:.0f}s")


@dataclass
class _Key:
    value: str
    resting_until: float = 0.0
    daily: bool = False
    calls: int = 0
    errors: int = 0

    @property
    def tag(self) -> str:
        return "…" + self.value[-4:]


class KeyPool:
    def __init__(self, provider: str, keys: list[str], cooldown_s: float = 65.0, daily_reset_s: float = 24 * 3600,
                 clock=time.monotonic):
        if not keys:
            raise ValueError(f"{provider}: no API keys configured")
        self.provider, self.cooldown_s, self.daily_reset_s, self._clock = provider, cooldown_s, daily_reset_s, clock
        self._keys = [_Key(k) for k in dict.fromkeys(keys)]       # de-duplicate, keep order
        self._next = 0
        self._lock = threading.Lock()

    def __len__(self) -> int:
        return len(self._keys)

    def acquire(self) -> str:
        with self._lock:
            now = self._clock()
            for i in range(len(self._keys)):
                k = self._keys[(self._next + i) % len(self._keys)]
                if k.resting_until <= now:
                    k.daily = False
                    k.calls += 1
                    self._next = (self._next + i + 1) % len(self._keys)
                    return k.value
            wait = min(k.resting_until for k in self._keys) - now
            raise NoKeyAvailable(self.provider, wait, all(k.daily for k in self._keys))

    def report_rate_limited(self, key: str, daily: bool = False) -> None:
        with self._lock:
            for k in self._keys:
                if k.value == key:
                    k.errors += 1
                    k.daily = daily
                    k.resting_until = self._clock() + (self.daily_reset_s if daily else self.cooldown_s)

    def status(self) -> list[dict]:
        """For the admin console: which keys are usable, without revealing them."""
        now = self._clock()
        return [{"key": k.tag, "calls": k.calls, "rate_limited": k.errors,
                 "state": "daily limit" if k.daily and k.resting_until > now else
                          "cooling down" if k.resting_until > now else "ready",
                 "free_in_s": max(0, round(k.resting_until - now))} for k in self._keys]


def is_daily_limit(message: str) -> bool:
    m = message.lower()
    return any(s in m for s in ("tokens per day", "requests per day", "(tpd)", "(rpd)", "perday", "per day"))


def is_rate_limit(message: str, status: int | None = None) -> bool:
    m = message.lower()
    return status == 429 or "429" in m or "resource_exhausted" in m or "rate limit" in m or "rate_limit" in m
