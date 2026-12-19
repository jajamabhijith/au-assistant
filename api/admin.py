"""
Admin API (Day 4) - every route needs the header  X-Admin-Key: <ADMIN_API_KEY>.

GET  /admin/status                       index, last crawl / last success, counts, running job, model keys, feedback
GET  /admin/crawl/runs                   recent crawl runs (discover, pages, PDFs)
GET  /admin/crawl/failures               URLs that failed (latest first), optionally for one run
GET  /admin/index/versions               index versions and their status
POST /admin/refresh                      start a job: {"preset": "full|reindex|url|check|rollback", "url": "..."}
GET  /admin/jobs                         recent jobs
GET  /admin/jobs/{id}?since=N            one job with its log lines from N (poll it to follow live)
POST /admin/jobs/{id}/cancel             stop a running job (the active index is never touched mid-way)
GET  /admin/config/system_prompt         prompt versions ("code" = built-in) and which one is active
POST /admin/config/system_prompt         save a new version {"text": "...", "note": "...", "activate": false}
POST /admin/config/system_prompt/{v}/activate   switch to version v ("code" = back to built-in) - the rollback
GET  /admin/security                     security events (injection, abuse, rate limits, wrong admin keys, risky data)
GET  /admin/feedback                     recent feedback (helpful or not), with the masked question and answer
GET  /admin/report                       conflict and stale report (Day 4, step 7)

Without ADMIN_API_KEY set, the admin API answers 503 (disabled) - it is never open by default.
"""

import asyncio
import hmac
import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from api.jobs import PRESETS, JobBusy, JobRunner, PgAdvisoryLock
from api.support import log_event

PROMPT_NAME = "system_prompt"
MAX_PROMPT_CHARS = 20_000


class RefreshRequest(BaseModel):
    preset: Literal["full", "reindex", "url", "check", "rollback", "maintain"] = "full"
    url: str | None = Field(None, description="for preset 'url': one https://www.au.bank.in/... page or PDF")


class PromptVersion(BaseModel):
    text: str = Field(..., min_length=200, max_length=MAX_PROMPT_CHARS)
    note: str | None = Field(None, max_length=300)
    activate: bool = False


def require_admin(request: Request) -> str:
    key = getattr(request.app.state.settings, "admin_api_key", "") or ""
    if not key:
        raise HTTPException(503, detail="Admin API disabled: set ADMIN_API_KEY.")
    given = request.headers.get("X-Admin-Key", "")
    if not hmac.compare_digest(given.encode(), key.encode()):
        log_event(request.app.state.log, "admin_denied", path=request.url.path)
        sec = getattr(request.app.state, "security", None)
        if sec:
            cid = request.app.state.client_id(request) if hasattr(request.app.state, "client_id") else "unknown"
            sec.record("admin_denied", cid, detail=f"{request.method} {request.url.path}")
        raise HTTPException(401, detail="Missing or wrong X-Admin-Key.")
    return "admin"


def make_runner(settings, on_finish=None) -> JobRunner:
    url = getattr(settings, "database_url", None)
    return JobRunner(lock_factory=(lambda: PgAdvisoryLock(url)) if url else None, on_finish=on_finish)


def prompt_loader(connect):
    """For core.answering.prompts.set_prompt_loader: the active DB version, or None (= built-in)."""
    def load():
        with connect() as conn:
            row = conn.execute("SELECT version, body FROM config_versions WHERE name = %s AND active "
                               "ORDER BY version DESC LIMIT 1", (PROMPT_NAME,)).fetchone()
        if not row:
            return None
        body = row[1] if isinstance(row[1], dict) else json.loads(row[1])
        return f"v{row[0]}", body.get("text")
    return load


def rows(cur) -> list[dict]:
    cols = [d.name for d in cur.description]
    return [dict(zip(cols, r, strict=True)) for r in cur.fetchall()]


def make_admin_router() -> APIRouter:
    r = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

    def db(request: Request):
        return request.app.state.db_connect()

    async def query(request: Request, fn):
        def work():
            with db(request) as conn:
                return fn(conn)
        return await asyncio.to_thread(work)

    # ---------- status ----------
    @r.get("/status")
    async def status(request: Request):
        """Everything an operator checks first."""
        def fn(conn):
            out = {}
            out["index"] = rows(conn.execute(
                "SELECT id, status, chunks, embed_model, created_at FROM index_versions "
                "WHERE status IN ('active', 'ready', 'building') ORDER BY id DESC LIMIT 3"))
            out["last_run"] = rows(conn.execute(
                "SELECT id, kind, status, started_at, finished_at, urls_total, urls_fetched, urls_changed, "
                "urls_unchanged, urls_removed, urls_failed FROM crawl_runs ORDER BY id DESC LIMIT 1"))
            out["last_success"] = rows(conn.execute(
                "SELECT kind, max(finished_at) AS finished_at FROM crawl_runs WHERE status = 'succeeded' GROUP BY kind"))
            out["pages"] = rows(conn.execute(
                "SELECT kind, scope, count(*) AS n, count(*) FILTER (WHERE removed_at IS NOT NULL) AS removed, "
                "count(*) FILTER (WHERE canonical_url IS NOT NULL) AS duplicates FROM pages GROUP BY kind, scope "
                "ORDER BY kind, scope"))
            out["answers_24h"] = rows(conn.execute(
                "SELECT status, count(*) AS n, round(avg(latency_ms)) AS avg_ms FROM messages "
                "WHERE role = 'assistant' AND at > now() - interval '24 hours' GROUP BY status ORDER BY n DESC"))
            out["feedback_7d"] = rows(conn.execute(
                "SELECT count(*) FILTER (WHERE helpful) AS helpful, count(*) FILTER (WHERE NOT helpful) AS not_helpful "
                "FROM feedback WHERE at > now() - interval '7 days'"))[0]
            out["security_24h"] = rows(conn.execute(
                "SELECT kind, severity, count(*) AS n FROM security_events WHERE at > now() - interval '24 hours' "
                "GROUP BY kind, severity ORDER BY kind, severity"))
            out["errors_last_run"] = conn.execute(
                "SELECT count(*) FROM crawl_errors WHERE crawl_run_id = (SELECT max(id) FROM crawl_runs)").fetchone()[0]
            return out
        out = await query(request, fn)
        app = request.app
        job = app.state.jobs.running()
        out["job"] = job.view()["status"] if job else None
        out["running_job"] = {k: v for k, v in job.view().items() if k != "log"} if job else None
        llm = getattr(app.state.assistant, "llm", None)
        pools = getattr(llm, "pools", None) or {}
        out["model_keys"] = {m: p.status() for m, p in pools.items()}
        from core.answering.prompts import active_system_prompt
        out["prompt_version"] = active_system_prompt()[1]
        out["presets"] = PRESETS
        sched = getattr(app.state, "scheduler", None)
        out["schedule"] = sched.view() if sched else {"enabled": False}
        return out

    # ---------- crawl ----------
    @r.get("/crawl/runs")
    async def crawl_runs(request: Request, limit: int = 20):
        return await query(request, lambda c: rows(c.execute(
            "SELECT * FROM crawl_runs ORDER BY id DESC LIMIT %s", (min(limit, 200),))))

    @r.get("/crawl/failures")
    async def crawl_failures(request: Request, run_id: int | None = None, limit: int = 100):
        sql = ("SELECT e.id, e.crawl_run_id, r.kind, e.url, e.http_status, e.error, e.at FROM crawl_errors e "
               "LEFT JOIN crawl_runs r ON r.id = e.crawl_run_id "
               + ("WHERE e.crawl_run_id = %s " if run_id else "") + "ORDER BY e.id DESC LIMIT %s")
        args = (run_id, min(limit, 1000)) if run_id else (min(limit, 1000),)
        return await query(request, lambda c: rows(c.execute(sql, args)))

    @r.get("/index/versions")
    async def index_versions(request: Request):
        return await query(request, lambda c: rows(c.execute(
            "SELECT id, status, chunks, embed_model, embed_dim, created_at, notes FROM index_versions ORDER BY id DESC LIMIT 20")))

    # ---------- jobs ----------
    @r.post("/refresh", status_code=202)
    async def refresh(req: RefreshRequest, request: Request):
        """Start a background job. 409 if one is already running."""
        try:
            job = request.app.state.jobs.start(req.preset, req.url)
        except ValueError as e:
            raise HTTPException(422, detail=str(e)) from e
        except JobBusy as e:
            raise HTTPException(409, detail=str(e)) from e
        log_event(request.app.state.log, "admin_job", job=job.id, preset=req.preset)
        return job.view()

    @r.get("/jobs")
    async def jobs(request: Request):
        return request.app.state.jobs.list()

    @r.get("/jobs/{job_id}")
    async def job(job_id: str, request: Request, since: int = 0):
        j = request.app.state.jobs.jobs.get(job_id)
        if not j:
            raise HTTPException(404, detail="Unknown job")
        return j.view(since)

    @r.post("/jobs/{job_id}/cancel")
    async def cancel(job_id: str, request: Request):
        if not request.app.state.jobs.cancel(job_id):
            raise HTTPException(409, detail="Job is not running")
        log_event(request.app.state.log, "admin_job_cancel", job=job_id)
        return {"ok": True}

    # ---------- prompt versions ----------
    @r.get(f"/config/{PROMPT_NAME}")
    async def prompt_versions(request: Request):
        from core.answering.prompts import SYSTEM_PROMPT, active_system_prompt

        def fn(conn):
            return rows(conn.execute(
                "SELECT version, active, created_at, created_by, body->>'note' AS note, length(body->>'text') AS chars "
                "FROM config_versions WHERE name = %s ORDER BY version DESC", (PROMPT_NAME,)))
        versions = await query(request, fn)
        text, active = active_system_prompt()
        return {"active": active, "active_text": text,
                "versions": [{"version": "code", "note": "built-in (in the code)", "chars": len(SYSTEM_PROMPT),
                              "active": active == "code"}] + versions}

    @r.post(f"/config/{PROMPT_NAME}", status_code=201)
    async def new_prompt(req: PromptVersion, request: Request):
        from core.answering.prompts import prompt_problems
        problems = prompt_problems(req.text)
        if problems:
            _security(request, "prompt_rejected", "; ".join(problems)[:200])
            raise HTTPException(422, detail="Not saved: " + "; ".join(problems))

        def fn(conn):
            v = conn.execute("SELECT coalesce(max(version), 0) + 1 FROM config_versions WHERE name = %s",
                             (PROMPT_NAME,)).fetchone()[0]
            if req.activate:
                conn.execute("UPDATE config_versions SET active = false WHERE name = %s", (PROMPT_NAME,))
            conn.execute("INSERT INTO config_versions (name, version, body, active, created_by) VALUES (%s, %s, %s, %s, %s)",
                         (PROMPT_NAME, v, json.dumps({"text": req.text, "note": req.note}), req.activate, "admin"))
            conn.commit()
            return v
        v = await query(request, fn)
        _refresh_prompt()
        log_event(request.app.state.log, "admin_prompt_saved", version=v, activated=req.activate)
        _security(request, "prompt_activated" if req.activate else "prompt_saved",
                  f"version v{v} saved" + (" and activated" if req.activate else "") + (f": {req.note}" if req.note else ""))
        return {"version": v, "active": req.activate}

    @r.post(f"/config/{PROMPT_NAME}/{{version}}/activate")
    async def activate_prompt(version: str, request: Request):
        """'code' = the built-in prompt (rollback of every saved version)."""
        def fn(conn):
            if version != "code":
                if not version.isdigit() or not conn.execute(
                        "SELECT 1 FROM config_versions WHERE name = %s AND version = %s", (PROMPT_NAME, int(version))).fetchone():
                    return False
            conn.execute("UPDATE config_versions SET active = false WHERE name = %s", (PROMPT_NAME,))
            if version != "code":
                conn.execute("UPDATE config_versions SET active = true WHERE name = %s AND version = %s",
                             (PROMPT_NAME, int(version)))
            conn.commit()
            return True
        if not await query(request, fn):
            raise HTTPException(404, detail="Unknown version")
        _refresh_prompt()
        log_event(request.app.state.log, "admin_prompt_activated", version=version)
        _security(request, "prompt_activated", f"version {version} activated")
        return {"active": version}

    # ---------- conflict and stale report ----------
    @r.get("/report")
    async def report(request: Request, days: int = 14):
        """Rate conflicts, older rate tables, recent changes, freshness, suspicious page text (ingest/report.py)."""
        from ingest.report import build_report
        return await query(request, lambda c: build_report(c, max(1, min(days, 365))))

    # ---------- security ----------
    @r.get("/security")
    async def security(request: Request, kind: str | None = None, severity: str | None = None, limit: int = 200):
        where, args = [], []
        if kind:
            where.append("kind = %s")
            args.append(kind)
        if severity:
            where.append("severity = %s")
            args.append(severity)
        sql = ("SELECT id, at, kind, severity, client_hash, session_prefix, detail, text_masked FROM security_events "
               + (("WHERE " + " AND ".join(where) + " ") if where else "") + "ORDER BY id DESC LIMIT %s")
        return await query(request, lambda c: rows(c.execute(sql, (*args, min(limit, 1000)))))

    # ---------- feedback ----------
    @r.get("/feedback")
    async def feedback(request: Request, helpful: bool | None = None, limit: int = 50):
        sql = ("SELECT f.id, f.at, f.helpful, f.comment_masked, a.id AS message_id, a.status, a.route, a.language, "
               "a.text_masked AS answer, a.sources, "
               "(SELECT u.text_masked FROM messages u WHERE u.conversation_id = a.conversation_id AND u.role = 'user' "
               " AND u.id < a.id ORDER BY u.id DESC LIMIT 1) AS question "
               "FROM feedback f JOIN messages a ON a.id = f.message_id "
               + ("WHERE f.helpful = %s " if helpful is not None else "") + "ORDER BY f.id DESC LIMIT %s")
        args = (helpful, min(limit, 500)) if helpful is not None else (min(limit, 500),)
        return await query(request, lambda c: rows(c.execute(sql, args)))

    return r


def _security(request: Request, kind: str, detail: str) -> None:
    sec = getattr(request.app.state, "security", None)
    if sec:
        cid = request.app.state.client_id(request) if hasattr(request.app.state, "client_id") else "unknown"
        sec.record(kind, cid, detail=detail)


def _refresh_prompt() -> None:
    from core.answering.prompts import refresh_prompt
    refresh_prompt()