-- AU Bank conversational search assistant - database schema (Postgres 16 + pgvector)
-- Runs automatically the first time the database container starts (docker-entrypoint-initdb.d),
-- and again safely by scripts/check_setup.py (every statement is idempotent).

CREATE EXTENSION IF NOT EXISTS vector;

-- ---------- crawling ----------
CREATE TABLE IF NOT EXISTS crawl_runs (
    id              BIGSERIAL PRIMARY KEY,
    kind            TEXT NOT NULL DEFAULT 'scheduled',        -- scheduled | manual | single_url
    started_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at     TIMESTAMPTZ,
    status          TEXT NOT NULL DEFAULT 'running',          -- running | succeeded | failed | cancelled
    urls_total      INT DEFAULT 0,
    urls_fetched    INT DEFAULT 0,
    urls_changed    INT DEFAULT 0,
    urls_unchanged  INT DEFAULT 0,
    urls_removed    INT DEFAULT 0,
    urls_failed     INT DEFAULT 0,
    notes           TEXT
);

CREATE TABLE IF NOT EXISTS pages (
    id              BIGSERIAL PRIMARY KEY,
    url             TEXT NOT NULL UNIQUE,
    canonical_url   TEXT,                                      -- set when this URL duplicates another
    kind            TEXT NOT NULL DEFAULT 'html',              -- html | pdf
    scope           TEXT NOT NULL DEFAULT 'include',           -- include | low | exclude
    content_type    TEXT,                                      -- product | rates | charges | support | policy | blog | campaign | legacy | partner product
    title           TEXT,
    breadcrumb      TEXT,
    lastmod         TIMESTAMPTZ,                               -- from the sitemap (a hint only)
    redirect_to     TEXT,
    http_status     INT,
    content_hash    TEXT,                                      -- hash of the extracted text
    effective_date  DATE,
    first_seen      TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_fetched    TIMESTAMPTZ,
    last_changed    TIMESTAMPTZ,
    last_success    TIMESTAMPTZ,
    removed_at      TIMESTAMPTZ                                -- gone from the sitemap / 404
);
CREATE INDEX IF NOT EXISTS pages_scope_idx ON pages (scope);
ALTER TABLE pages ADD COLUMN IF NOT EXISTS extract_method TEXT;   -- PDFs: text | ocr | scanned, no OCR (Dec 15)
ALTER TABLE pages ADD COLUMN IF NOT EXISTS dup_reason TEXT;       -- why canonical_url is set: alias | same text | covered by page

-- Which page links to which PDF, refreshed by every crawl (Dec 15). A PDF is kept or skipped partly by where it is linked.
CREATE TABLE IF NOT EXISTS pdf_links (
    pdf_url         TEXT NOT NULL,
    page_url        TEXT NOT NULL,                             -- the www.au.bank.in page (also when the link was found on
    via             TEXT NOT NULL DEFAULT 'page',              --   the AU sub-site it redirects to: via = 'redirect target')
    last_seen       TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (pdf_url, page_url)
);
CREATE INDEX IF NOT EXISTS pdf_links_page_idx ON pdf_links (page_url);

CREATE TABLE IF NOT EXISTS page_versions (
    id              BIGSERIAL PRIMARY KEY,
    page_id         BIGINT NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
    crawl_run_id    BIGINT REFERENCES crawl_runs(id),
    fetched_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    content_hash    TEXT NOT NULL,
    text_md         TEXT NOT NULL,                             -- extracted Markdown (tables kept)
    raw_path        TEXT                                       -- where the raw HTML/PDF is stored
);
-- Dec 17: tell a site change from our own parser change. raw_hash = hash of the downloaded HTML/PDF bytes;
-- extractor = which extraction code produced text_md. Same raw_hash + different text = our parser, not the site.
ALTER TABLE page_versions ADD COLUMN IF NOT EXISTS raw_hash TEXT;
ALTER TABLE page_versions ADD COLUMN IF NOT EXISTS extractor TEXT;
CREATE INDEX IF NOT EXISTS page_versions_page_idx ON page_versions (page_id, fetched_at DESC);

CREATE TABLE IF NOT EXISTS crawl_errors (
    id              BIGSERIAL PRIMARY KEY,
    crawl_run_id    BIGINT REFERENCES crawl_runs(id) ON DELETE CASCADE,
    url             TEXT NOT NULL,
    error           TEXT NOT NULL,
    http_status     INT,
    at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------- search index ----------
-- Index versions let a bad crawl/model change be rolled back: build a new version, test it, then activate it.
CREATE TABLE IF NOT EXISTS index_versions (
    id              BIGSERIAL PRIMARY KEY,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    embed_model     TEXT NOT NULL,
    embed_dim       INT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'building',          -- building | ready | active | retired
    chunks          INT DEFAULT 0,
    notes           TEXT
);

CREATE TABLE IF NOT EXISTS chunks (
    id              BIGSERIAL PRIMARY KEY,
    index_version   BIGINT NOT NULL REFERENCES index_versions(id) ON DELETE CASCADE,
    page_id         BIGINT NOT NULL REFERENCES pages(id) ON DELETE CASCADE,
    url             TEXT NOT NULL,
    title           TEXT,
    heading         TEXT,                                      -- "Section > Subsection"
    kind            TEXT NOT NULL DEFAULT 'text',              -- text | table | faq
    content_type    TEXT,
    effective_date  DATE,
    checked_date    DATE,
    header          TEXT NOT NULL,                             -- context header shown to the model
    text            TEXT NOT NULL,
    text_hash       TEXT NOT NULL,
    embedding       vector(768),
    tsv             tsvector GENERATED ALWAYS AS (to_tsvector('simple', coalesce(header, '') || ' ' || text)) STORED
);
CREATE INDEX IF NOT EXISTS chunks_version_idx ON chunks (index_version);
CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON chunks USING GIN (tsv);
-- Vector search: one HNSW index PER index version (chunks_embedding_v<N>, partial: WHERE index_version = N), built
-- by ingest.activate and dropped with its version (core/db.py). The old shared index mixed versions (Dec 17).
DROP INDEX IF EXISTS chunks_embedding_idx;

-- Embeddings are reused when the same text was embedded before with the same model (saves quota).
CREATE TABLE IF NOT EXISTS embed_cache (
    key             TEXT PRIMARY KEY,                          -- md5(model|dim|task|text)
    embedding       vector(768) NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------- conversations and feedback (no personal data: messages are stored masked) ----------
CREATE TABLE IF NOT EXISTS conversations (
    id              UUID PRIMARY KEY,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    language        TEXT,
    channel         TEXT DEFAULT 'web'                         -- web | voice | api
);

CREATE TABLE IF NOT EXISTS messages (
    id              BIGSERIAL PRIMARY KEY,
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    role            TEXT NOT NULL,                             -- user | assistant
    text_masked     TEXT NOT NULL,
    search_query    TEXT,
    sources         JSONB,
    route           TEXT,                                      -- answer | service | out_of_scope | refused | not_found
    latency_ms      INT,
    tokens_in       INT,
    tokens_out      INT,
    model           TEXT,
    cost_estimate   NUMERIC(12, 6)
);
CREATE INDEX IF NOT EXISTS messages_conv_idx ON messages (conversation_id, at);
-- Day 3 (Dec 15): what the admin view and the evaluation need per message
ALTER TABLE conversations ADD COLUMN IF NOT EXISTS last_at TIMESTAMPTZ;
ALTER TABLE messages ADD COLUMN IF NOT EXISTS language TEXT;
ALTER TABLE messages ADD COLUMN IF NOT EXISTS status TEXT;              -- answered | not_found | unverified | guarded
ALTER TABLE messages ADD COLUMN IF NOT EXISTS pii_kinds TEXT[];         -- kinds of personal data masked (never values)
ALTER TABLE messages ADD COLUMN IF NOT EXISTS follow_ups JSONB;
ALTER TABLE messages ADD COLUMN IF NOT EXISTS timings JSONB;
ALTER TABLE messages ADD COLUMN IF NOT EXISTS notes JSONB;
ALTER TABLE messages ADD COLUMN IF NOT EXISTS index_version BIGINT;

CREATE TABLE IF NOT EXISTS feedback (
    id              BIGSERIAL PRIMARY KEY,
    message_id      BIGINT REFERENCES messages(id) ON DELETE CASCADE,
    at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    helpful         BOOLEAN,
    comment_masked  TEXT
);

-- ---------- versioned configuration (prompt, weights, widget settings) with rollback ----------
CREATE TABLE IF NOT EXISTS config_versions (
    id              BIGSERIAL PRIMARY KEY,
    name            TEXT NOT NULL,                             -- e.g. system_prompt | ranking | widget
    version         INT NOT NULL,
    body            JSONB NOT NULL,
    active          BOOLEAN NOT NULL DEFAULT false,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by      TEXT,
    UNIQUE (name, version)
);

-- Security events (Day 4): blocked injections, abuse, rate limits, wrong admin keys, risky personal data typed.
-- Client = salted hash (never the IP); text only masked and cut to 200 characters (api/security.py).
CREATE TABLE IF NOT EXISTS security_events (
    id              BIGSERIAL PRIMARY KEY,
    at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    kind            TEXT NOT NULL,                             -- injection | abuse | rate_limit | admin_denied | pii_shared
    severity        TEXT NOT NULL,                             -- low | medium | high (high = repeated)
    client_hash     TEXT,
    session_prefix  TEXT,
    detail          TEXT,
    text_masked     TEXT
);
CREATE INDEX IF NOT EXISTS security_events_at_idx ON security_events (at DESC);