"""
Day 1 check: is everything the app needs reachable?

    python scripts/check_setup.py            # settings, database (+ schema), Redis
    python scripts/check_setup.py --keys     # also make one tiny call with EVERY Groq and Gemini key

Exit code 0 = all OK.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.config import ROOT, load_settings  # noqa: E402

OK, BAD = "OK  ", "FAIL"
problems = 0


def report(ok: bool, what: str, detail: str = "") -> None:
    global problems
    problems += not ok
    print(f"[{OK if ok else BAD}] {what}" + (f" - {detail}" if detail else ""))


def check_settings(s):
    report((ROOT / ".env").exists(), ".env file", "copy .env.example to .env and fill it in" if not (ROOT / ".env").exists() else "")
    if s.llm_provider == "groq":
        report(bool(s.groq_api_keys), "Groq keys", f"{len(s.groq_api_keys)} configured")
    if s.embed_provider == "gemini":
        report(bool(s.gemini_api_keys), "Gemini keys", f"{len(s.gemini_api_keys)} configured")
    if not os.environ.get("DATABASE_URL"):
        pw = os.environ.get("POSTGRES_PASSWORD", "change-me")
        report(pw not in ("", "change-me"), "Database password",
               "set POSTGRES_PASSWORD in .env (not 'change-me')" if pw in ("", "change-me") else "local Docker database")
    else:
        report(True, "Database", "hosted (DATABASE_URL)")
    report(bool(s.admin_api_key) or not s.is_prod, "Admin API key",
           "set" if s.admin_api_key else "not set - required when APP_ENV=prod")
    report(bool(s.allowed_origins), "Allowed widget origins", ", ".join(s.allowed_origins) or "set ALLOWED_ORIGINS")
    if s.llm_provider == "bedrock" or s.embed_provider == "bedrock":
        report(bool(s.aws_region), "AWS region", s.aws_region or "set AWS_REGION for Bedrock")


def check_db(s):
    try:
        import psycopg
    except ImportError:
        return report(False, "database driver", "pip install -r requirements.txt")
    try:
        with psycopg.connect(s.database_url, connect_timeout=5) as conn:
            conn.execute((ROOT / "db" / "schema.sql").read_text(encoding="utf-8"))   # idempotent
            ver = conn.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'").fetchone()
            tables = conn.execute("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'").fetchone()[0]
        report(bool(ver), "Postgres + pgvector", f"pgvector {ver[0] if ver else '?'}, {tables} tables")
    except Exception as e:
        report(False, "Postgres", f"{type(e).__name__}: {str(e)[:150]} (is 'docker compose up -d' running? another PostgreSQL on the same port?)")


def check_redis(s):
    if not s.redis_url:
        return report(True, "Redis", "not configured - using in-memory cache and rate limits")
    try:
        import redis
        report(redis.Redis.from_url(s.redis_url, socket_connect_timeout=5).ping(), "Redis")
    except ImportError:
        report(False, "Redis driver", "pip install -r requirements.txt")
    except Exception as e:
        report(False, "Redis", f"{type(e).__name__}: {str(e)[:150]}")


def check_keys(s):
    from openai import OpenAI
    for i, key in enumerate(s.groq_api_keys, 1):
        try:
            r = OpenAI(api_key=key, base_url=s.llm_base_url, timeout=30).chat.completions.create(
                model=s.llm_fast_model, messages=[{"role": "user", "content": "Reply with OK"}], max_tokens=20)
            report(True, f"Groq key {i} (…{key[-4:]})", f"{s.llm_fast_model} answered")
        except Exception as e:
            report(False, f"Groq key {i} (…{key[-4:]})", str(e)[:150])
    from google import genai
    from google.genai import types
    for i, key in enumerate(s.gemini_api_keys, 1):
        try:
            client = genai.Client(api_key=key)          # keep a reference: a temporary client can close mid-request
            r = client.models.embed_content(
                model=s.embed_model, contents=["test"],
                config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY", output_dimensionality=s.embed_dim))
            report(len(r.embeddings[0].values) == s.embed_dim, f"Gemini key {i} (…{key[-4:]})", f"{s.embed_dim}-dim vector")
        except Exception as e:
            report(False, f"Gemini key {i} (…{key[-4:]})", str(e)[:150])


if __name__ == "__main__":
    settings = load_settings()
    print(f"Environment: {settings.env}\n")
    check_settings(settings)
    check_db(settings)
    check_redis(settings)
    if "--keys" in sys.argv:
        check_keys(settings)
    print("\nAll good." if not problems else f"\n{problems} problem(s) - fix them and run again.")
    sys.exit(1 if problems else 0)