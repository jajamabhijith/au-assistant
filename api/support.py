"""
API support (Day 3, step 7): answer cache, rate limits, structured logs. Redis when REDIS_URL is set (shared by all
API instances), otherwise in memory (one instance, local development).
"""

import hashlib
import json
import logging
import re
import sys
import threading
import time
from collections import OrderedDict, deque
from functools import lru_cache
from pathlib import Path

CACHE_TTL_S = 3600          # cached answers live an hour (and a new index version starts a fresh cache)
RATE_PER_MINUTE = 20        # per client (IP) - a person types far slower; a script hammering the API does not
RATE_BURST_10S = 6          # ... and at most 6 in any 10 seconds


# ---------------- answer cache ----------------
ANSWER_CODE = ("core/retrieval", "core/answering", "core/assistant", "core/common")


@lru_cache(maxsize=1)
def code_version() -> str:
    """Hash of the code that shapes an answer (search, ranking, prompts, pipeline). Any change starts a fresh cache,
    so a fix is never hidden behind an answer cached before it (Dec 17: T08/T22 came back from the cache in 31 ms)."""
    root = Path(__file__).resolve().parent.parent
    h = hashlib.sha256()
    for folder in ANSWER_CODE:
        for f in sorted((root / folder).rglob("*.py")):
            h.update(f.relative_to(root).as_posix().encode())
            h.update(f.read_bytes())
    return h.hexdigest()[:12]


def cache_key(index_version: int | None, language: str, masked_message: str, code: str | None = None) -> str:
    """Same question (case/spacing ignored), same reply language, same index version, same answer code -> same
    answer."""
    norm = re.sub(r"\s+", " ", masked_message.strip().lower()).rstrip("?!. ")
    code = code if code is not None else code_version()
    return "ans:" + hashlib.sha256(f"{index_version}|{code}|{language}|{norm}".encode()).hexdigest()[:32]


class MemoryCache:
    def __init__(self, max_items: int = 2000):
        self._data: OrderedDict[str, tuple[float, str]] = OrderedDict()
        self._max, self._lock = max_items, threading.Lock()

    def get(self, key: str) -> dict | None:
        with self._lock:
            item = self._data.get(key)
            if not item or item[0] < time.time():
                self._data.pop(key, None)
                return None
            self._data.move_to_end(key)
            return json.loads(item[1])

    def set(self, key: str, value: dict, ttl: int = CACHE_TTL_S) -> None:
        with self._lock:
            self._data[key] = (time.time() + ttl, json.dumps(value))
            self._data.move_to_end(key)
            while len(self._data) > self._max:
                self._data.popitem(last=False)


class RedisCache:
    def __init__(self, client):
        self.r = client

    def get(self, key: str) -> dict | None:
        raw = self.r.get(key)
        return json.loads(raw) if raw else None

    def set(self, key: str, value: dict, ttl: int = CACHE_TTL_S) -> None:
        self.r.setex(key, ttl, json.dumps(value))


# ---------------- rate limits ----------------
class MemoryLimiter:
    """Sliding window per client: RATE_PER_MINUTE per 60 s and RATE_BURST_10S per 10 s."""

    def __init__(self, per_minute: int = RATE_PER_MINUTE, burst_10s: int = RATE_BURST_10S):
        self.per_minute, self.burst = per_minute, burst_10s
        self._hits: dict[str, deque] = {}
        self._lock = threading.Lock()

    def allow(self, client: str) -> tuple[bool, int]:
        """-> (allowed, seconds to wait if not)."""
        now = time.time()
        with self._lock:
            q = self._hits.setdefault(client, deque())
            while q and q[0] < now - 60:
                q.popleft()
            recent = sum(1 for t in q if t > now - 10)
            if len(q) >= self.per_minute:
                return False, int(q[0] + 60 - now) + 1
            if recent >= self.burst:
                return False, 10
            q.append(now)
            return True, 0


class RedisLimiter:
    def __init__(self, client, per_minute: int = RATE_PER_MINUTE, burst_10s: int = RATE_BURST_10S):
        self.r, self.per_minute, self.burst = client, per_minute, burst_10s

    def allow(self, client: str) -> tuple[bool, int]:
        now = int(time.time())
        minute, ten = f"rl:{client}:{now // 60}", f"rl10:{client}:{now // 10}"
        p = self.r.pipeline()
        p.incr(minute)
        p.expire(minute, 70)
        p.incr(ten)
        p.expire(ten, 15)
        n_min, _, n_ten, _ = p.execute()
        if n_min > self.per_minute:
            return False, 60 - now % 60
        if n_ten > self.burst:
            return False, 10 - now % 10
        return True, 0


def make_cache_and_limiter(redis_url: str):
    if redis_url:
        import redis
        client = redis.Redis.from_url(redis_url, socket_timeout=2, decode_responses=True)
        client.ping()
        return RedisCache(client), RedisLimiter(client)
    return MemoryCache(), MemoryLimiter()


# ---------------- logs ----------------
class JsonFormatter(logging.Formatter):
    """One JSON object per line (for CloudWatch / any log tool). Messages are never logged - only masked metadata."""

    def format(self, record: logging.LogRecord) -> str:
        data = {"time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"), "level": record.levelname, "event": record.getMessage()}
        data.update(getattr(record, "fields", {}) or {})
        return json.dumps(data, ensure_ascii=False, default=str)


def setup_logging(level: str = "INFO") -> logging.Logger:
    log = logging.getLogger("au")
    if not log.handlers:
        h = logging.StreamHandler(sys.stdout)
        h.setFormatter(JsonFormatter())
        log.addHandler(h)
    log.setLevel(level)
    log.propagate = False
    return log


def log_event(log: logging.Logger, event: str, **fields) -> None:
    log.info(event, extra={"fields": fields})