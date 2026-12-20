"""Database access: one small helper so every part of the app connects the same way."""

from contextlib import contextmanager

from core.config import Settings


@contextmanager
def connect(settings: Settings):
    """A transaction: commits when the block ends, rolls back on an error."""
    import psycopg
    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        yield conn


def apply_schema(conn) -> None:
    """Create any missing tables/indexes (schema.sql only uses IF NOT EXISTS, so this is safe to run every time)."""
    import os

    from core.config import ROOT
    dim = int(os.environ.get("EMBED_DIM", "768") or 768)        # Gemini 768 locally, Bedrock Cohere/Titan 1024
    sql = (ROOT / "db" / "schema.sql").read_text(encoding="utf-8").replace("vector(768)", f"vector({dim})")
    conn.execute(sql)
    conn.commit()


# ---------------- vector index: one HNSW index per index version ----------------
# Dec 17: a single HNSW index over all versions held two near-copies of every vector (the new version reuses cached
# embeddings) and the search had to throw half its finds away (index_version filter): the fast search returned only
# 13-35 of the exact top 40. Each version now gets its own PARTIAL index; queries name the version as a literal so
# the planner uses exactly that index. No index for a version = exact scan (slower, never wrong).
VECTOR_BUILD_MEM = "256MB"     # the graph for ~20k x 768-dim vectors fits; the 64MB default spills and is slow


def _build_settings(conn) -> None:
    """One process builds the index: parallel workers share their memory through /dev/shm, which Docker caps at
    64MB by default ('could not resize shared memory segment ... No space left on device', Dec 17)."""
    conn.execute(f"SET maintenance_work_mem = '{VECTOR_BUILD_MEM}'")
    conn.execute("SET max_parallel_maintenance_workers = 0")


def vector_index(vid: int) -> str:
    return f"chunks_embedding_v{int(vid)}"


def version_filter(vid: int) -> str:
    """'index_version = 9' as a literal (int only - safe), so a partial index can match the query."""
    return f"index_version = {int(vid)}"


def _admin_conn(settings):
    import psycopg
    return psycopg.connect(settings.database_url, autocommit=True, connect_timeout=10)


def vector_index_state(conn, vid: int) -> str:
    """'valid' | 'invalid' (a failed concurrent build) | 'missing'"""
    row = conn.execute("SELECT i.indisvalid FROM pg_class c JOIN pg_index i ON i.indexrelid = c.oid WHERE c.relname = %s",
                       (vector_index(vid),)).fetchone()
    return "missing" if not row else ("valid" if row[0] else "invalid")


def ensure_vector_index(settings, vid: int) -> str:
    """Build the version's HNSW index if it is missing (searches keep working meanwhile). Returns what happened."""
    with _admin_conn(settings) as conn:
        state = vector_index_state(conn, vid)
        if state == "valid":
            return "exists"
        if state == "invalid":                                   # a failed earlier build: start clean
            conn.execute(f"DROP INDEX CONCURRENTLY IF EXISTS {vector_index(vid)}")
        _build_settings(conn)
        conn.execute(f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {vector_index(vid)} ON chunks "
                     f"USING hnsw (embedding vector_cosine_ops) WHERE {version_filter(vid)}")
        return "built"


def rebuild_vector_index(settings, vid: int) -> None:
    with _admin_conn(settings) as conn:
        _build_settings(conn)
        conn.execute(f"REINDEX INDEX CONCURRENTLY {vector_index(vid)}")


def drop_vector_index(settings, vid: int) -> None:
    with _admin_conn(settings) as conn:
        conn.execute(f"DROP INDEX CONCURRENTLY IF EXISTS {vector_index(vid)}")