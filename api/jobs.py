"""
Background jobs for the admin console (Day 4): refresh the index, check it, roll it back.

A job is a list of ingestion steps, each run as its own process (`python -m ingest.<step> ...`) - exactly the
commands an operator runs by hand, so there is one code path. Output lines are kept (last LOG_LINES) for the
admin page to follow live. A job stops at the first failing step; the active index keeps serving until a new
version passes its activation checks (ingest.activate), so a failed refresh never breaks answers.

Only one job runs at a time: a lock in this process plus a PostgreSQL advisory lock, so two API instances
(or an API and the daily scheduled run) cannot refresh at the same time.
"""

import os
import re
import shlex
import subprocess
import sys
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG_LINES = 3000
KEEP_JOBS = 20
ADVISORY_LOCK = 7742001            # any fixed number; shared with scheduled runs
AU_URL = re.compile(r"^https://(www\.)?au\.bank\.in/\S*$")


def _env_args(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def preset_steps(preset: str, url: str | None = None) -> list[tuple[str, list[str]]]:
    """Step list for a preset. Extra arguments come from the environment (e.g. REFRESH_CRAWL_ARGS="--reuse D:\\AU_Bank"
    locally; empty in production = live crawl)."""
    reindex = [("dedup", []), ("chunk", []), ("embed", ["--fast"]), ("activate", [])]
    if preset == "full":
        return [("discover", shlex.split(_env_args("REFRESH_DISCOVER_ARGS"), posix=os.name != "nt")),
                ("crawl", shlex.split(_env_args("REFRESH_CRAWL_ARGS"), posix=os.name != "nt")),
                ("pdfs", []), *reindex]
    if preset == "reindex":
        return reindex
    if preset == "check":
        return [("activate", ["--check"])]
    if preset == "rollback":
        return [("activate", ["--rollback"])]
    if preset == "maintain":
        return [("activate", ["--maintain"])]
    if preset == "url":
        if not url or not AU_URL.match(url):
            raise ValueError("url must be an https://www.au.bank.in/... address")
        first = ("pdfs", ["--url", url]) if url.lower().split("?")[0].endswith(".pdf") else ("crawl", ["--url", url])
        return [first, *reindex]
    raise ValueError(f"unknown preset '{preset}'")


PRESETS = {
    "full": "Discover, crawl pages and PDFs, then rebuild and activate the index",
    "reindex": "Rebuild and activate the index from the pages already stored (no crawl)",
    "url": "Re-read one page or PDF, then rebuild and activate the index",
    "check": "Run the activation checks on the newest ready index, or the active one if none is waiting (changes nothing)",
    "rollback": "Re-activate the previous index version",
    "maintain": "Vector index upkeep: VACUUM, recall check against an exact search, rebuild the index if needed",
}


@dataclass
class Step:
    name: str
    args: list[str]
    status: str = "pending"          # pending | running | succeeded | failed | skipped | cancelled
    started_at: str | None = None
    finished_at: str | None = None
    exit_code: int | None = None


@dataclass
class Job:
    id: str
    preset: str
    steps: list[Step]
    requested_by: str = "admin"
    status: str = "queued"           # queued | running | succeeded | failed | cancelled
    created_at: str = field(default_factory=lambda: _now())
    finished_at: str | None = None
    log: deque = field(default_factory=lambda: deque(maxlen=LOG_LINES))
    lines_total: int = 0             # all lines ever written (the deque keeps the last LOG_LINES)
    cancel: bool = False
    proc: subprocess.Popen | None = None

    def add(self, line: str) -> None:
        self.log.append(f"{datetime.now().strftime('%H:%M:%S')}  {line.rstrip()}")
        self.lines_total += 1

    def view(self, since: int = 0) -> dict:
        first = self.lines_total - len(self.log)            # number of the oldest line still kept
        lines = list(self.log)[max(0, since - first):]
        return {"id": self.id, "preset": self.preset, "status": self.status, "created_at": self.created_at,
                "finished_at": self.finished_at, "requested_by": self.requested_by,
                "steps": [s.__dict__ for s in self.steps], "log": lines, "next": self.lines_total}


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


PARTIAL_EXIT = 3      # a step that did what it could (site blocked some requests): later steps still run


class JobBusy(RuntimeError):
    pass


class JobRunner:
    """lock_factory: () -> object with .try_lock() -> bool and .unlock(); None = in-process lock only (tests)."""

    def __init__(self, lock_factory=None, python: str = sys.executable, cwd: Path = ROOT, on_finish=None):
        self.jobs: dict[str, Job] = {}
        self.order: deque = deque(maxlen=KEEP_JOBS)
        self._busy = threading.Lock()
        self.lock_factory, self.python, self.cwd, self.on_finish = lock_factory, python, cwd, on_finish

    def running(self) -> Job | None:
        return next((j for j in self.jobs.values() if j.status in ("queued", "running")), None)

    def start(self, preset: str, url: str | None = None, requested_by: str = "admin") -> Job:
        steps = [Step(n, a) for n, a in preset_steps(preset, url)]
        if not self._busy.acquire(blocking=False):
            raise JobBusy("Another job is running.")
        lock = None
        try:
            if self.lock_factory:
                lock = self.lock_factory()
                if not lock.try_lock():
                    raise JobBusy("Another refresh is running (another instance or the scheduled run).")
        except Exception:
            self._busy.release()
            if lock:
                lock.unlock()
            raise
        job = Job(id=uuid.uuid4().hex[:12], preset=preset, steps=steps, requested_by=requested_by)
        self.jobs[job.id] = job
        if len(self.order) == self.order.maxlen:
            self.jobs.pop(self.order[0], None)
        self.order.append(job.id)
        threading.Thread(target=self._run, args=(job, lock), daemon=True, name=f"job-{job.id}").start()
        return job

    def cancel(self, job_id: str) -> bool:
        job = self.jobs.get(job_id)
        if not job or job.status not in ("queued", "running"):
            return False
        job.cancel = True
        if job.proc and job.proc.poll() is None:
            job.proc.terminate()
        return True

    def list(self) -> list[dict]:
        return [{k: v for k, v in self.jobs[i].view().items() if k != "log"} for i in reversed(self.order) if i in self.jobs]

    def _run(self, job: Job, lock) -> None:
        job.status = "running"
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
        try:
            for step in job.steps:
                if job.cancel:
                    step.status = "cancelled"
                    continue
                step.status, step.started_at = "running", _now()
                cmd = [self.python, "-m", f"ingest.{step.name}", *step.args]
                job.add(f"$ python -m ingest.{step.name} {' '.join(step.args)}".rstrip())
                t0 = time.monotonic()
                try:
                    job.proc = subprocess.Popen(cmd, cwd=self.cwd, env=env, stdout=subprocess.PIPE,
                                                stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
                    for line in job.proc.stdout:
                        job.add(line)
                    step.exit_code = job.proc.wait()
                except OSError as e:
                    job.add(f"could not start: {e}")
                    step.exit_code = -1
                step.finished_at = _now()
                if job.cancel:
                    step.status = "cancelled"
                    job.add("cancelled")
                elif step.exit_code == 0:
                    step.status = "succeeded"
                    job.add(f"✓ {step.name} done in {time.monotonic() - t0:.0f}s")
                elif step.exit_code == PARTIAL_EXIT:            # e.g. the site blocked pages: the last good copies stay
                    step.status = "partial"
                    job.add(f"⚠ {step.name} partly done ({time.monotonic() - t0:.0f}s) - the site refused some requests; "
                            "last good copies kept, next steps continue")
                else:
                    step.status = "failed"
                    job.add(f"✗ {step.name} failed (exit {step.exit_code}) - later steps skipped; "
                            "the active index is unchanged")
                    for later in job.steps[job.steps.index(step) + 1:]:
                        later.status = "skipped"
                    break
            job.status = ("cancelled" if job.cancel else
                          "succeeded" if all(s.status == "succeeded" for s in job.steps) else
                          "partial" if all(s.status in ("succeeded", "partial") for s in job.steps) else "failed")
        finally:
            job.proc = None
            job.finished_at = _now()
            if lock:
                lock.unlock()
            self._busy.release()
            if self.on_finish:
                try:
                    self.on_finish(job)
                except Exception:
                    pass


class PgAdvisoryLock:
    """Held on its own connection for the whole job; released by unlock() or when the connection closes."""

    def __init__(self, database_url: str):
        self.url, self.conn = database_url, None

    def try_lock(self) -> bool:
        import psycopg
        self.conn = psycopg.connect(self.url, autocommit=True, connect_timeout=10)
        ok = self.conn.execute("SELECT pg_try_advisory_lock(%s)", (ADVISORY_LOCK,)).fetchone()[0]
        if not ok:
            self.unlock()
        return bool(ok)

    def unlock(self) -> None:
        if self.conn:
            try:
                self.conn.execute("SELECT pg_advisory_unlock(%s)", (ADVISORY_LOCK,))
            except Exception:
                pass
            self.conn.close()
            self.conn = None