from core import config


def test_lists_and_placeholders(tmp_path, monkeypatch):
    for k in ("GROQ_API_KEYS", "GEMINI_API_KEYS", "TOP_K", "APP_ENV"):
        monkeypatch.delenv(k, raising=False)
    env = tmp_path / ".env"
    env.write_text("GROQ_API_KEYS=k1, k2 ,your_key_here\nGEMINI_API_KEYS=\nTOP_K=8\nAPP_ENV=test\n", encoding="utf-8")
    s = config.load_settings(env)
    assert s.groq_api_keys == ["k1", "k2"]
    assert s.gemini_api_keys == []
    assert s.top_k == 8 and s.env == "test" and not s.is_prod


def test_environment_wins_over_dotenv(tmp_path, monkeypatch):
    monkeypatch.setenv("TOP_K", "5")
    env = tmp_path / ".env"
    env.write_text("TOP_K=9\n", encoding="utf-8")
    assert config.load_settings(env).top_k == 5


def test_keys_not_in_repr(tmp_path, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEYS", "very-secret-key")
    s = config.load_settings(tmp_path / "missing.env")
    assert "very-secret-key" not in repr(s)


def test_database_url_built_from_password(tmp_path, monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("POSTGRES_PORT", raising=False)
    monkeypatch.setenv("POSTGRES_PASSWORD", "s3cret")
    assert config.load_settings(tmp_path / "missing.env").database_url == "postgresql://au:s3cret@localhost:5433/au_assistant"
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pw@neon.example/db")
    assert config.load_settings(tmp_path / "missing.env").database_url == "postgresql://user:pw@neon.example/db"


def test_deployment_settings_and_inline_comments(tmp_path, monkeypatch):
    for k in ("ADMIN_API_KEY", "ALLOWED_ORIGINS", "REDIS_URL", "LOG_LEVEL", "AWS_REGION"):
        monkeypatch.delenv(k, raising=False)
    env = tmp_path / ".env"
    env.write_text("ADMIN_API_KEY=change-me\nALLOWED_ORIGINS=https://a.example, https://b.example  # sites\n"
                   "REDIS_URL=   # optional\nLOG_LEVEL=debug\nAWS_REGION=ap-south-1\n", encoding="utf-8")
    s = config.load_settings(env)
    assert s.admin_api_key == ""                     # placeholder is treated as not set
    assert s.allowed_origins == ["https://a.example", "https://b.example"]
    assert s.redis_url == "" and s.log_level == "DEBUG" and s.aws_region == "ap-south-1"