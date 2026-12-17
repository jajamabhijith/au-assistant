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
    import pytest

    from core.providers.keypool import NoKeyAvailable
    with pytest.raises(NoKeyAvailable):
        pool.acquire()