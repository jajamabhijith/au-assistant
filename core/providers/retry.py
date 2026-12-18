"""Retry with a key pool: rotate keys on rate limits, back off on network errors, stop on real errors."""

import logging
import time

from core.providers.base import ProviderError, QuotaExhausted
from core.providers.keypool import KeyPool, NoKeyAvailable, is_daily_limit, is_rate_limit, key_refused, retry_after_s

log = logging.getLogger(__name__)
TRANSIENT = ("timeout", "timed out", "connection", "connect", "temporar", "reset", "getaddrinfo", "network",
             "500", "502", "503", "504", "unavailable", "overloaded")


def is_transient(message: str) -> bool:
    m = message.lower()
    return "error code: 400" not in m and any(t in m for t in TRANSIENT)


def call_with_keys(pool: KeyPool, fn, what: str, tries: int = 6, max_wait_s: float = 70.0, sleep=time.sleep):
    """fn(key) -> result. Rate limit: rest that key, try the next one now. Daily limit: park that key.
    Key refused (invalid, no billing, no permission): skip that key for good, try the next one now.
    All keys resting: wait (up to max_wait_s) or raise QuotaExhausted. Network errors: back off and retry."""
    last = None
    for attempt in range(tries):
        try:
            key = pool.acquire()
        except NoKeyAvailable as e:
            if e.unusable:                           # every key refused: say so instead of waiting
                raise ProviderError(f"{what}: {e}") from e
            if e.all_daily or e.wait_s > max_wait_s:
                raise QuotaExhausted(str(e), e.wait_s, e.all_daily) from e
            log.warning("%s: all keys resting, waiting %.0fs", what, e.wait_s)
            sleep(e.wait_s + 1)
            continue
        try:
            return fn(key)
        except Exception as e:                       # SDKs raise their own classes; decide by message
            msg, last = str(e), e
            if is_rate_limit(msg, getattr(e, "status_code", None)):
                daily = is_daily_limit(msg)
                wait = retry_after_s(msg)
                pool.report_rate_limited(key, daily=daily, retry_after=wait)
                log.warning("%s: key …%s %s%s", what, key[-4:], "hit the DAILY limit" if daily else "rate-limited",
                            f" (free again in {wait:.0f}s)" if wait is not None else "")
                continue
            refused = key_refused(msg, getattr(e, "status_code", None) or getattr(e, "code", None))
            if refused:                              # checked after rate limits: Gemini 429s mention "billing"
                if pool.report_unusable(key, refused):
                    log.warning("%s: key …%s skipped from now on - %s", what, key[-4:], refused)
                continue
            if is_transient(msg):
                wait = min(5 * (attempt + 1), 30)
                log.warning("%s: temporary error, retry in %ss (%s)", what, wait, msg[:120])
                sleep(wait)
                continue
            raise ProviderError(f"{what}: {type(e).__name__}: {msg[:300]}") from e
    raise ProviderError(f"{what}: gave up after {tries} tries ({type(last).__name__ if last else 'no key'}: {str(last)[:200]})")