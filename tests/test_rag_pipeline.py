from __future__ import annotations

from src.rag_pipeline import _normalize_question, _cache_key


def test_normalize_question():
    assert _normalize_question("   What  is Python?   ") == "what is python?"


def test_cache_key():
    key1 = _cache_key("index_path", "What is Python?", "google", "gemini-1.5-flash", "context data")
    key2 = _cache_key("index_path", "what is python?", "google", "gemini-1.5-flash", "context data")
    assert key1 == key2
    assert len(key1) == 64
