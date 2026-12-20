# AU Bank website assistant (UC1 - AI Discovery, Conversational Search)

Grounded, cited answers to customer questions about AU Small Finance Bank, **only from the bank's own public website
and PDFs** - in English, Hindi and Hinglish, by text or voice, embeddable on any page as a chat button or a search bar.

- Every answer cites its sources with their effective date; figures are checked against the sources in code before
  the answer is shown (unverified text is never displayed).
- Personal data (account, card, Aadhaar, PAN, phone, email, UPI, OTP) is masked before it reaches the model, logs or
  storage. No investment advice; account actions are handed to the official channel.
- Prompt-injection and fraud attempts are blocked in code first, then by the model's rules.
- The index refreshes daily; a failed refresh never replaces the working index.
- Cloud-agnostic: runs locally on Docker with free providers; on AWS with Bedrock, RDS and ECS by configuration
  (docs/AWS.md).

**Live demo:** https://steps-potter-correction-curves.trycloudflare.com/demo/ - served from my PC through a Cloudflare
tunnel (HTTPS), answers by Gemini Flash on the Dec 6 snapshot; available while the PC is on. Video: see the submission.

## How it works

```
website + PDFs --crawl--> extract (HTML tables, PDFs, OCR) --> chunks with headers --> embeddings --> index version N
                                                                                     (checked, then activated)
question --> understand (mask PII, language, guard, rewrite) --> route --> hybrid search --> generate --> verify --> answer
                                                                (FAQ/fixed)  (meaning + keywords        (numbers/dates   + sources
                                                                              + rate tables, RRF)        vs sources;     + follow-ups
                                                                                                         retry/repair)
```
The answer pipeline is a LangGraph state graph (`core/assistant/graph.py`, diagram `docs/pipeline.mmd`).

| Folder | What |
|---|---|
| `core/` | settings, providers (Groq, Gemini, Bedrock, stubs), key pools, search and ranking, guards, prompts, answer pipeline |
| `ingest/` | discover, crawl, PDFs (text + OCR), dedup, chunk, embed, activate, refresh, conflict/stale report |
| `api/` | HTTP API, admin API, jobs, daily scheduler, security monitor |
| `widget/` | `<au-assistant>` web component (script tag or npm), voice in and out |
| `admin/` | admin console (refresh jobs, crawl failures, feedback, prompt versions, security) |
| `eval/` | question bank (340), red team (55), runner, LLM judge, calibration, load test, `all_answers.xlsx` |
| `config/` | non-secret settings per environment: `dev.env`, `test.env`, `prod.env` |
| `infra/aws/` | CloudFormation: ECS Fargate + ALB, RDS PostgreSQL + pgvector, Secrets Manager, nightly refresh |
| `db/` | schema (PostgreSQL 16 + pgvector) |
| `docs/` | API, runbook, AWS deployment, limitations, results |

## Run locally

Needs Python 3.12, Docker, a Groq key and a Gemini key (free tiers work; see Limitations for capacity).

```powershell
docker compose up -d                         # PostgreSQL + pgvector on port 5433 (Redis optional)
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env                       # fill in: GROQ_API_KEYS, GEMINI_API_KEYS, POSTGRES_PASSWORD, ADMIN_API_KEY
python scripts/check_setup.py --keys         # checks database and keys
python -m ingest.refresh full                # first index: discover, crawl, PDFs, chunk, embed, activate (~1 h)
uvicorn api.app:app --port 8000
```
- Demo page with the widget: http://localhost:8000/demo/
- Admin console: http://localhost:8000/admin (key = `ADMIN_API_KEY`)
- API docs (OpenAPI): http://localhost:8000/docs - and docs/API.md
- Terminal chat: `python -m api.ask`

Embed on a page:
```html
<script src="https://YOUR-API/widget/au-assistant.js" defer></script>
<au-assistant api-base="https://YOUR-API"></au-assistant>                     <!-- chat button -->
<au-assistant mode="searchbar" api-base="https://YOUR-API"></au-assistant>    <!-- search bar -->
```
More: widget/README.md.

## Configuration

`APP_ENV` (`dev` | `test` | `prod`) picks `config/<env>.env`. Priority: real environment > `.env` > profile > code
defaults. Secrets only in `.env` (local) or Secrets Manager (AWS). Main settings (all in `.env.example`):

| Setting | Meaning |
|---|---|
| `LLM_PROVIDER`, `LLM_MODEL`, `LLM_FAST_MODEL` | `groq` / `openai` (any OpenAI-compatible) / `bedrock` / `stub`; gpt-oss-120b answers, 20b rewrites |
| `EMBED_PROVIDER`, `EMBED_MODEL`, `EMBED_DIM` | `gemini` (768) / `bedrock` (Cohere multilingual, 1024) / `stub` |
| `GROQ_API_KEYS`, `GEMINI_API_KEYS` | comma-separated; rotated by a key pool that rests rate-limited keys |
| `ADMIN_API_KEY` | required for the admin console |
| `ALLOWED_ORIGINS` | sites allowed to embed the widget |
| `REFRESH_DAILY_AT`, `REFRESH_UTC_OFFSET`, `REFRESH_PRESET` | in-process daily refresh (e.g. `03:00`, `+05:30`, `full`) |
| `ANSWER_THREADS` | answers in progress per process (default 64) |
| `REDIS_URL` | optional shared cache and rate limits |

## Evaluation

```powershell
python -m eval.run --tests eval\bank.json --split dev --pause 20     # answers -> eval/results/<time>/ + all_answers.xlsx
python -m eval.run --tests eval\redteam.json --pause 20              # safety set
python -m eval.combine pack --unjudged                               # batches for the LLM judge (Claude)
python -m eval.combine judge                                         # verdicts into all_answers.xlsx + agreement
python -m eval.combine trust                                         # judge vs your verdicts
python -m eval.calibrate                                             # evidence-threshold calibration
python -m eval.load                                                  # load test, model stubbed (no quota used)
```
Results: docs/results/RESULTS.md. Known limits: docs/LIMITATIONS.md.

## Tests

`python -m pytest -q` - about 440 unit tests (providers with fake clients, masking, language, guards, search and
ranking, slabs, fee matrix, graph, API, admin, jobs, scheduler, voice, eval tools, AWS adapters and template). No
keys or network needed. `ruff check .` for lint.