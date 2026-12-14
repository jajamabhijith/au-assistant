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
    from core.config import ROOT
    conn.execute((ROOT / "db" / "schema.sql").read_text(encoding="utf-8"))
    conn.commit()