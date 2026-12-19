"""
Security events (Day 4): detect attacks and misuse, keep a record, tell the admin.

Kinds                          default severity
  injection    prompt-injection attempt blocked by the guard        medium
  abuse        abusive language                                     low
  rate_limit   a client went over the rate limit                    low
  admin_denied wrong / missing admin key                            medium
  pii_shared   user typed an OTP/PIN, card or account number        low   (masked before anything saw it)
  prompt_saved / prompt_activated   an admin changed the assistant's rules   low / medium (activation always alerts)
  prompt_rejected   a prompt version failed the safety checks        high  (always alerts)

Escalation: REPEAT_COUNT or more events from the same client within REPEAT_WINDOW_S -> 'high' ("repeated").
High events go to SECURITY_WEBHOOK_URL (Slack / Teams / any JSON webhook) when it is set - at most one alert per
kind per ALERT_EVERY_S, and never with message text: kind, count, time, session prefix only.

Privacy: the client is a salted hash of its address (never the IP itself); the message is stored only after
masking, cut to MAX_TEXT characters; webhook alerts carry no text at all.
"""

import hashlib
import json
import os
import secrets
import threading
import time
from collections import defaultdict, deque

REPEAT_COUNT = 3
REPEAT_WINDOW_S = 600
ALERT_EVERY_S = 600
MAX_TEXT = 200
RATE_LIMIT_EVERY_S = 60          # record a client's rate-limit event at most once a minute
SEVERE_PII = {"OTP/PIN", "card number", "account number", "Aadhaar"}
BASE_SEVERITY = {"injection": "medium", "fraud": "high", "abuse": "low", "rate_limit": "low", "admin_denied": "medium",
                 "pii_shared": "low", "prompt_saved": "low", "prompt_activated": "medium", "prompt_rejected": "high"}
ALWAYS_ALERT = {"prompt_activated", "prompt_rejected"}     # the assistant's rules changed (or someone tried): tell people
ADMIN_ACTIONS = {"prompt_saved", "prompt_activated"}        # admin actions, not attacks: never counted as repeated

_SALT = os.environ.get("SECURITY_HASH_SALT") or secrets.token_hex(16)   # per process if not configured


def client_hash(client: str) -> str:
    return hashlib.sha256(f"{_SALT}|{client}".encode()).hexdigest()[:12]


class SecurityMonitor:
    """record() is cheap and never raises: saving and alerting happen on a background thread."""

    def __init__(self, db_connect=None, webhook_url: str | None = None, log=None, clock=time.monotonic, post=None):
        self.db_connect, self.webhook, self.log, self.clock = db_connect, webhook_url, log, clock
        self._recent: dict[str, deque] = defaultdict(deque)       # client -> event times
        self._last_alert: dict[str, float] = {}
        self._last_rate: dict[str, float] = {}
        self._lock = threading.Lock()
        self._post = post or self._http_post
        self.counts: dict[str, int] = defaultdict(int)            # since start, for tests / status

    def record(self, kind: str, client: str = "unknown", session: str | None = None, detail: str = "",
               text_masked: str | None = None) -> dict | None:
        now = self.clock()
        who = client_hash(client)
        with self._lock:
            if kind == "rate_limit":
                if now - self._last_rate.get(who, -1e9) < RATE_LIMIT_EVERY_S:
                    return None
                self._last_rate[who] = now
            q = self._recent[who]
            q.append(now)
            while q and now - q[0] > REPEAT_WINDOW_S:
                q.popleft()
            repeated = len(q) >= REPEAT_COUNT and kind not in ("pii_shared", *ADMIN_ACTIONS)
            severity = "high" if repeated else BASE_SEVERITY.get(kind, "medium")
            alert = kind in ALWAYS_ALERT or (severity == "high" and now - self._last_alert.get(kind, -1e9) >= ALERT_EVERY_S)
            if alert:
                self._last_alert[kind] = now
            self.counts[kind] += 1
        event = {"kind": kind, "severity": severity, "client": who, "session": (session or "")[:8] or None,
                 "detail": (detail or "")[:200] + (f" (repeated: {len(q)} in {REPEAT_WINDOW_S // 60} min)" if repeated else ""),
                 "text_masked": (text_masked or "")[:MAX_TEXT] or None}
        threading.Thread(target=self._save_and_alert, args=(event, alert), daemon=True).start()
        return event

    def _save_and_alert(self, event: dict, alert: bool) -> None:
        if self.db_connect:
            try:
                with self.db_connect() as conn:
                    conn.execute("INSERT INTO security_events (kind, severity, client_hash, session_prefix, detail, "
                                 "text_masked) VALUES (%s, %s, %s, %s, %s, %s)",
                                 (event["kind"], event["severity"], event["client"], event["session"],
                                  event["detail"], event["text_masked"]))
                    conn.commit()
            except Exception as e:                                  # never break a request over this
                self._warn(f"security event not saved: {type(e).__name__}")
        if alert and self.webhook:
            msg = (f"AU assistant security alert: {event['severity'].upper()} {event['kind']} - {event['detail']} "
                   f"(client {event['client']}). Details in the admin console, Security tab.")
            try:
                self._post(self.webhook, {"text": msg})
            except Exception as e:
                self._warn(f"security alert not sent: {type(e).__name__}")

    @staticmethod
    def _http_post(url: str, payload: dict) -> None:
        import httpx
        httpx.post(url, content=json.dumps(payload), headers={"Content-Type": "application/json"}, timeout=5)

    def _warn(self, msg: str) -> None:
        if self.log:
            self.log.warning(msg)


def events_for_answer(u, a) -> list[tuple[str, str]]:
    """(kind, detail) for one handled message: what the guard caught and which risky personal data was typed."""
    out = []
    if u.guard in ("injection", "fraud"):
        from core.assistant.understand import guard_match
        matched = guard_match(u.masked or "")[1]
        out.append((u.guard, f"matched: {matched[:60]!r}" if matched else "guard"))
    elif u.guard == "abuse":
        out.append(("abuse", "abusive language"))
    risky = sorted(set(u.pii or []) & SEVERE_PII)
    if risky:
        out.append(("pii_shared", "typed: " + ", ".join(risky)))
    return out