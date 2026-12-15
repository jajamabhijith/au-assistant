from contextlib import contextmanager

from core.answering.answer import Answer
from core.assistant.conversation import ConversationStore, is_session_id
from core.assistant.understand import understand


class FakeConn:
    """Keeps executed SQL and returns canned rows."""
    def __init__(self):
        self.calls, self.rows = [], []

    def execute(self, sql, params=()):
        self.calls.append((sql, params))
        return self

    def fetchone(self):
        return (42,)

    def fetchall(self):
        return self.rows

    def commit(self):
        pass


def store_with(conn):
    @contextmanager
    def connect():
        yield conn
    return ConversationStore(None, connect)


def test_start_and_history_order():
    conn = FakeConn()
    s = store_with(conn)
    cid = s.start("web")
    assert is_session_id(cid) and not is_session_id("x' OR 1=1 --")
    conn.rows = [("assistant", "A2"), ("user", "Q2"), ("assistant", "A1"), ("user", "Q1")]     # newest first from SQL
    assert [m["content"] for m in s.history(cid)] == ["Q1", "A1", "Q2", "A2"]


def test_only_masked_text_and_pii_kinds_are_saved():
    conn = FakeConn()
    s = store_with(conn)
    u = understand("my card 4111 1111 1111 1111 is lost", [], None)
    a = Answer(text="Block it in the app [1].", status="answered", search_query=u.search_query)
    assert s.save_turn("00000000-0000-0000-0000-000000000000", u, a, 1200) == 42
    saved = " ".join(str(p) for _, p in conn.calls)
    assert "4111" not in saved and "card number" in saved