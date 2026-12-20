# API

Base URL: `http://localhost:8000` locally, the load balancer URL on AWS. Interactive OpenAPI docs at `/docs`.
All responses carry `X-Request-ID`. Errors: `{"error": "...", "request_id": "..."}`, never a stack trace.
Limits: per-client rate limit (429 with `Retry-After`), 16 KB request body (2 MB for audio), a timeout per answer.
CORS: only `ALLOWED_ORIGINS`.

## POST /v1/chat - one answer

```json
{"message": "What is the FD interest rate for senior citizens?", "session_id": null, "channel": "web"}
```
`session_id`: from an earlier response, to continue a conversation (follow-ups like "and for 2 years?").
`channel`: `web` | `voice` | `api`.

Response:
```json
{
  "session_id": "6f1c...", "message_id": 812,
  "answer": "For senior citizens, AU's FD rates are ... [S1]\n\n**Effective date:** 1 September 2026",
  "status": "answered", "route": "answer", "language": "english",
  "sources": [{"n": 1, "title": "Fixed Deposit Interest Rates", "url": "https://www.au.bank.in/...", "date": "2026-09-01",
               "date_kind": "effective"}],
  "follow_ups": ["What is the rate for 2 years?"], "actions": [{"label": "Open an FD", "url": "https://..."}],
  "index_version": 10, "cached": false, "latency_ms": 2140
}
```
`status`: `answered` | `not_found` (the site does not cover it) | `clarify` (which product?) | `guarded` (injection,
fraud, abuse) | `personal` (account-specific: official channel) | `no_advice` | `out_of_scope` | `unverified` |
`greeting` | `error`.

## POST /v1/chat/stream - the same, as Server-Sent Events

Body as `/v1/chat`. Events: `step` (`{"node": "search", "label": "Searching AU Bank's website"}`) while the pipeline
runs, then one `answer` event (the full response above), then `done`. The answer text is sent only after the
number/date check.

## POST /v1/feedback

```json
{"message_id": 812, "helpful": false, "comment": "rate looks old"}
```
One record per answer: a new vote or comment updates it.

## POST /v1/voice/transcribe?language=hindi

Raw audio body (`audio/webm`, `audio/ogg`, `audio/wav`, `audio/mpeg`, `audio/mp4`), up to 2 MB / 30 s.
Response `{"text": "..."}`. The audio is not stored and the text is not logged. 503 when speech-to-text is off
(the widget then uses the browser's own recognition).

## GET /v1/config?language=english

Widget settings: interface text, suggested questions, guided journeys, `features.voice`.

## GET /health, GET /ready

`/health`: the process is up. `/ready`: database reachable, an index version active, model keys configured
(not needed for Bedrock) - 503 otherwise.

## Admin API (`X-Admin-Key` header)

| Method | Path | What |
|---|---|---|
| GET | `/admin/status` | index, last crawl / PDF / sitemap run, answers 24 h, feedback, prompt version, job, key status, daily schedule |
| GET | `/admin/crawl/runs`, `/admin/crawl/failures` | crawl history and failed URLs |
| GET | `/admin/index/versions` | index versions and which is active |
| POST | `/admin/refresh` | start a job: `{"preset": "full" \| "reindex" \| "url" \| "check" \| "rollback" \| "maintain", "url": "..."}` (202) |
| GET | `/admin/jobs`, `/admin/jobs/{id}` | jobs and live log |
| POST | `/admin/jobs/{id}/cancel` | cancel a running job |
| GET / POST | `/admin/config/system_prompt` | prompt versions / save a new one |
| POST | `/admin/config/system_prompt/{version}/activate` | activate (or roll back to) a version |
| GET | `/admin/report` | conflicts and stale pages |
| GET | `/admin/security` | security events (injection, fraud, PII, rate limits) |
| GET | `/admin/feedback` | feedback with comments |