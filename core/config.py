"""
Settings for every service, read from environment variables (and a local .env file in development).

.env.example lists the variables that matter for deployment and production (environment, database,
security, model providers, AWS). Tuning values (TOP_K, CANDIDATES, timeouts, crawl delay) have defaults
below and can still be overridden by an environment variable of the same name.

Production: the same names come from the container environment / a secrets manager - never from code.
Lists (API keys) are comma-separated: GROQ_API_KEYS=key_a,key_b
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
PLACEHOLDERS = {"", "your_key_here", "change-me", "changeme"}


def _load_dotenv(path: Path) -> None:
    """KEY=VALUE lines; values already in the environment win (so production settings are never overridden)."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.split(" #", 1)[0].strip().strip('"').strip("'")     # allow "KEY=value   # comment"
        os.environ.setdefault(key.strip(), value)


def _list(name: str) -> list[str]:
    return [v.strip() for v in os.environ.get(name, "").split(",") if v.strip() and v.strip() not in PLACEHOLDERS]


def _int(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


def _float(name: str, default: float) -> float:
    return float(os.environ.get(name, default))


@dataclass(frozen=True)
class Settings:
    env: str                                   # dev | test | prod
    database_url: str
    redis_url: str                             # "" = in-memory cache and rate limits
    # models (providers are swappable: only these names change in the finals, e.g. to Bedrock)
    llm_provider: str
    llm_model: str
    llm_fast_model: str                        # small model for query rewriting / routing
    llm_base_url: str
    groq_api_keys: list[str] = field(repr=False)
    embed_provider: str = "gemini"
    embed_model: str = "gemini-embedding-001"
    embed_dim: int = 768
    gemini_api_keys: list[str] = field(default_factory=list, repr=False)
    stt_provider: str = "groq"                 # groq (Whisper) | off (browser recognition only) | transcribe (finals)
    stt_model: str = "whisper-large-v3-turbo"
    # retrieval and answering
    top_k: int = 6
    candidates: int = 40
    max_answer_tokens: int = 2500
    request_timeout_s: float = 60.0
    # crawling
    site_root: str = "https://www.au.bank.in"
    crawl_delay_s: float = 1.0
    user_agent: str = ""
    # deployment
    log_level: str = "INFO"
    admin_api_key: str = field(default="", repr=False)
    allowed_origins: list[str] = field(default_factory=list)
    aws_region: str = ""
    ocr_provider: str = "tesseract"
    tesseract_cmd: str = "tesseract"

    @property
    def is_prod(self) -> bool:
        return self.env == "prod"


def load_settings(env_file: Path | None = None) -> Settings:
    """Order (first one wins): real environment variables (ECS task, CI) > .env > config/<APP_ENV>.env (the
    non-secret defaults of dev / test / prod, committed) > the defaults below."""
    _load_dotenv(env_file or ROOT / ".env")
    _load_dotenv(ROOT / "config" / f"{os.environ.get('APP_ENV', 'dev')}.env")
    return Settings(
        env=os.environ.get("APP_ENV", "dev"),
        # DATABASE_URL is only needed when the database is hosted elsewhere (e.g. Neon); locally it is
        # built from POSTGRES_PASSWORD, which docker-compose.yml also uses.
        # On AWS the parts come separately (RDS endpoint as POSTGRES_HOST, password injected from Secrets Manager).
        database_url=os.environ.get("DATABASE_URL") or
        (f"postgresql://{os.environ.get('POSTGRES_USER', 'au')}:{quote(os.environ.get('POSTGRES_PASSWORD', 'change-me'), safe='')}"
         f"@{os.environ.get('POSTGRES_HOST', 'localhost')}:{os.environ.get('POSTGRES_PORT', '5433')}/"
         f"{os.environ.get('POSTGRES_DB', 'au_assistant')}"
         + (f"?sslmode={os.environ['POSTGRES_SSLMODE']}" if os.environ.get("POSTGRES_SSLMODE") else "")),
        redis_url=os.environ.get("REDIS_URL", ""),
        llm_provider=os.environ.get("LLM_PROVIDER", "groq"),
        llm_model=os.environ.get("LLM_MODEL", "openai/gpt-oss-120b"),
        llm_fast_model=os.environ.get("LLM_FAST_MODEL", "openai/gpt-oss-20b"),
        llm_base_url=os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1"),
        groq_api_keys=_list("GROQ_API_KEYS"),
        embed_provider=os.environ.get("EMBED_PROVIDER", "gemini"),
        embed_model=os.environ.get("EMBED_MODEL", "gemini-embedding-001"),
        embed_dim=_int("EMBED_DIM", 768),
        gemini_api_keys=_list("GEMINI_API_KEYS"),
        stt_provider=os.environ.get("STT_PROVIDER", "groq").lower(),
        stt_model=os.environ.get("STT_MODEL", "whisper-large-v3-turbo"),
        top_k=_int("TOP_K", 6),
        candidates=_int("CANDIDATES", 40),
        max_answer_tokens=_int("MAX_ANSWER_TOKENS", 2500),
        request_timeout_s=_float("REQUEST_TIMEOUT_S", 60.0),
        site_root=os.environ.get("SITE_ROOT", "https://www.au.bank.in"),
        crawl_delay_s=_float("CRAWL_DELAY_S", 1.0),
        user_agent=os.environ.get("CRAWL_USER_AGENT", "AU-Website-Assistant-Crawler/1.0 "
                                  "(website assistant prototype; 1 request per second)"),
        log_level=os.environ.get("LOG_LEVEL", "INFO").upper(),
        admin_api_key=os.environ.get("ADMIN_API_KEY", "") if os.environ.get("ADMIN_API_KEY", "") not in PLACEHOLDERS else "",
        allowed_origins=_list("ALLOWED_ORIGINS"),
        aws_region=os.environ.get("AWS_REGION", ""),
        ocr_provider=os.environ.get("OCR_PROVIDER", "tesseract"),
        tesseract_cmd=os.environ.get("TESSERACT_CMD", "") or "tesseract",
    )