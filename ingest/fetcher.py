"""
Polite HTTP fetching of AU Bank pages.

- an honest crawler name (CRAWL_USER_AGENT, default AU-Website-Assistant-Crawler/1.0), <= 1 request per second
  (CRAWL_DELAY_S). Dec 19: the default used to be a Chrome browser string (Dec 6 prototype) - that disguised the
  crawler, so it was removed. In production the bank allow-lists the crawler's name.
- retries with back-off on 429/503 and network errors (429: the site's Retry-After, at most 60 s)
- no retry on 404/410 (gone) or 401/403 (refused: the site does not want automated requests - never worked around)
- BlockGuard: 10 refusals in a row stop the crawl instead of trying every page for hours
- records redirects (11 support pages hand off to video banking)
"""

import time
from dataclasses import dataclass

REFUSED = (401, 403)            # the site refuses automated requests
BLOCKED = (401, 403, 429)       # counted by BlockGuard
BLOCK_LIMIT = 10


def retry_after(value, default: float) -> float:
    try:
        return min(60.0, max(1.0, float(value)))
    except (TypeError, ValueError):
        return default


class SiteRefusing(RuntimeError):
    """The site keeps refusing us (403/429 in a row): stop, record it, leave the active index alone."""


class BlockGuard:
    def __init__(self, limit: int = BLOCK_LIMIT):
        self.limit, self.in_a_row, self.last_status = limit, 0, None

    def see(self, status) -> None:
        if status is None:                          # network error: says nothing about blocking
            return
        self.in_a_row = self.in_a_row + 1 if status in BLOCKED else 0
        self.last_status = status
        if self.in_a_row >= self.limit:
            raise SiteRefusing(f"the site refused {self.in_a_row} requests in a row (HTTP {status}) - it is blocking "
                               "automated requests. Stopped; nothing is worked around. Production: the bank "
                               "allow-lists the crawler (CRAWL_USER_AGENT).")


@dataclass
class FetchResult:
    url: str
    status: int | None           # HTTP status, None if the request never got an answer
    final_url: str = ""
    body: bytes = b""
    content_type: str = ""
    error: str = ""
    attempts: int = 0

    @property
    def ok(self) -> bool:
        return self.status == 200 and bool(self.body)

    @property
    def redirected(self) -> bool:
        return bool(self.final_url) and self.final_url.rstrip("/") != self.url.rstrip("/")


class Fetcher:
    def __init__(self, user_agent: str, delay_s: float = 1.0, retries: int = 3, timeout_s: float = 45.0,
                 client=None, sleep=time.sleep):
        self.delay_s, self.retries, self._sleep = delay_s, retries, sleep
        if client is None:
            import httpx
            client = httpx.Client(headers={"User-Agent": user_agent, "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
                                           "Accept-Language": "en-IN,en;q=0.9"},
                                  timeout=timeout_s, follow_redirects=True)
        self.client = client
        self._last = 0.0

    def _wait_turn(self):
        gap = self.delay_s - (time.monotonic() - self._last)
        if gap > 0:
            self._sleep(gap)
        self._last = time.monotonic()

    def get(self, url: str) -> FetchResult:
        res = FetchResult(url=url, status=None)
        for attempt in range(1, self.retries + 2):
            res.attempts = attempt
            self._wait_turn()
            try:
                r = self.client.get(url)
                res.status, res.final_url = r.status_code, str(r.url)
                res.content_type = r.headers.get("content-type", "")
                if r.status_code == 200:
                    res.body, res.error = r.content, ""
                    return res
                res.error = f"HTTP {r.status_code}"
                if r.status_code in (404, 410) or r.status_code in REFUSED:   # gone, or refused - don't retry
                    return res
                if r.status_code == 429:
                    self._sleep(retry_after(r.headers.get("retry-after"), 15 * attempt))
                else:
                    self._sleep(15 * attempt if r.status_code == 503 else 3 * attempt)
            except Exception as e:                               # timeout, reset, DNS ...
                res.error = f"{type(e).__name__}: {str(e)[:200]}"
                self._sleep(3 * attempt)
        return res

    def close(self):
        close = getattr(self.client, "close", None)
        if close:
            close()