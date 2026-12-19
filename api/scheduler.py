"""
Daily refresh (Dec 19): the full refresh (sitemaps -> crawl -> PDFs -> dedup -> chunk -> embed -> activate) runs by
itself every 24 hours, so the assistant never answers from pages older than a day.

    REFRESH_DAILY_AT=02:30          local time of the daily run (empty = no schedule)
    REFRESH_UTC_OFFSET=+05:30       the time zone of REFRESH_DAILY_AT (India by default; no tz database needed)
    REFRESH_PRESET=full             which refresh to run (see api.jobs.PRESETS)

It uses the same JobRunner as the admin console, so the same safety holds: one job at a time, a PostgreSQL lock
across API instances (only one instance runs it), a failed step never touches the active index. If a job is
already running at that time, it tries again every 15 minutes for up to 4 hours.
Production: an AWS EventBridge schedule starts the same refresh task instead (infra/), and REFRESH_DAILY_AT is
left empty in the API.
"""

import re
import threading
from datetime import datetime, timedelta, timezone

from api.jobs import PRESETS, JobBusy

RETRY_EVERY_S = 15 * 60
RETRY_FOR_S = 4 * 3600


def parse_offset(text: str) -> timezone:
    """'+05:30' -> UTC+05:30. Raises ValueError for anything else."""
    m = re.fullmatch(r"([+-])(\d{1,2}):?(\d{2})", (text or "").strip())
    if not m:
        raise ValueError(f"REFRESH_UTC_OFFSET must look like +05:30, not {text!r}")
    sign = 1 if m.group(1) == "+" else -1
    return timezone(sign * timedelta(hours=int(m.group(2)), minutes=int(m.group(3))))


def parse_at(text: str) -> tuple[int, int]:
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", (text or "").strip())
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        raise ValueError(f"REFRESH_DAILY_AT must look like 02:30, not {text!r}")
    return int(m.group(1)), int(m.group(2))


def next_run(now: datetime, hour: int, minute: int) -> datetime:
    """The next HH:MM strictly after `now`, in now's time zone."""
    at = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return at if at > now else at + timedelta(days=1)


class DailyRefresh:
    def __init__(self, runner, at: str, offset: str = "+05:30", preset: str = "full", log=None,
                 now=None, wait=None):
        if preset not in PRESETS:
            raise ValueError(f"REFRESH_PRESET must be one of {', '.join(PRESETS)}")
        self.runner, self.preset, self.log = runner, preset, log
        self.hour, self.minute = parse_at(at)
        self.tz = parse_offset(offset)
        self._now = now or (lambda: datetime.now(self.tz))
        self._stop = threading.Event()
        self._wait = wait or self._stop.wait            # wait(seconds) -> True when stopping
        self.next_at: datetime | None = None
        self.last: dict = {}
        self._thread: threading.Thread | None = None

    def view(self) -> dict:
        return {"enabled": True, "daily_at": f"{self.hour:02d}:{self.minute:02d}",
                "utc_offset": self.tz.tzname(None), "preset": self.preset,
                "next_at": self.next_at.isoformat() if self.next_at else None, "last": self.last}

    def start(self) -> "DailyRefresh":
        self._thread = threading.Thread(target=self.loop, daemon=True, name="daily-refresh")
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()

    def fire(self) -> bool:
        """Try to start the refresh now. True when started (or given up), False to try again later."""
        when = self._now().isoformat()
        try:
            job = self.runner.start(self.preset, requested_by="schedule")
        except JobBusy as e:
            self.last = {"at": when, "result": f"busy - will retry: {e}"}
            self._event("scheduled_refresh_busy", error=str(e))
            return False
        except Exception as e:                           # never kill the scheduler thread
            self.last = {"at": when, "result": f"could not start: {type(e).__name__}: {str(e)[:160]}"}
            self._event("scheduled_refresh_error", error=str(e)[:160])
            return True
        self.last = {"at": when, "result": "started", "job": job.id}
        self._event("scheduled_refresh_started", job=job.id, preset=self.preset)
        return True

    def loop(self) -> None:
        while not self._stop.is_set():
            self.next_at = next_run(self._now(), self.hour, self.minute)
            if self._wait(max(0.0, (self.next_at - self._now()).total_seconds())):
                return
            waited = 0
            while not self.fire():
                if waited >= RETRY_FOR_S or self._wait(RETRY_EVERY_S):
                    break
                waited += RETRY_EVERY_S

    def _event(self, name: str, **fields) -> None:
        if self.log is not None:
            from api.support import log_event
            log_event(self.log, name, **fields)


def from_env(runner, env: dict, log=None) -> DailyRefresh | None:
    at = (env.get("REFRESH_DAILY_AT") or "").strip()
    if not at:
        return None
    return DailyRefresh(runner, at, env.get("REFRESH_UTC_OFFSET") or "+05:30",
                        (env.get("REFRESH_PRESET") or "full").strip(), log)