from types import SimpleNamespace

from ingest.crawl import pdf_links, process_html, raw_name, text_hash
from ingest.fetcher import Fetcher

HTML = """<html><head><title>AU Digital Savings Account | AU Small Finance Bank</title></head><body><main>
<h1>AU Digital Savings Account</h1><p>A zero balance account you can open instantly. No minimum balance.
Rates w.e.f. 1st October, 2026 apply to all balances.</p>
<a href="/content/dam/au/pdf/MITC-savings.pdf">MITC</a><a href="https://www.au.bank.in/x.pdf#page=2">x</a>
<a href="/personal-banking">home</a></main></body></html>"""


def test_process_html():
    p = process_html("https://www.au.bank.in/personal-banking/savings-account/digital-savings-account", HTML)
    assert p["title"].startswith("AU Digital Savings Account")
    assert "zero balance account" in p["text_md"] and p["hash"] == text_hash(p["text_md"])
    assert p["effective_date"].isoformat() == "2026-10-01"
    assert p["thin"] == (p["words"] < 50)          # this test page is short, so it is flagged thin
    assert p["pdfs"] == {"https://www.au.bank.in/content/dam/au/pdf/MITC-savings.pdf", "https://www.au.bank.in/x.pdf"}


def test_same_content_same_hash_any_whitespace_in_html():
    a = process_html("https://www.au.bank.in/a", HTML)["hash"]
    b = process_html("https://www.au.bank.in/a", HTML.replace("<p>", "\n  <p>"))["hash"]
    assert a == b


def test_pdf_links_ignore_mailto_and_non_pdf():
    assert pdf_links("https://www.au.bank.in/p", ["mailto:a@b.pdf", "/a.html", "/b.PDF"]) == {"https://www.au.bank.in/b.PDF"}


def test_raw_name_is_safe_and_unique():
    a, b = raw_name("https://www.au.bank.in/a/b?x=1"), raw_name("https://www.au.bank.in/a/b?x=2")
    assert a != b and a.startswith("a_b__") and a.endswith(".html")


class FakeClient:
    def __init__(self, script):
        self.script, self.calls = list(script), 0

    def get(self, url):
        self.calls += 1
        status = self.script.pop(0)
        return SimpleNamespace(status_code=status, url=url, headers={"content-type": "text/html"}, content=b"<html>ok</html>")


def fetcher(script):
    return Fetcher("UA", delay_s=0, client=FakeClient(script), sleep=lambda s: None)


def test_fetch_retries_rate_limit_then_succeeds():
    f = fetcher([429, 503, 200])
    r = f.get("https://www.au.bank.in/x")
    assert r.ok and r.attempts == 3


def test_fetch_does_not_retry_404():
    f = fetcher([404, 200])
    r = f.get("https://www.au.bank.in/x")
    assert r.status == 404 and not r.ok and f.client.calls == 1


def test_fetch_does_not_retry_403():
    f = fetcher([403, 200])
    r = f.get("https://www.au.bank.in/x")
    assert r.status == 403 and f.client.calls == 1


def test_block_guard_stops_after_refusals_in_a_row():
    import pytest

    from ingest.fetcher import BlockGuard, SiteRefusing
    g = BlockGuard(limit=3)
    for s in (403, 403, 200, 403, None, 403):          # a success resets; a network error doesn't count
        g.see(s)
    with pytest.raises(SiteRefusing, match="blocking automated requests"):
        g.see(429)


def test_crawler_name_is_honest():
    from core.config import load_settings
    ua = load_settings().user_agent
    assert "Mozilla" not in ua or "CRAWL_USER_AGENT" in __import__("os").environ


def test_robots_rules_skip_disallowed():
    from ingest.crawl import robots_rules
    body = b"User-agent: *\nAllow: /\n\nUser-agent: Wget\nDisallow: /\n\nUser-agent: *\nDisallow: /sample-homepage\n"
    f = Fetcher("UA", delay_s=0, client=SimpleNamespace(get=lambda url: SimpleNamespace(
        status_code=200, url=url, headers={"content-type": "text/plain"}, content=body)), sleep=lambda s: None)
    rp = robots_rules(f, "https://www.au.bank.in")
    assert rp.can_fetch("AU-Website-Assistant-Crawler", "https://www.au.bank.in/interest-rates/fd")
    assert not rp.can_fetch("Wget", "https://www.au.bank.in/interest-rates/fd")