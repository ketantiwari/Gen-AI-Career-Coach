from __future__ import annotations

from src.config import CONFIG, AppConfig


def test_config_defaults():
    # Verify that the AppConfig dataclass loads expected default fields
    assert CONFIG.embedding_model == "sentence-transformers/all-MiniLM-L6-v2"
    assert CONFIG.chunk_size == 800
    assert CONFIG.chunk_overlap == 120
    assert CONFIG.top_k == 4
    assert CONFIG.index_dir == "data/indexes"
    assert CONFIG.cache_dir == "data/cache"
    assert isinstance(CONFIG.index_ttl_hours, int)
    assert isinstance(CONFIG.cache_ttl_seconds, int)
    assert CONFIG.llm_provider in ("google", "openai")
