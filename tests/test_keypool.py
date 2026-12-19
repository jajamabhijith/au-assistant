import pytest

from core.providers.keypool import KeyPool, NoKeyAvailable, is_daily_limit, is_rate_limit


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_round_robin():
    pool = KeyPool("groq", ["a1111", "b2222", "c3333"], clock=Clock())
    assert [pool.acquire() for _ in range(4)] == ["a1111", "b2222", "c3333", "a1111"]


def test_duplicate_keys_removed():
    assert len(KeyPool("groq", ["a1111", "a1111", "b2222"])) == 2


def test_rate_limited_key_is_skipped_then_returns():
    clock = Clock()
    pool = KeyPool("groq", ["a1111", "b2222"], cooldown_s=60, clock=clock)
    k = pool.acquire()
    pool.report_rate_limited(k)
    assert pool.acquire() == "b2222"
    assert pool.acquire() == "b2222"          # a1111 still resting
    clock.t = 61
    assert "a1111" in {pool.acquire(), pool.acquire()}


def test_all_keys_resting_raises_with_wait_time():
    clock = Clock()
    pool = KeyPool("gemini", ["a1111", "b2222"], cooldown_s=60, daily_reset_s=1000, clock=clock)
    pool.report_rate_limited("a1111", daily=True)
    pool.report_rate_limited("b2222")
    with pytest.raises(NoKeyAvailable) as e:
        pool.acquire()
    assert e.value.wait_s == 60 and not e.value.all_daily


def test_status_hides_keys():
    pool = KeyPool("groq", ["secret-key-abcd"])
    st = pool.status()
    assert st[0]["key"] == "…abcd" and "secret" not in str(st)


def test_no_keys():
    with pytest.raises(ValueError):
        KeyPool("groq", [])


def test_limit_detection():
    assert is_daily_limit("Rate limit reached ... on tokens per day (TPD): Limit 200000")
    assert not is_daily_limit("Rate limit reached ... tokens per minute (TPM)")
    assert is_rate_limit("Error code: 429 - Rate limit reached")
    assert is_rate_limit("RESOURCE_EXHAUSTED")
    assert not is_rate_limit("Error code: 400 - Failed to generate JSON")


def test_retry_after_parsing():
    from core.providers.keypool import retry_after_s
    assert retry_after_s("Rate limit reached ... Please try again in 7.66s. Need more tokens?") == 7.66
    assert retry_after_s("Please try again in 1m3.5s") == 63.5
    assert retry_after_s("Please try again in 2h5m") == 7500
    assert retry_after_s("Error code: 429 - too many requests") is None


def test_key_rests_only_as_long_as_the_provider_says():
    from core.providers.keypool import KeyPool
    now = [100.0]
    pool = KeyPool("groq", ["key-aaaa"], clock=lambda: now[0])
    k = pool.acquire()
    pool.report_rate_limited(k, retry_after=7.66)
    now[0] += 9                                     # 7.66 s + 1 s margin has passed
    assert pool.acquire() == "key-aaaa"
    pool.report_rate_limited(k)                    # provider gave no time: the fixed default
    now[0] += 9
    with pytest.raises(NoKeyAvailable):
        pool.acquire()


def test_refused_key_is_skipped_for_good():
    from core.providers.keypool import key_refused
    pool = KeyPool("gemini", ["paid-1111", "free-2222"])
    msg = "403 PERMISSION_DENIED. The Gemini API free tier is not available for this project. project-unavailable"
    assert key_refused(msg) == "no billing on its project"
    assert key_refused("Error code: 401 - Invalid API Key") != ""
    assert key_refused("429 RESOURCE_EXHAUSTED") == "" and key_refused("503 unavailable") == ""
    assert pool.report_unusable("free-2222", key_refused(msg)) is True
    assert pool.report_unusable("free-2222", "again") is False
    assert {pool.acquire() for _ in range(4)} == {"paid-1111"}
    assert pool.status()[1]["state"].startswith("unusable")


def test_all_keys_refused_raises_clear_error():
    pool = KeyPool("gemini", ["a-1111"])
    pool.report_unusable("a-1111", "no billing on its project")
    with pytest.raises(NoKeyAvailable, match="no usable key"):
        pool.acquire()


def test_call_with_keys_skips_refused_key_and_succeeds():
    from core.providers.retry import call_with_keys
    pool = KeyPool("gemini", ["free-2222", "paid-1111"])
    waits = []

    def fn(key):
        if key == "free-2222":
            raise RuntimeError("403 PERMISSION_DENIED. The Gemini API free tier is not available for this project.")
        return "ok"

    assert call_with_keys(pool, fn, "embed", sleep=waits.append) == "ok"
    assert waits == []                                   # no 5 s back-off for a refused key
    assert call_with_keys(pool, fn, "embed", sleep=waits.append) == "ok"


def test_call_with_keys_all_refused_raises_provider_error():
    from core.providers.base import ProviderError
    from core.providers.retry import call_with_keys
    pool = KeyPool("gemini", ["free-2222"])

    def fn(key):
        raise RuntimeError("Error code: 401 - Invalid API Key")

    with pytest.raises(ProviderError, match="no usable key"):
        call_with_keys(pool, fn, "embed", sleep=lambda s: None)


def test_groq_limit_messages_mentioning_billing_are_limits_not_refusals():
    from core.providers.keypool import is_rate_limit, key_refused
    tpm = ("Error code: 413 - Request too large for model `openai/gpt-oss-20b` in organization `org_x` service tier "
           "`on_demand` on tokens per minute (TPM): Limit 8000, Requested 9120, please reduce your message size and try "
           "again. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing")
    tpd = ("Error code: 429 - Rate limit reached for model `openai/gpt-oss-120b` on tokens per day (TPD): Limit 200000, "
           "Used 199500. Please try again in 7m12s. Upgrade at https://console.groq.com/settings/billing")
    assert is_rate_limit(tpm) and key_refused(tpm) == ""
    assert is_rate_limit(tpd) and key_refused(tpd) == ""
    assert key_refused("403 PERMISSION_DENIED. The Gemini API free tier is not available for this project. "
                       "Please set up billing") == "no billing on its project"