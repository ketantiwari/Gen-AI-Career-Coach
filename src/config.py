from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class AppConfig:
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chunk_size: int = 800
    chunk_overlap: int = 120
    top_k: int = 4
    index_dir: str = "data/indexes"
    index_ttl_hours: int = int(os.getenv("INDEX_TTL_HOURS", "6"))
    cache_dir: str = "data/cache"
    cache_ttl_seconds: int = int(os.getenv("CACHE_TTL_SECONDS", "600"))
    ats_use_llm: bool = os.getenv("ATS_USE_LLM", "false").lower() == "true"
    ats_llm_provider: str = os.getenv("ATS_LLM_PROVIDER", "groq")
    groq_api_key: str | None = os.getenv("GROQ_API_KEY")
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
    llm_provider: str = os.getenv("LLM_PROVIDER", "google")
    google_model: str = os.getenv("GOOGLE_MODEL", "gemini-1.5-flash")
    google_api_key: str | None = os.getenv("GOOGLE_API_KEY")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    openai_api_key: str | None = os.getenv("OPENAI_API_KEY")


CONFIG = AppConfig()
