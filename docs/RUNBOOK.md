# Runbook

## Daily operation

- **Refresh**: every night (AWS: EventBridge → ECS task `python -m ingest.refresh full`, 03:00 IST; local:
  `REFRESH_DAILY_AT`). Steps: discover → crawl → PDFs → dedup → chunk → embed → activate. A new index version only
  becomes active when its checks pass (complete, size close to the active one, 10 smoke searches, vector recall
  ≥ 90%). Otherwise the previous version keeps serving.
- **Check**: admin console → Overview (last successful crawl / PDF / sitemap run, index version, job status) and
  Security. Exit code of the refresh task: 0 ok (or partial), 1 failed, 2 another job was running.

## Common situations

| Situation | What you see | Do |
|---|---|---|
| Site blocks the crawler (403) | crawl step *partial*, "site refusing" in Crawl failures | Nothing breaks: blocked pages keep their last good copy. Ask the bank's web team to allow-list `CRAWL_USER_AGENT` / the NAT IP (LIMITATIONS §1) |
| Bad answers after a refresh | feedback drops, wrong figures | Admin → Refresh → `rollback` (previous index version), then investigate with `check` |
| A page changed and must be updated now | - | Admin → Refresh → `url` with the page or PDF address |
| Prompt change went wrong | - | Admin → Prompt versions → activate the previous version |
| Model quota used up | answers say the service is busy; Overview shows keys resting | Local: add keys / wait (Groq counts a rolling 24 h). AWS: raise the Bedrock quota |
| Vector search seems weak | - | Admin → Refresh → `maintain` (VACUUM, recall check, rebuild the vector index if low) |
| Refresh job stuck | job running for hours | Admin → Jobs → Cancel; the next run starts clean (database advisory lock) |
| Injection / fraud attempts | Security page, optional webhook (`SECURITY_WEBHOOK_URL`) | Review; repeated sources are rate limited automatically |

## Deploy a new version (AWS)

Build and push the image with a new tag, then update the stack's `ImageUri` (docs/AWS.md). ECS rolls tasks with a
circuit breaker (failed health checks roll back automatically). The schema is applied at start-up (`IF NOT EXISTS`
only, so it is safe to run every time).

## Change the embedding model

A different embedding model needs a new index: set `EMBED_PROVIDER` / `EMBED_MODEL` / `EMBED_DIM`, run
`python -m ingest.refresh reindex`; activation switches only when the new version passes its checks.

## Evaluation and capacity checks

- Benchmark: `python -m eval.run ...` then the LLM judge (README → Evaluation).
- Load test (no model quota used): `python -m eval.load` → `eval/results/load/`.
- Evidence threshold: `python -m eval.calibrate` after big content changes.

## Backups

RDS automated backups (7 days) and a snapshot on stack deletion. Index versions are kept (rollback); page versions
are kept for audit.