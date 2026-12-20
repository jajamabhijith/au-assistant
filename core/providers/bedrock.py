"""
Amazon Bedrock (production, AWS finals) behind the same interfaces as the local providers - switched by config only:

    LLM_PROVIDER=bedrock    LLM_MODEL=openai.gpt-oss-120b-1:0   LLM_FAST_MODEL=openai.gpt-oss-20b-1:0
                            (the SAME gpt-oss models used locally on Groq; any Converse model id works, e.g. Claude)
    EMBED_PROVIDER=bedrock  EMBED_MODEL=cohere.embed-multilingual-v3 (1024 dims, Hindi + English) or
                            amazon.titan-embed-text-v2:0 (256 / 512 / 1024)        EMBED_DIM=1024
    OCR_PROVIDER=textract
    AWS_REGION=ap-south-1   credentials: the ECS task role (IAM) - never access keys in .env

A different embedding model means a new index version: run the full refresh once (ingest.embed builds it, activate
switches), with EMBED_DIM set before the database is created (db/schema.sql takes the dimension from EMBED_DIM).
Throttling is retried by botocore's adaptive mode; when it still fails the caller gets QuotaExhausted, like Groq's 429.
"""

import io
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor

from core.providers.base import LLMResult, ProviderError, QuotaExhausted

THROTTLE = ("ThrottlingException", "TooManyRequestsException", "ServiceQuotaExceededException",
            "ProvisionedThroughputExceededException")
TRANSIENT = ("ModelNotReadyException", "ServiceUnavailableException", "InternalServerException", "ModelTimeoutException")
JSON_RULE = "Reply with exactly one JSON object and nothing else."


def aws_client(service: str, region: str, timeout_s: float = 60.0):
    import boto3  # imported only when used (not needed locally)
    from botocore.config import Config
    return boto3.client(service, region_name=region or None,
                        config=Config(retries={"mode": "adaptive", "max_attempts": 6}, read_timeout=timeout_s,
                                      connect_timeout=10))


def error_code(e: Exception) -> str:
    return str(getattr(e, "response", {}).get("Error", {}).get("Code", "")) or type(e).__name__


def raise_mapped(e: Exception, what: str):
    code = error_code(e)
    if code in THROTTLE:
        raise QuotaExhausted(f"{what}: {code} (Bedrock quota) - {str(e)[:160]}", wait_s=30.0) from e
    raise ProviderError(f"{what}: {code} - {str(e)[:200]}") from e


def to_converse(messages: list[dict]) -> tuple[list[dict], list[dict]]:
    """OpenAI-style messages -> (system blocks, Converse messages). Converse needs user/assistant turns that
    alternate and start with the user, so neighbours with the same role are joined."""
    system, turns = [], []
    for m in messages:
        text = m.get("content") or ""
        if m["role"] == "system":
            system.append({"text": text})
            continue
        role = "assistant" if m["role"] == "assistant" else "user"
        if turns and turns[-1]["role"] == role:
            turns[-1]["content"][0]["text"] += "\n\n" + text
        else:
            turns.append({"role": role, "content": [{"text": text}]})
    if turns and turns[0]["role"] != "user":
        turns.insert(0, {"role": "user", "content": [{"text": "(conversation continues)"}]})
    return system, turns


def first_json(text: str) -> str:
    m = re.search(r"\{.*\}", text or "", re.S)
    return m.group(0) if m else (text or "")


class BedrockLLM:
    def __init__(self, region: str, model: str, fast_model: str | None = None, timeout_s: float = 60.0, client=None):
        self.model, self.fallback_model = model, fast_model
        self.client = client or aws_client("bedrock-runtime", region, timeout_s)

    def _once(self, messages, model, max_tokens, temperature, json_mode, reasoning) -> LLMResult:
        system, turns = to_converse(messages)
        if json_mode:
            system.append({"text": JSON_RULE})
        args = {"modelId": model, "messages": turns,
                "inferenceConfig": {"maxTokens": max_tokens, "temperature": temperature}}
        if system:
            args["system"] = system
        if reasoning and "gpt-oss" in model:
            args["additionalModelRequestFields"] = {"reasoning_effort": reasoning}
        t0 = time.monotonic()
        try:
            r = self.client.converse(**args)
        except Exception as e:
            raise_mapped(e, f"llm {model}")
        blocks = r.get("output", {}).get("message", {}).get("content", [])
        text = "".join(b["text"] for b in blocks if "text" in b).strip()     # reasoningContent blocks are skipped
        u = r.get("usage", {})
        return LLMResult(text=first_json(text) if json_mode else text, model=model,
                         tokens_in=u.get("inputTokens", 0), tokens_out=u.get("outputTokens", 0),
                         latency_ms=r.get("metrics", {}).get("latencyMs") or int((time.monotonic() - t0) * 1000))

    def chat(self, messages, *, model=None, max_tokens=1500, temperature=0.1, json_mode=False, reasoning=None) -> LLMResult:
        model = model or self.model
        try:
            res = self._once(messages, model, max_tokens, temperature, json_mode, reasoning)
        except ProviderError:
            if not self.fallback_model or model == self.fallback_model:
                raise
            res = self._once(messages, self.fallback_model, max_tokens, temperature, json_mode, reasoning)
        if not res.text and not json_mode:              # the whole budget went to reasoning: once more, roomier
            res = self._once(messages, res.model, max(max_tokens, 4000), temperature, json_mode, "low")
        return res


class BedrockEmbedder:
    """Cohere Embed Multilingual v3 (batches of 96, query/document input types) or Titan Text Embeddings v2."""

    def __init__(self, region: str, model: str = "cohere.embed-multilingual-v3", dim: int = 1024, client=None,
                 workers: int = 8):
        self.model_id, self.dim, self.workers = model, dim, workers
        if model.startswith("amazon.titan-embed-text-v2") and dim not in (256, 512, 1024):
            raise ProviderError(f"Titan v2 supports 256/512/1024 dimensions, not {dim} (set EMBED_DIM)")
        if model.startswith("cohere.embed") and dim != 1024:
            raise ProviderError(f"{model} returns 1024 dimensions; set EMBED_DIM=1024")
        self.client = client or aws_client("bedrock-runtime", region)

    def _invoke(self, body: dict) -> dict:
        try:
            r = self.client.invoke_model(modelId=self.model_id, body=json.dumps(body),
                                         contentType="application/json", accept="application/json")
        except Exception as e:
            raise_mapped(e, f"embed {self.model_id}")
        raw = r["body"].read() if hasattr(r["body"], "read") else r["body"]
        return json.loads(raw)

    def embed(self, texts, kind):
        if not texts:
            return []
        if self.model_id.startswith("cohere.embed"):
            kind_name = "search_query" if kind == "query" else "search_document"
            out = []
            for i in range(0, len(texts), 96):
                out += self._invoke({"texts": [t[:2048] for t in texts[i:i + 96]], "input_type": kind_name,
                                     "truncate": "END"})["embeddings"]
            return out
        one = lambda t: self._invoke({"inputText": t[:8000], "dimensions": self.dim, "normalize": True})["embedding"]  # noqa: E731
        if len(texts) == 1:
            return [one(texts[0])]
        with ThreadPoolExecutor(max_workers=self.workers) as pool:   # Titan takes one text per call
            return list(pool.map(one, texts))


class TextractOCR:
    """Amazon Textract per page image (synchronous API: no S3 bucket needed). Same pdf_to_text as TesseractOCR."""

    def __init__(self, region: str, dpi: int = 200, client=None):
        self.dpi = dpi
        self.client = client or aws_client("textract", region)

    def image_to_text(self, png: bytes) -> str:
        try:
            r = self.client.detect_document_text(Document={"Bytes": png})
        except Exception as e:
            raise_mapped(e, "textract")
        return "\n".join(b["Text"] for b in r.get("Blocks", []) if b.get("BlockType") == "LINE")

    def pdf_to_text(self, pdf: bytes) -> list[str]:
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(pdf)
        pages = []
        try:
            for i in range(len(doc)):
                buf = io.BytesIO()
                doc[i].render(scale=self.dpi / 72).to_pil().convert("L").save(buf, format="PNG")
                pages.append(self.image_to_text(buf.getvalue()))
        finally:
            doc.close()
        return pages