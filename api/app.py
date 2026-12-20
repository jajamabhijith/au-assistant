"""
AU Bank assistant - HTTP API (Day 3, step 7).

    uvicorn api.app:app --reload --port 8000          # local
    open http://localhost:8000/docs                     # interactive OpenAPI docs

POST /v1/chat            one answer (JSON)
POST /v1/chat/stream     Server-Sent Events: 'step' events while the graph runs (understand, search, generate,
                         verify ...), then one 'answer' event with the full verified answer, then 'done'.
                         The answer text is sent only after the number/date check, never unverified.
POST /v1/feedback        helpful yes/no + optional comment for an answer
POST /v1/voice/transcribe  speech to text for the microphone (audio in, text out; audio not stored)
GET  /v1/config          widget settings: interface text, suggested questions, guided journeys (per language)
GET  /widget/...         the embeddable widget (au-assistant.js)
GET  /demo/              a demo host page with the widget embedded
GET  /admin               the admin console page (its data needs the X-Admin-Key)
/admin/...                admin console API (X-Admin-Key header) - see api/admin.py
GET  /health             the process is up
GET  /ready              database reachable, an index version active, model keys configured

Production basics: CORS from ALLOWED_ORIGINS, rate limits per client, request size limit, timeout per answer,
answer cache (same question + language + index version), request id on every response, JSON logs that never
contain the message text, no stack traces to callers.
"""

import asyncio
import json
import mimetypes
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from api.admin import make_admin_router, make_runner, prompt_loader
from api.security import SecurityMonitor, events_for_answer
from api.support import cache_key, code_version, log_event, make_cache_and_limiter, setup_logging
from api.widget_config import widget_config

ROOT = Path(__file__).resolve().parent.parent
# Static file types fixed here: on Windows Python reads them from the registry, where '.js' is often 'text/plain' -
# and with 'nosniff' the browser then refuses to run the widget.
for _ext, _type in ((".js", "text/javascript"), (".mjs", "text/javascript"), (".css", "text/css"),
                    (".html", "text/html"), (".svg", "image/svg+xml"), (".json", "application/json")):
    mimetypes.add_type(_type, _ext)
MAX_CHARS = 1500            # same limit as the guard in core.assistant.understand
MAX_AUDIO_BYTES = 2_000_000                   # ~1 minute of compressed speech
VOICE_TIMEOUT_S = 30.0
AUDIO_TYPES = {"audio/webm", "audio/ogg", "audio/mp4", "audio/m4a", "audio/mpeg", "audio/wav", "audio/x-wav", "audio/wave"}
MAX_BODY_BYTES = 16_000
ANSWER_TIMEOUT_S = float(__import__("os").environ.get("ANSWER_TIMEOUT_S", "45"))   # raise it on a free-tier LLM
CACHEABLE = {"answered", "not_found", "greeting", "out_of_scope", "no_advice"}

STEP_LABELS = {"understand": "Understanding your question", "route": "Choosing how to help",
               "search": "Searching AU Bank's website", "generate": "Writing the answer",
               "verify": "Checking numbers and dates against the sources", "finalize": "Adding sources"}


# ---------------- request / response models (these become the OpenAPI docs) ----------------
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, examples=["What is the FD interest rate for senior citizens?"])
    session_id: str | None = Field(None, description="From an earlier response; omit to start a new conversation")
    channel: Literal["web", "voice", "api"] = "web"


class Source(BaseModel):
    n: int
    title: str
    url: str
    date: str | None = None
    date_kind: str = "checked"


class Action(BaseModel):
    label: str
    url: str
    kind: str = "link"


class ChatResponse(BaseModel):
    session_id: str
    message_id: int | None
    answer: str
    status: str = Field(..., description="answered | not_found | unverified | guarded | error | greeting | personal ...")
    route: str
    language: str
    sources: list[Source] = []
    follow_ups: list[str] = []
    actions: list[Action] = []
    index_version: int | None = None
    cached: bool = False
    latency_ms: int


class FeedbackRequest(BaseModel):
    message_id: int
    helpful: bool
    comment: str | None = Field(None, max_length=1000)


# ---------------- the app ----------------
def answer_threads() -> int:
    """ANSWER_THREADS (default 64): answers in progress at once per server process. Each can hold a database
    connection, so keep it below Postgres max_connections (100 by default) divided by the number of processes."""
    try:
        return max(4, min(int(os.environ.get("ANSWER_THREADS", "64")), 256))
    except ValueError:
        return 64


def create_app(settings=None, assistant=None, store=None, cache=None, limiter=None, db_connect=None,
               jobs=None, stt=None) -> FastAPI:
    """Dependencies can be passed in (tests); otherwise they are built from the settings at start-up."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        nonlocal settings, assistant, store, cache, limiter, db_connect, jobs, stt
        if settings is None:
            from core.config import load_settings
            settings = load_settings()
        app.state.log = setup_logging(settings.log_level)
        # Dec 19 load test: answers run in threads (asyncio.to_thread) that mostly WAIT on the model's API; Python's
        # default pool is only CPU cores + 4 threads, which capped a 2-core server at ~5 answers/s.
        asyncio.get_running_loop().set_default_executor(ThreadPoolExecutor(max_workers=answer_threads(),
                                                                           thread_name_prefix="answer"))
        if assistant is None:
            from core.assistant.pipeline import Assistant
            from core.db import apply_schema, connect
            with connect(settings) as conn:
                apply_schema(conn)
            assistant = Assistant.create(settings)
        if store is None:
            from core.assistant.conversation import ConversationStore
            store = ConversationStore(settings)
        if cache is None or limiter is None:
            c, lim = make_cache_and_limiter(settings.redis_url)
            cache, limiter = cache or c, limiter or lim
        app.state.settings, app.state.assistant, app.state.store = settings, assistant, store
        app.state.cache, app.state.limiter = cache, limiter
        if stt is None and getattr(settings, "stt_provider", ""):
            try:
                from core.providers import make_speech
                stt = make_speech(settings)
            except Exception as e:                                       # no voice is better than no API
                log_event(app.state.log, "voice_unavailable", error=str(e)[:160])
        app.state.stt = stt
        if db_connect is None and getattr(settings, "database_url", None):
            from core.db import connect as _connect
            db_connect = lambda: _connect(settings)                     # noqa: E731
        app.state.db_connect = db_connect
        if db_connect is not None and getattr(settings, "database_url", None):
            from core.answering.prompts import set_prompt_loader
            set_prompt_loader(prompt_loader(db_connect))                # admin-activated prompt versions

        def job_done(job):                                              # a new index may be active: re-check now
            searcher = getattr(app.state.assistant, "searcher", None)
            if searcher is not None and hasattr(searcher, "_version"):
                searcher._version = (0.0, None)
            log_event(app.state.log, "admin_job_done", job=job.id, preset=job.preset, status=job.status)
        app.state.jobs = jobs or make_runner(settings, on_finish=job_done)
        app.state.security = SecurityMonitor(db_connect, os.environ.get("SECURITY_WEBHOOK_URL") or None, app.state.log)
        from api.scheduler import from_env
        app.state.scheduler = from_env(app.state.jobs, os.environ, app.state.log) if db_connect is not None else None
        if app.state.scheduler:                                         # daily refresh (REFRESH_DAILY_AT)
            app.state.scheduler.start()
        log_event(app.state.log, "startup", env=settings.env, redis=bool(settings.redis_url),
                  daily_refresh=app.state.scheduler.view()["daily_at"] if app.state.scheduler else None)
        yield
        if app.state.scheduler:
            app.state.scheduler.stop()

    # production shows customers only the widget: no interactive API docs and no demo page unless asked for
    prod = getattr(settings, "env", os.environ.get("APP_ENV", "dev")) == "prod"
    show_dev_pages = not prod or os.environ.get("SHOW_DEV_PAGES", "") == "1"
    app = FastAPI(title="AU Bank website assistant API", version="1.0",
                  description="Grounded answers about AU Small Finance Bank from its public website, with sources.",
                  lifespan=lifespan, docs_url="/docs" if show_dev_pages else None,
                  redoc_url="/redoc" if show_dev_pages else None,
                  openapi_url="/openapi.json" if show_dev_pages else None)
    origins = (settings.allowed_origins if settings else None) or _origins()
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type", "X-Request-ID"], expose_headers=["X-Request-ID"])

    @app.middleware("http")
    async def basics(request: Request, call_next):
        rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
        request.state.rid, t0 = rid, time.monotonic()
        limit = MAX_AUDIO_BYTES if request.url.path == "/v1/voice/transcribe" else MAX_BODY_BYTES   # audio: its own cap
        if int(request.headers.get("content-length") or 0) > limit:
            return JSONResponse({"error": "request too large", "request_id": rid}, 413, {"X-Request-ID": rid})
        try:
            response = await call_next(request)
        except Exception as e:                                       # never a stack trace to the caller
            log = getattr(request.app.state, "log", None)
            if log:
                log.error("unhandled", extra={"fields": {"request_id": rid, "error": type(e).__name__}})
            response = JSONResponse({"error": "internal error", "request_id": rid}, 500)
        response.headers["X-Request-ID"] = rid
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers.setdefault("Cache-Control", "no-store")   # answers are never cached; /v1/config sets its own
        if request.url.path.startswith("/v1/"):
            log_event(request.app.state.log, "request", request_id=rid, path=request.url.path,
                      status=response.status_code, ms=round((time.monotonic() - t0) * 1000))
        return response

    # ---------------- helpers ----------------
    def client_id(request: Request) -> str:
        fwd = request.headers.get("x-forwarded-for", "")
        return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "unknown")

    def check_rate(request: Request) -> None:
        if getattr(request.app.state.settings, "llm_provider", "") == "stub":   # load test: one client = many users
            return
        ok, wait = request.app.state.limiter.allow(client_id(request))
        if not ok:
            request.app.state.security.record("rate_limit", client_id(request), detail=f"wait {wait}s")
            raise HTTPException(429, detail=f"Too many questions - please wait {wait} seconds.",
                                headers={"Retry-After": str(wait)})

    def session_for(req: ChatRequest) -> tuple[str, list[dict]]:
        st = app.state.store
        if req.session_id and st.exists(req.session_id):
            return req.session_id, st.history(req.session_id)
        return st.start(req.channel), []

    def cached_answer(sid: str, msg: str, history: list[dict]):
        """Only a conversation's first question is cached (follow-ups depend on context)."""
        if history:
            return None, None
        from core.assistant.understand import understand  # cheap: mask + language, no model call
        u0 = understand(msg, [], None)
        if u0.guard:
            return None, None
        version = app.state.assistant.searcher.current_version()
        from core.answering.prompts import active_system_prompt
        key = cache_key(version, u0.language, u0.masked, code=f"{code_version()}:{active_system_prompt()[1]}")
        return app.state.cache.get(key), key

    def payload(sid: str, mid, u, a, cached: bool, ms: int) -> dict:
        return ChatResponse(session_id=sid, message_id=mid, answer=a.text, status=a.status, route=a.route,
                            language=u.language, sources=a.sources, follow_ups=a.follow_ups, actions=a.actions,
                            index_version=a.index_version, cached=cached, latency_ms=ms).model_dump()

    def save_and_cache(sid, u, a, key, ms, client="unknown") -> int | None:
        mid = app.state.store.save_turn(sid, u, a, ms)
        for kind, detail in events_for_answer(u, a):                    # attacks and risky data -> admin
            app.state.security.record(kind, client, sid, detail, u.masked)
        if key and a.status in CACHEABLE:
            app.state.cache.set(key, {"answer": a.__dict__, "u": {"language": u.language, "masked": u.masked}})
        log_event(app.state.log, "answer", session=sid, message_id=mid, status=a.status, route=a.route,
                  language=u.language, sources=len(a.sources), tokens_in=a.tokens_in, tokens_out=a.tokens_out,
                  ms=ms, notes=a.notes[:3], pii=u.pii)
        return mid

    def from_cache(hit: dict):
        from core.answering.answer import Answer
        from core.assistant.understand import understand
        a = Answer(**hit["answer"])
        u = understand(hit["u"]["masked"], [], None)
        return u, a

    def timeout_answer(msg: str):
        from core.answering.answer import Answer
        from core.answering.replies import reply
        from core.assistant.understand import understand
        u = understand(msg, [], None)
        return u, Answer(text=reply("unavailable", u.language), status="error", route="timeout",
                         search_query=u.search_query, notes=["timeout"])

    # ---------------- endpoints ----------------
    @app.post("/v1/chat", response_model=ChatResponse, tags=["chat"])
    async def chat(req: ChatRequest, request: Request):
        """Ask one question. Pass the returned session_id with the next question for follow-ups."""
        check_rate(request)
        t0 = time.monotonic()
        sid, history = await asyncio.to_thread(session_for, req)
        hit, key = await asyncio.to_thread(cached_answer, sid, req.message, history)
        if hit:
            u, a = from_cache(hit)
            ms = round((time.monotonic() - t0) * 1000)
            mid = await asyncio.to_thread(app.state.store.save_turn, sid, u, a, ms)
            return payload(sid, mid, u, a, True, ms)
        try:
            u, a = await asyncio.wait_for(asyncio.to_thread(app.state.assistant.ask, req.message, history),
                                          ANSWER_TIMEOUT_S)
        except TimeoutError:
            u, a = timeout_answer(req.message)
        ms = round((time.monotonic() - t0) * 1000)
        mid = await asyncio.to_thread(save_and_cache, sid, u, a, key, ms, client_id(request))
        return payload(sid, mid, u, a, False, ms)

    @app.post("/v1/chat/stream", tags=["chat"],
              responses={200: {"content": {"text/event-stream": {}},
                               "description": "events: step {node,label} ... answer {ChatResponse} ... done"}})
    async def chat_stream(req: ChatRequest, request: Request):
        """Same as /v1/chat, as Server-Sent Events: progress steps while it works, then the verified answer."""
        check_rate(request)
        t0 = time.monotonic()
        sid, history = await asyncio.to_thread(session_for, req)
        hit, key = await asyncio.to_thread(cached_answer, sid, req.message, history)
        queue: asyncio.Queue = asyncio.Queue()
        loop = asyncio.get_running_loop()

        def work():
            try:
                for kind, value in app.state.assistant.ask_stream(req.message, history):
                    loop.call_soon_threadsafe(queue.put_nowait, (kind, value))
            except Exception as e:                                # never break the stream with a stack trace
                loop.call_soon_threadsafe(queue.put_nowait, ("error", type(e).__name__))

        async def events():
            yield sse("session", {"session_id": sid})
            if hit:
                u, a = from_cache(hit)
                ms = round((time.monotonic() - t0) * 1000)
                mid = await asyncio.to_thread(app.state.store.save_turn, sid, u, a, ms)
                yield sse("answer", payload(sid, mid, u, a, True, ms))
                yield sse("done", {})
                return
            task = asyncio.create_task(asyncio.to_thread(work))
            u = a = None
            deadline = time.monotonic() + ANSWER_TIMEOUT_S
            while True:
                try:
                    kind, value = await asyncio.wait_for(queue.get(), max(0.1, deadline - time.monotonic()))
                except TimeoutError:
                    u, a = timeout_answer(req.message)
                    break
                if kind == "step":
                    if value in STEP_LABELS:
                        yield sse("step", {"node": value, "label": STEP_LABELS[value]})
                elif kind == "result":
                    u, a = value
                    break
                else:
                    u, a = timeout_answer(req.message)
                    a.notes = [f"error: {value}"]
                    break
            ms = round((time.monotonic() - t0) * 1000)
            mid = await asyncio.to_thread(save_and_cache, sid, u, a, key, ms, client_id(request))
            yield sse("answer", payload(sid, mid, u, a, False, ms))
            yield sse("done", {})
            if not task.done():
                task.cancel()

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"})

    @app.post("/v1/feedback", tags=["feedback"])
    async def feedback(req: FeedbackRequest, request: Request):
        """Thumbs up / down on an answer, with an optional comment (personal data is masked before saving).
        One record per answer: sending again (changed vote, or the comment after the vote) updates it."""
        check_rate(request)
        from core.common.masking import mask_pii

        def save():
            from core.db import connect
            with connect(app.state.settings) as conn:
                row = conn.execute("SELECT 1 FROM messages WHERE id = %s AND role = 'assistant'", (req.message_id,)).fetchone()
                if not row:
                    return False
                comment = mask_pii(req.comment)[0] if req.comment else None
                # one record per answer: a changed vote or a later comment updates it (a comment is kept unless
                # a new one is given)
                done = conn.execute("UPDATE feedback SET helpful = %s, comment_masked = coalesce(%s, comment_masked), "
                                    "at = now() WHERE message_id = %s RETURNING id",
                                    (req.helpful, comment, req.message_id)).fetchone()
                if not done:
                    conn.execute("INSERT INTO feedback (message_id, helpful, comment_masked) VALUES (%s, %s, %s)",
                                 (req.message_id, req.helpful, comment))
                conn.commit()
                return True
        if not await asyncio.to_thread(save):
            raise HTTPException(404, detail="Unknown message_id")
        log_event(app.state.log, "feedback", message_id=req.message_id, helpful=req.helpful)
        return {"ok": True}

    @app.post("/v1/voice/transcribe", tags=["voice"])
    async def transcribe(request: Request, language: Literal["english", "hindi", "hinglish"] = "english"):
        """Speech to text for the widget's microphone. Body: the recorded audio itself (at most 2 MB, about a
        minute), Content-Type audio/webm, ogg, mp4, mpeg or wav. The audio is not stored; the text comes back and
        the widget sends it to /v1/chat like typed text (where personal data is masked as usual)."""
        check_rate(request)
        stt_ = request.app.state.stt
        if stt_ is None:
            raise HTTPException(503, detail="Voice input is not available - please type your question.")
        mime = (request.headers.get("content-type") or "").split(";")[0].strip().lower()
        if mime not in AUDIO_TYPES:
            raise HTTPException(415, detail="Send the recording as audio/webm, ogg, mp4, mpeg or wav.")
        audio = bytearray()
        async for part in request.stream():
            audio += part
            if len(audio) > MAX_AUDIO_BYTES:
                raise HTTPException(413, detail="The recording is too long - please keep it under a minute.")
        if len(audio) < 1000:
            raise HTTPException(400, detail="The recording is empty - please try again.")
        t0 = time.monotonic()
        try:
            text = await asyncio.wait_for(asyncio.to_thread(stt_.transcribe, bytes(audio), mime, language),
                                          timeout=VOICE_TIMEOUT_S)
        except Exception as e:
            log_event(app.state.log, "voice_failed", error=f"{type(e).__name__}: {str(e)[:500]}", bytes=len(audio))
            raise HTTPException(502, detail="Couldn't convert the speech - please try again or type.") from None
        log_event(app.state.log, "voice", bytes=len(audio), chars=len(text), language=language,
                  ms=int((time.monotonic() - t0) * 1000))                    # never the text itself
        return {"text": text[:MAX_CHARS]}

    @app.get("/v1/config", tags=["widget"])
    async def config(request: Request, language: Literal["english", "hindi", "hinglish"] = "english"):
        """Widget settings for one interface language: text, suggested questions, guided journeys, limits."""
        voice = getattr(request.app.state, "stt", None) is not None
        return JSONResponse(widget_config(language, MAX_CHARS, voice), headers={"Cache-Control": "public, max-age=60"})

    @app.get("/health", tags=["ops"])
    async def health():
        """Liveness: the process is up."""
        return {"status": "ok"}

    @app.get("/ready", tags=["ops"])
    async def ready():
        """Readiness: database reachable, an index version is active, model keys are configured."""
        checks = {}
        try:
            checks["index_version"] = await asyncio.to_thread(app.state.assistant.searcher.current_version)
            checks["database"] = True
        except Exception as e:
            checks["database"], checks["index_version"] = False, None
            checks["error"] = type(e).__name__
        s = app.state.settings
        keyless = ("bedrock", "stub")                     # IAM role / no external service: no API keys
        checks["llm_keys"] = getattr(s, "llm_provider", "") in keyless or bool(getattr(s, "groq_api_keys", None))
        checks["embedding_keys"] = (getattr(s, "embed_provider", "") in keyless
                                    or bool(getattr(s, "gemini_api_keys", None)))
        ok = checks["database"] and checks["index_version"] is not None and checks["llm_keys"] and checks["embedding_keys"]
        return JSONResponse({"ready": bool(ok), **checks}, 200 if ok else 503)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        return JSONResponse({"error": exc.detail, "request_id": getattr(request.state, "rid", None)},
                            exc.status_code, headers=exc.headers)

    app.state.client_id = client_id
    app.include_router(make_admin_router())

    # admin console page: no data in it (everything comes from /admin/* with the key); strict headers
    ADMIN_HEADERS = {"Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
                                                "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
                     "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"}

    @app.get("/admin", include_in_schema=False)
    @app.get("/admin/", include_in_schema=False)
    async def admin_page():
        page = ROOT / "admin" / "index.html"
        if not page.is_file():
            raise HTTPException(404, detail="Admin console not installed")
        return FileResponse(page, media_type="text/html", headers=ADMIN_HEADERS)

    # static files: the widget script and a demo host page (in production a CDN can serve widget/ instead)
    for path, folder, html in (("/widget", "widget", False), ("/demo", "demo", True), ("/admin-assets", "admin", False)):
        if folder == "demo" and not show_dev_pages:
            continue
        if (ROOT / folder).is_dir():
            app.mount(path, StaticFiles(directory=ROOT / folder, html=html), name=folder)

    return app


def sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"


def _origins() -> list[str]:
    """ALLOWED_ORIGINS from .env / the environment (CORS must be known when the app is built)."""
    try:
        from core.config import load_settings
        return load_settings().allowed_origins or ["http://localhost:8080"]
    except Exception:
        return ["http://localhost:8080"]


app = create_app()