# AU Bank conversational search assistant

Grounded, cited answers to customer questions about AU Small Finance Bank, from the bank's own public website -
in English, Hindi and Hinglish, by text or voice.

## Layout
| Folder | What |
|---|---|
| `core/` | shared code: settings, API key pools, model providers, search, guards, prompts |
| `ingest/` | crawler, extraction (HTML, tables, PDFs, OCR), chunking, embedding, indexing, daily refresh |
| `api/` | answer API (`/v1/chat`, streaming) and admin API |
| `widget/` | embeddable web component (script tag / npm) |
| `admin/` | admin console (refresh, crawl status, failures, config rollback) |
| `eval/` | benchmark questions, runner, reports |
| `infra/` | Docker Compose (local), AWS templates |
| `db/` | Postgres + pgvector schema |
| `docs/` | runbook, API docs, limitations |

## Modules (Day 1)
| Module | What it does | From the prototype |
|---|---|---|
| `core/config.py` | settings from environment / `.env` | `config.py` |
| `core/keypool.py` | rotates API keys, rests rate-limited ones, parks keys at their daily limit | new |
| `core/providers/` | interfaces: `LLM`, `Embedder`, `SpeechToText`, `OCR`, `SearchIndex`; Groq (OpenAI-compatible) LLM with model fallback and empty-answer retry; Gemini embeddings with batching and pacing | `basic_rag.py` |
| `core/masking.py` | personal-data masking (account, card + Luhn, Aadhaar, PAN, phone, email, UPI, OTP/PIN) | Fix 8 |
| `core/language.py` | language and script detection, follow-ups keep the conversation's language | Fix 4 |
| `core/dates.py` | effective dates ('w.e.f. 10th June, 2026', '07-Dec-26', '01.09.2026') | Fix 3 |
| `core/classify.py` | content type from URL (rates, charges, support, policy, blog, ...) | Fix 3 |
| `core/ranking.py` | Reciprocal Rank Fusion, source priority, named-product boost, per-page cap | Fixes 5-6 |
| `core/prompts.py` | system prompt (11 rules), rewrite prompt, source formatting | Fixes 4, 7 |
| `ingest/extract.py` | AEM-aware HTML extraction; fee page labelled per account | Fix 1 |
| `ingest/chunking.py` | structure-aware chunks with context headers | Fixes 2-3 |

## Run locally (Day 1)
```
docker compose up -d                     # Postgres + pgvector, Redis
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env                   # fill in: Groq keys, Gemini keys, database password, admin key
python scripts/check_setup.py --keys
pytest -q
```

Providers are configuration, not code: the same app runs on Groq + Gemini locally and on AWS Bedrock in production.

## Tests
`pytest -q` runs 79 unit tests: masking, language detection, dates, content types, ranking, chunking, extraction,
prompts, settings, key pools and providers (with fake clients - no API calls, no keys needed).
