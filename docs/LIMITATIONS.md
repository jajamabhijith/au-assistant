# Known limitations

Honest list of what the prototype does not do (yet), why, and what production does instead.
Sections are added as they are found; the benchmark results report refers to this file.

## 1. Live data: AU's firewall now blocks the crawler (found Dec 19, 2026)

**What happened**

| Date | Sitemap | HTML pages | PDFs |
|---|---|---|---|
| Dec 6–7 (first crawl) | served | served (browser user-agent, 1 request/s) — 3,386 of 3,398 read | served |
| Dec 17 (first console refresh) | **403** | not re-read (saved Dec 6 copies reused) | served — 395 read, 122 changed |
| Dec 19 (live refresh attempt) | 403 | **403 on every page**, with the honest crawler name *and* with the old browser name | **served** (200) |

- AU's `robots.txt` **allows** every crawler (`User-agent: * Allow: /`, only named bad bots and `/sample-homepage`
  are disallowed). The 403 comes from a separate bot-protection layer (firewall/CDN) that verifies well-known
  crawlers (Google, Bing, ClaudeBot…) by their published IP addresses; a new crawler cannot be verified.
- Real consequence: AU changed its FD rates **w.e.f. 16 Dec 2026** (e.g. 15 m 1 d–18 m: 7.00% → 7.25% general,
  7.50% → 7.75% senior). The assistant's copy of the rates page is from Dec 6, so it still answers 7.00% / 7.50%.

**What the system does about it (built Dec 19)**
- The crawler identifies itself honestly (`AU-Website-Assistant-Crawler/1.0`, 1 request/s) and obeys robots.txt.
  The Dec 6 prototype used a browser user-agent; that was removed — it disguised the crawler.
- A refusal (401/403) is never retried; after **10 refusals in a row the crawl stops** (≈10 s instead of hours of
  retries) and the run is recorded as failed with the reason (admin console → Crawl runs / Crawl failures).
- The refresh job **continues with what the site still serves**: the step is marked *partial*, PDFs are downloaded
  live, the index is rebuilt; every blocked page keeps its **last good copy**. The active index is never replaced
  by an empty or broken one.
- **Daily refresh** (`REFRESH_DAILY_AT`, admin card "Daily refresh") runs this automatically every 24 hours.
- The conflict and stale report (`python -m ingest.report`) shows pages not re-read and rate tables that disagree
  (e.g. a fresh PDF vs the old page copy), so staleness is visible, not silent.

**What we did not do, on purpose**
No disguised browsers, automated real browsers, fingerprint spoofing, proxies or IP switching to get past the
firewall. AU switched that protection on; evading a bank's security controls is not acceptable for an assistant
whose job is to be trustworthy, whatever robots.txt says. Routing pages through an AI assistant's own web tool
was also rejected: it returns model-written summaries (tables can be garbled) and served an outdated cached copy.

**Production**
The bank owns both the website and the assistant: it allow-lists the crawler (its name and the AWS egress IPs) in
its bot-protection settings. One configuration entry; no code change (`CRAWL_USER_AGENT`).

**Benchmark consequence**
The benchmark runs on a fixed snapshot — **index v10: HTML pages of Dec 6, PDFs of Dec 17** — for both the dev
and the holdout run. Answers are judged against what the snapshot says. An answer that is right for the snapshot
but outdated on the live site is marked *stale* (counted separately, not as wrong), e.g. B001 (18-month FD:
snapshot 7.00% / 7.50%, live 7.25% / 7.75% since Dec 16).

## 2. Pages AU added after Dec 6 are not known

The sitemap is refused (403), so the URL list comes from the saved Dec 6 sitemaps. Changed pages and new PDFs
linked from known pages are found; brand-new pages are not. Production: allow-listing fixes this too.

## 3. AU sub-sites

`sr.au.bank.in`, `vbsr.au.bank.in` and `offers.au.bank.in` refuse automated requests (403) since Dec 6. 17 pages
that redirect there are answered with a link to the sub-site, not with its content.

## 4. No rate history before Dec 6

Every version of every page is kept from the first crawl on (`page_versions`), but only the latest version is
indexed and answered from. A question like "What FD rate did AU offer in 2024?" gets the current rates with their
effective date, not history: the bank's website itself does not publish old rate tables, and versions before
Dec 6, 2026 were never captured. The stored versions are kept for audit (what did the assistant know, and when).

## 5. Answers can be stale on the live site

Because of §1, the benchmark and the demo use the Dec 6 snapshot. Of 28 rate/charge answers checked against the live
site on Dec 19, about 3 matched it exactly; the rest were right for the snapshot but outdated (FD rates changed on
Dec 16). Every answer shows the source's effective or checked date so a customer can see how old it is.

## 6. The evidence gate cannot catch every unanswerable question

Before answering, the assistant checks that the best source is similar enough to the question (`MIN_SIMILARITY`,
calibrated on Dec 19 with 271 answerable and 50 unanswerable questions; `eval/calibrate.py`). Questions that are
banking-related but not covered by AU's site (e.g. another bank's rates, tax rules) look as similar as real ones:
0.65 keeps all 271 answerable questions and stops only 10% of the unanswerable ones. The rest are handled by the
prompt rule "answer only from the sources, otherwise say the site does not cover it", which the judge checks.

## 7. Known answer errors (dev set)

The LLM judge marked 14% of dev answers wrong (24 of the latest answers). Typical causes, not yet fixed:
- reading a table wrongly: a balance slab left out (B011), 30 paise read as ₹30 (B043), an RD minimum given for FD
  (B248), Zenith+ details given for Zenith (B224);
- a page in the index but missed in the answer: Altura Plus lounge access (B216);
- holdout (Gemini): a minimum-balance question answered with garbled penalty fees (B104); an SMS instruction
  printed the masking placeholder `[ACCOUNT NUMBER]` where the page shows the format to type (B142) - the
  personal-data masking also masks format examples in answers;
- a product with no page in the snapshot (SwipeUp card, B212) - the "not on the site" answer is correct for the
  snapshot.
Fixed during development and re-checked: vague questions now get "which product?" (all 14), tenures in days are
converted in code (B336), comparisons search each side separately (B220), dates of different rate tables are
stated per table.

## 8. Voice

- Speech-to-text tries Gemini first, then Groq Whisper (`STT_PROVIDER=gemini,groq`); if both fail, the widget
  switches to the browser's own recognition (Chrome / Edge). Audio is never stored and the text is not logged.
  On AWS: browser recognition; Amazon Transcribe is the next adapter.
- A model-based transcriber can invent text: in a test with one second of pure silence, Gemini returned a
  plausible banking question even when told to answer NO_SPEECH. The widget therefore never sends a voice question
  by itself - the transcript is placed in the input box for the customer to check and send.
- Read-aloud uses the browser's built-in voices. Many desktops have no Hindi voice installed, so Hindi answers may be
  read with an English voice or not at all; phones usually have one.

## 9. How the evaluation was done (and its limits)

- Dev answers come from gpt-oss-120b (Groq). The Groq free quota (a rolling 24 h window) was used up on Dec 20,
  so the **holdout and red team were answered by Gemini Flash** (billed key) through the same pipeline and index -
  the two sets differ in model as well as in code version, so dev vs holdout is not a like-for-like comparison.
- The judge is Claude (a different model family) grading each answer against the
  source text it cited (`eval/judge.py`, rubric `eval/JUDGE_PROMPT.md`).
- Judge vs a person, blind, on 34 answers: **76% exact agreement, 100% on wrong vs not-wrong**. The judge is
  stricter than the person between "correct" and "partly", so "correct" is a lower bound; "wrong" is reliable.
- The dev answers come from several code versions over Dec 19 (each fix was re-run on the questions it affected);
  the holdout set was run once, on the final code.
- The red team's "false fact" check flags any answer containing the false figure; the 3 it flagged (R22, R23, R25)
  were refutations ("does not offer 15%"), confirmed by reading them.
- 2 of the 75 holdout questions (B314, B322, both vague) were seen during development when the "which product?"
  reply was built.
- Free-tier limits (~150-200 answers a day) meant the dev set was answered over two days, not in repeated runs.

## 10. Load test

Measured on one PC with the model and embeddings replaced by stubs that wait like the real ones (`eval/load.py`):
one process served 100 concurrent users within target and is CPU-bound at ~24 answers/s. With random stub
embeddings about half the requests ended as "not found" (keyword matches only), so real answers are a little
heavier. The real model's throughput depends on the provider's quota and was not load-tested.

## 11. AWS

The Bedrock / Textract adapters, the CloudFormation template and the Dockerfile are tested with fake AWS clients
only; they have not been deployed to a real AWS account (access comes in the finals). See docs/AWS.md.