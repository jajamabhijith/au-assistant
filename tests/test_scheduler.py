from datetime import datetime, timedelta, timezone

import pytest

from api.jobs import JobBusy
from api.scheduler import DailyRefresh, from_env, next_run, parse_at, parse_offset

IST = timezone(timedelta(hours=5, minutes=30))


class Runner:
    def __init__(self, busy_times=0):
        self.busy_times, self.started = busy_times, []

    def start(self, preset, url=None, requested_by="admin"):
        if self.busy_times:
            self.busy_times -= 1
            raise JobBusy("Another job is running.")
        self.started.append((preset, requested_by))
        return type("Job", (), {"id": f"job{len(self.started)}"})()


def test_parsing():
    assert parse_at("02:30") == (2, 30) and parse_at("2:05") == (2, 5)
    assert parse_offset("+05:30").utcoffset(None) == timedelta(hours=5, minutes=30)
    assert parse_offset("-0400").utcoffset(None) == -timedelta(hours=4)
    for bad in ("25:00", "2.30", ""):
        with pytest.raises(ValueError):
            parse_at(bad)
    with pytest.raises(ValueError):
        parse_offset("IST")


def test_next_run_today_or_tomorrow():
    now = datetime(2026, 12, 19, 1, 0, tzinfo=IST)
    assert next_run(now, 2, 30) == datetime(2026, 12, 19, 2, 30, tzinfo=IST)
    assert next_run(now.replace(hour=2, minute=30), 2, 30) == datetime(2026, 12, 20, 2, 30, tzinfo=IST)
    assert next_run(now.replace(hour=16), 2, 30) == datetime(2026, 12, 20, 2, 30, tzinfo=IST)


def clock(start):
    t = {"now": start}

    def now():
        return t["now"]

    def wait(seconds, stop_after=3):
        t["now"] += timedelta(seconds=seconds)
        t["waits"] = t.get("waits", 0) + 1
        return t["waits"] > stop_after            # True = stop the loop
    return t, now, wait


def test_loop_fires_once_a_day_as_schedule():
    t, now, wait = clock(datetime(2026, 12, 19, 16, 0, tzinfo=IST))
    r = Runner()
    d = DailyRefresh(r, "02:30", "+05:30", "full", now=now, wait=lambda s: wait(s, stop_after=2))
    d.loop()
    assert r.started == [("full", "schedule"), ("full", "schedule")]
    assert d.last["at"].startswith("2026-12-21T02:30")             # 2nd run the next night; the 3rd wait stops
    assert d.last["result"] == "started" and d.view()["daily_at"] == "02:30"


def test_busy_retries_every_15_minutes():
    t, now, wait = clock(datetime(2026, 12, 19, 2, 0, tzinfo=IST))
    r = Runner(busy_times=2)
    d = DailyRefresh(r, "02:30", now=now, wait=lambda s: wait(s, stop_after=3))
    d.loop()
    assert r.started == [("full", "schedule")]
    assert d.last["at"].startswith("2026-12-19T03:00")             # 02:30 busy, 02:45 busy, 03:00 started
    assert d.next_at == datetime(2026, 12, 20, 2, 30, tzinfo=IST)


def test_from_env():
    assert from_env(Runner(), {}) is None
    assert from_env(Runner(), {"REFRESH_DAILY_AT": "03:15"}).view()["preset"] == "full"
    with pytest.raises(ValueError):
        from_env(Runner(), {"REFRESH_DAILY_AT": "03:15", "REFRESH_PRESET": "everything"})