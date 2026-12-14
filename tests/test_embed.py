import hashlib

from ingest.embed import cache_key, vector_literal


def test_cache_key_matches_the_sql_formula():
    text = "Page: FD rates\nType: rates\n\nRate 7.25% ₹"
    assert cache_key("gemini-embedding-001", 768, text) == hashlib.md5(
        ("gemini-embedding-001|768|passage|" + text).encode("utf-8")).hexdigest()


def test_vector_literal():
    assert vector_literal([0.5, -0.25]) == "[0.5000000,-0.2500000]"