"""
Polite HTTP fetching of AU Bank pages (Dec 6 findings: plain scripts get 403, ~1-2 requests/s gets 429).

- browser user-agent, ≤ 1 request per second (CRAWL_DELAY_S)
- retries with back-off on 429/503 and network errors; no retry on 404/410 (the page is gone)
- records redirects (11 support pages hand off to video banking)
"""

import time
from dataclasses import dataclass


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
                if r.status_code in (404, 410):                  # really gone - don't retry
                    return res
                self._sleep(15 * attempt if r.status_code in (429, 503) else 3 * attempt)
            except Exception as e:                               # timeout, reset, DNS ...
                res.error = f"{type(e).__name__}: {str(e)[:200]}"
                self._sleep(3 * attempt)
        return res

    def close(self):
        close = getattr(self.client, "close", None)
        if close:
            close()