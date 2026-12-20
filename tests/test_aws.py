import io
import json
import re
from pathlib import Path

import pytest

from core.providers.base import ProviderError, QuotaExhausted
from core.providers.bedrock import BedrockEmbedder, BedrockLLM, TextractOCR, to_converse

ROOT = Path(__file__).resolve().parent.parent


class ClientError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.response = {"Error": {"Code": code}}


class FakeRuntime:
    def __init__(self, fail=None):
        self.calls, self.fail = [], fail or {}

    def converse(self, **kw):
        self.calls.append(kw)
        if kw["modelId"] in self.fail:
            raise ClientError(self.fail[kw["modelId"]])
        text = '{"query": "fd rates"} trailing' if any("JSON" in b["text"] for b in kw.get("system", [])) else "7.25% [S1]"
        return {"output": {"message": {"content": [{"reasoningContent": {"x": 1}}, {"text": text}]}},
                "usage": {"inputTokens": 100, "outputTokens": 20}, "metrics": {"latencyMs": 321}}

    def invoke_model(self, modelId, body, **kw):
        b = json.loads(body)
        self.calls.append((modelId, b))
        if "texts" in b:
            return {"body": io.BytesIO(json.dumps({"embeddings": [[0.1] * 1024 for _ in b["texts"]]}).encode())}
        return {"body": io.BytesIO(json.dumps({"embedding": [0.2] * b["dimensions"]}).encode())}

    def detect_document_text(self, Document):
        return {"Blocks": [{"BlockType": "PAGE"}, {"BlockType": "LINE", "Text": "Annual fee Rs 499"},
                           {"BlockType": "LINE", "Text": "+ GST"}]}


def test_to_converse_merges_roles_and_starts_with_user():
    system, turns = to_converse([{"role": "system", "content": "rules"}, {"role": "assistant", "content": "hi"},
                                 {"role": "user", "content": "a"}, {"role": "user", "content": "b"}])
    assert system == [{"text": "rules"}] and turns[0]["role"] == "user" and turns[1]["role"] == "assistant"
    assert turns[2]["content"][0]["text"] == "a\n\nb" and len(turns) == 3


def test_llm_answer_json_and_reasoning():
    rt = FakeRuntime()
    llm = BedrockLLM("ap-south-1", "openai.gpt-oss-120b-1:0", "openai.gpt-oss-20b-1:0", client=rt)
    r = llm.chat([{"role": "system", "content": "s"}, {"role": "user", "content": "q"}], reasoning="medium")
    assert r.text == "7.25% [S1]" and r.tokens_in == 100 and r.latency_ms == 321          # reasoning block skipped
    assert rt.calls[0]["additionalModelRequestFields"] == {"reasoning_effort": "medium"}
    j = llm.chat([{"role": "user", "content": "rewrite"}], json_mode=True)
    assert json.loads(j.text) == {"query": "fd rates"}


def test_llm_falls_back_and_maps_throttling():
    rt = FakeRuntime(fail={"openai.gpt-oss-120b-1:0": "AccessDeniedException"})
    llm = BedrockLLM("r", "openai.gpt-oss-120b-1:0", "openai.gpt-oss-20b-1:0", client=rt)
    assert llm.chat([{"role": "user", "content": "q"}]).model == "openai.gpt-oss-20b-1:0"
    rt = FakeRuntime(fail={"m": "ThrottlingException"})
    with pytest.raises(QuotaExhausted):
        BedrockLLM("r", "m", None, client=rt).chat([{"role": "user", "content": "q"}])


def test_embedders():
    rt = FakeRuntime()
    cohere = BedrockEmbedder("r", "cohere.embed-multilingual-v3", 1024, client=rt)
    assert len(cohere.embed(["a"] * 100, "passage")) == 100 and len(rt.calls) == 2        # batches of 96
    assert rt.calls[0][1]["input_type"] == "search_document"
    titan = BedrockEmbedder("r", "amazon.titan-embed-text-v2:0", 512, client=FakeRuntime())
    assert [len(v) for v in titan.embed(["a", "b"], "query")] == [512, 512]
    with pytest.raises(ProviderError):
        BedrockEmbedder("r", "amazon.titan-embed-text-v2:0", 768, client=rt)
    with pytest.raises(ProviderError):
        BedrockEmbedder("r", "cohere.embed-multilingual-v3", 768, client=rt)


def test_textract_lines():
    assert TextractOCR("r", client=FakeRuntime()).image_to_text(b"png") == "Annual fee Rs 499\n+ GST"


@pytest.fixture
def clean_env():
    import os
    saved = dict(os.environ)                  # load_settings fills os.environ from the profile (setdefault)
    yield
    os.environ.clear()
    os.environ.update(saved)


def test_profiles_and_database_url(monkeypatch, tmp_path, clean_env):
    from core import config
    for k in ("APP_ENV", "LLM_PROVIDER", "EMBED_DIM", "DATABASE_URL", "POSTGRES_HOST", "POSTGRES_PASSWORD",
              "POSTGRES_PORT", "POSTGRES_USER", "POSTGRES_DB", "POSTGRES_SSLMODE", "EMBED_PROVIDER", "EMBED_MODEL",
              "LLM_MODEL", "LLM_FAST_MODEL", "OCR_PROVIDER", "AWS_REGION", "STT_PROVIDER", "ANSWER_THREADS",
              "REFRESH_DAILY_AT", "REFRESH_UTC_OFFSET", "LOG_LEVEL", "ALLOWED_ORIGINS"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("APP_ENV", "prod")
    monkeypatch.setenv("POSTGRES_HOST", "db.example.rds.amazonaws.com")
    monkeypatch.setenv("POSTGRES_PASSWORD", "p@ss/word")
    s = config.load_settings(tmp_path / "no.env")
    assert s.llm_provider == "bedrock" and s.embed_dim == 1024 and s.ocr_provider == "textract"
    assert s.database_url == "postgresql://au:p%40ss%2Fword@db.example.rds.amazonaws.com:5432/au_assistant?sslmode=require"
    monkeypatch.setenv("LLM_PROVIDER", "groq")                       # real environment wins over the profile
    assert config.load_settings(tmp_path / "no.env").llm_provider == "groq"


def test_schema_takes_dimension(monkeypatch):
    from core.db import apply_schema
    seen = []
    conn = type("C", (), {"execute": lambda self, sql: seen.append(sql), "commit": lambda self: None})()
    monkeypatch.setenv("EMBED_DIM", "1024")
    apply_schema(conn)
    assert "vector(1024)" in seen[0] and "vector(768)" not in seen[0]


def test_cloudformation_references_resolve():
    yaml = pytest.importorskip("yaml")

    class Loader(yaml.SafeLoader):
        pass

    for tag in ("!Ref", "!GetAtt", "!Sub", "!If", "!Not", "!Equals", "!Join", "!Select"):
        Loader.add_constructor(tag, lambda loader, node, t=tag: {t: (loader.construct_scalar(node) if isinstance(
            node, yaml.ScalarNode) else loader.construct_sequence(node, deep=True))})
    text = (ROOT / "infra" / "aws" / "template.yaml").read_text(encoding="utf-8")
    assert "&" not in re.sub(r"#.*", "", text) and "*app" not in text           # CloudFormation: no YAML anchors
    t = yaml.load(text, Loader=Loader)
    known = set(t["Parameters"]) | set(t["Resources"]) | {"AWS::Region", "AWS::AccountId", "AWS::StackName"}
    refs = re.findall(r"!Ref\s+([A-Za-z:]+)", text) + re.findall(r"!GetAtt\s+([A-Za-z]+)\.", text)
    refs += [r.split(".")[0] for r in re.findall(r"\$\{([A-Za-z:.]+)\}", text)]
    missing = sorted({r for r in refs if r not in known})
    assert not missing, missing
    for need in ("Database", "ApiService", "NightlyRefresh", "CpuScaling", "TaskRole", "AdminKeySecret"):
        assert need in t["Resources"]
    api_env = {e["Name"] for e in t["Resources"]["ApiTaskDefinition"]["Properties"]["ContainerDefinitions"][0]["Environment"]}
    ref_env = {e["Name"] for e in t["Resources"]["RefreshTaskDefinition"]["Properties"]["ContainerDefinitions"][0]["Environment"]}
    assert api_env == ref_env and "POSTGRES_HOST" in api_env


def test_refresh_cli_rejects_unknown_preset():
    from ingest.refresh import main
    assert main(["nope"]) == 1 and main(["url"]) == 1


def test_ready_without_keys_on_bedrock():
    from types import SimpleNamespace

    from fastapi.testclient import TestClient

    from api.app import create_app
    from api.support import MemoryCache, MemoryLimiter
    from tests.test_api import FakeAssistant, FakeStore
    s = SimpleNamespace(log_level="WARNING", env="prod", redis_url="", allowed_origins=[], llm_provider="bedrock",
                        embed_provider="bedrock", groq_api_keys=[], gemini_api_keys=[])
    with TestClient(create_app(s, FakeAssistant(), FakeStore(), MemoryCache(), MemoryLimiter())) as c:
        r = c.get("/ready").json()
    assert r["llm_keys"] and r["embedding_keys"]


def test_prod_hides_docs_and_demo(monkeypatch):
    from types import SimpleNamespace

    from fastapi.testclient import TestClient

    from api.app import create_app
    from api.support import MemoryCache, MemoryLimiter
    from tests.test_api import FakeAssistant, FakeStore
    monkeypatch.delenv("SHOW_DEV_PAGES", raising=False)
    s = SimpleNamespace(log_level="WARNING", env="prod", redis_url="", allowed_origins=[], llm_provider="bedrock",
                        embed_provider="bedrock", groq_api_keys=[], gemini_api_keys=[])
    c = TestClient(create_app(s, FakeAssistant(), FakeStore(), MemoryCache(), MemoryLimiter()))
    assert c.get("/docs").status_code == 404 and c.get("/demo/").status_code == 404
    assert c.get("/widget/au-assistant.js").status_code == 200
    monkeypatch.setenv("SHOW_DEV_PAGES", "1")
    c = TestClient(create_app(s, FakeAssistant(), FakeStore(), MemoryCache(), MemoryLimiter()))
    assert c.get("/docs").status_code == 200