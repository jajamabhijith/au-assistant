"""
Conversations (Day 3, step 5): a session id per chat, the last turns as context for follow-ups, every turn saved.

Only MASKED text is ever stored (personal data was replaced in core/understand.py before anything else saw it);
for personal data we keep the KIND found ('card number'), never the value.

    store = ConversationStore(settings)
    cid = store.start("web")                        # new chat -> UUID (the widget keeps it for the session)
    history = store.history(cid)                    # [{'role': 'user'|'assistant', 'content': masked text}]
    msg_id = store.save_turn(cid, understanding, answer, latency_ms)    # -> the assistant message id (for feedback)
"""

import json
import uuid

HISTORY_TURNS = 3            # the last 3 questions + answers go to the rewrite step
CHANNELS = {"web", "voice", "api", "cli"}


def is_session_id(value: str | None) -> bool:
    try:
        uuid.UUID(str(value))
        return True
    except (ValueError, TypeError):
        return False


class ConversationStore:
    def __init__(self, settings, connect=None):
        from core.db import connect as db_connect
        self._connect = connect or (lambda: db_connect(settings))

    def start(self, channel: str = "web") -> str:
        cid = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute("INSERT INTO conversations (id, channel, last_at) VALUES (%s, %s, now())",
                         (cid, channel if channel in CHANNELS else "api"))
            conn.commit()
        return cid

    def exists(self, cid: str) -> bool:
        if not is_session_id(cid):
            return False
        with self._connect() as conn:
            return conn.execute("SELECT 1 FROM conversations WHERE id = %s", (cid,)).fetchone() is not None

    def history(self, cid: str, turns: int = HISTORY_TURNS) -> list[dict]:
        """The last `turns` questions and answers, oldest first (masked text)."""
        with self._connect() as conn:
            rows = conn.execute("""SELECT role, text_masked FROM messages WHERE conversation_id = %s
                                   ORDER BY at DESC, id DESC LIMIT %s""", (cid, turns * 2)).fetchall()
        return [{"role": r, "content": t} for r, t in reversed(rows)]

    def save_turn(self, cid: str, u, a, latency_ms: int) -> int:
        """Saves the user's (masked) message and the answer; returns the answer's message id."""
        with self._connect() as conn:
            conn.execute("""INSERT INTO messages (conversation_id, role, text_masked, language, pii_kinds)
                            VALUES (%s, 'user', %s, %s, %s)""", (cid, u.masked, u.language, u.pii or None))
            mid = conn.execute(
                """INSERT INTO messages (conversation_id, role, text_masked, search_query, sources, route, status,
                                         language, latency_ms, tokens_in, tokens_out, model, follow_ups, timings,
                                         notes, index_version)
                   VALUES (%s, 'assistant', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id""",
                (cid, a.text, a.search_query, json.dumps(a.sources), getattr(a, "route", None) or a.status, a.status,
                 u.language, latency_ms, a.tokens_in, a.tokens_out, a.model or None, json.dumps(a.follow_ups),
                 json.dumps(a.timings_ms), json.dumps(a.notes + ([f"rewrite: {u.rewrite}"] if u.rewrite else [])),
                 a.index_version)).fetchone()[0]
            conn.execute("UPDATE conversations SET last_at = now(), language = coalesce(language, %s) WHERE id = %s",
                         (u.language, cid))
            conn.commit()
        return mid