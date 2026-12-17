"""
A pool of API keys for one provider.

- Picks keys in turn, skipping any that are cooling down.
- Per-minute limit (HTTP 429)  -> that key rests for the time the provider says ("Please try again in 7.66s"),
                                  or `cooldown_s` if it doesn't say; the call moves to the next key.
- Daily limit                  -> that key is parked for the time the provider says, or `daily_reset_s`.
  Dec 17: a fixed 65 s rest left all keys idle while their limits had already refilled, and 10 answers in a row
  failed with 'can't answer right now'.
- When every key is resting, `acquire()` raises NoKeyAvailable with the time until the first one is free,
  so the caller can wait or fail gracefully instead of hammering the API.

Keys are never logged: only a short fingerprint (last 4 characters) appears in messages.
"""

import re
import threading
import time
from dataclasses import dataclass

RETRY_IN = re.compile(r"(?:try again|retry) in\s+(?:(\d+)h)?\s*(?:(\d+)m)?\s*(?:([\d.]+)s)?", re.I)


def retry_after_s(message: str) -> float | None:
    """'Please try again in 7.66s' -> 7.66; '... in 1m3.5s' -> 63.5; '... in 2h5m' -> 7500; none -> None."""
    m = RETRY_IN.search(message or "")
    if not m or not any(m.groups()):
        return None
    h, mins, secs = (float(x) if x else 0.0 for x in m.groups())
    return h * 3600 + mins * 60 + secs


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

    def report_rate_limited(self, key: str, daily: bool = False, retry_after: float | None = None) -> None:
        """retry_after: seconds the provider asked us to wait (preferred over the fixed defaults)."""
        rest = (retry_after + 1.0) if retry_after is not None else (self.daily_reset_s if daily else self.cooldown_s)
        with self._lock:
            for k in self._keys:
                if k.value == key:
                    k.errors += 1
                    k.daily = daily
                    k.resting_until = self._clock() + rest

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