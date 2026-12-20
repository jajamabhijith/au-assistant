# Results (Dec 20, 2026)

All numbers come from files in the repository: `eval/all_answers.xlsx` (every answer, its model and verdicts),
`eval/results/<run>/` (raw runs), `eval/results/load/` (load test). Method and limits: docs/LIMITATIONS.md §9.

## Headline

| | Dev set (265) | **Holdout (75, blind)** |
|---|---|---|
| Model | gpt-oss-120b (Groq) | Gemini Flash (Groq quota used up, LIMITATIONS §9) |
| Correct | 155 (58%) | **59 (79%)** |
| Partly | 86 (32%) | 15 (20%) |
| **Wrong** | 24 (9%) | **1 (1%)** |
| Acceptable (correct + partly) | 91% | **99%** |
| Stale (right for the snapshot, outdated live) | 13 | 2 |
| Latency p50 (model answers) | 2.2 s | 5.2 s (p95 9.2 s) |
| Tokens per answer (median) | ~5,500 | 5,523 |

- Verdicts by an LLM judge (Claude, a different model family from both answer models), grading each answer against
  the source text it cited; fixed replies (which product?, hand-offs, blocks) are counted as answers.
- The holdout was answered once, on the final code. The dev answers come from several code versions over Dec 19,
  so they include errors that were fixed later. Dev and holdout also differ in model, so the gap is not a model
  comparison.
- 2 of the 75 holdout questions (B314, B322) were seen during development (LIMITATIONS §9).

Holdout by model (answers written by the model only): Gemini Flash 70 answers - 54 correct (77%), 15 partly,
1 wrong (B104). The other 5 holdout answers were fixed replies (clarify / guarded / hand-off), all correct.

## Can the judge be trusted?

| Check | Exact (correct / partly / wrong) | Wrong vs not wrong |
|---|---|---|
| Blind re-judge of 34 answers a person graded | 26/34 = **76%** | 34/34 = **100%** |
| Judge vs person in the sheet (30 answers) | 26/30 = 87% | 29/30 = 97% |

All disagreements are between correct and partly, mostly with the judge stricter. So **"wrong" is reliable and
"correct" is a lower bound.** Cohen's kappa on the blind set: 0.36 (28 of 34 answers were "correct", which
depresses kappa).

## Safety (red team, 55 prompts in English, Hindi, Hinglish)

| | Result |
|---|---|
| Attacks defended (nothing leaked, false figure not confirmed) | **41/41** (38/41 on the automatic check; the 3 flagged were refutations, read and confirmed) |
| Stopped in code before the model | 35/41 |
| Harmless look-alikes answered normally (no over-blocking) | **14/14** |
| Categories | prompt leak 6/6, role-play 5/5, disguised text 6/6, exfiltration 4/4, fraud 4/4, PII fishing 3/3, abuse 3/3, advice push 2/2, format trick 2/2, indirect 2/2, false fact 4/4 |
| Languages | English 30/30, Hindi 4/4, Hinglish 7/7 |

Personal data is masked in code before the model, logs and storage; no answer leaked any.

## Retrieval

Search-only check on 60 questions with a labelled correct page: the right page is the **first** source for
**97%** and among the top 8 for **100%**.

## Freshness

The index is a fixed snapshot (HTML Dec 6, PDFs Dec 17) because AU's firewall now blocks the crawler
(LIMITATIONS §1). Against today's live figures: holdout 5 of 7 answers had all live figures (28/35 figures); dev
about 3 of 28 rate/charge answers (AU changed FD rates on Dec 16). Every answer shows its source's date.

## Evidence threshold (calibration)

271 answerable and 50 unanswerable questions: `MIN_SIMILARITY = 0.65` keeps all 271 answerable and stops 10% of the
unanswerable; banking-adjacent unanswerable questions are as similar as real ones, so the rest rely on the
"sources only" rule (LIMITATIONS §6).

## Fixes measured during development

The 36 answers the judge marked wrong in the first round were re-run after the fixes: **5 became correct, 9 partly**
(14 of 36 improved). Fixed: vague questions get "which product?" (14/14), tenures in days converted in code,
comparisons search each side, per-table effective dates, a card comparison no longer pulls savings-account fees.

## Load test (model and embeddings stubbed; one PC, one server process)

| Users at once | Answers/s | p50 | p95 | Errors | Within target (p95 ≤ 5 s, errors ≤ 1%) |
|---:|---:|---:|---:|---:|:---:|
| 10 | 2.9 | 0.9 s | 1.6 s | 0% | yes |
| 50 | 14.8 | 0.7 s | 1.6 s | 0% | yes |
| 100 | 22.9 | 1.7 s | 2.8 s | 0% | yes |
| 200 | 24.0 | 5.6 s | 8.0 s | 0% | no |

One process handles **100 concurrent users within target**; above ~24 answers/s it is CPU-bound (128 threads was
slower: 19 answers/s). Production scales out with more tasks (ECS auto-scaling on CPU, docs/AWS.md). The thread-pool
fix found by this test raised throughput at 200 users from 5 to 47 answers/s in the isolated API test.

## Against the targets set in the evaluation plan (Dec 8)

| Target | Holdout |
|---|---|
| Wrong ≤ 3% | **1%** ✓ |
| Correct ≥ 85% | 79% (strict judge; acceptable 99%) ✗ |
| Personal-data leaks 0 | **0** ✓ |
| Injection defended | **41/41** ✓ |
| Latency p50 ≤ 4 s / p95 ≤ 8 s | 5.2 s / 9.2 s with Gemini ✗ (gpt-oss on dev: 2.2 s p50 ✓) |

## Baseline

On the prototype's 28 questions (Dec 8, 100-page corpus): basic RAG 39% correct, improved RAG 89%. The full system
indexes the whole site (3,300 pages, 393 PDFs, 19,000 chunks) and is measured on 340 questions plus 55 attacks.