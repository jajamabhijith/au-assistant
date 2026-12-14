"""Database access: one small helper so every part of the app connects the same way."""

from contextlib import contextmanager

from core.config import Settings


@contextmanager
def connect(settings: Settings):
    """A transaction: commits when the block ends, rolls back on an error."""
    import psycopg
    with psycopg.connect(settings.database_url, connect_timeout=10) as conn:
        yield conn