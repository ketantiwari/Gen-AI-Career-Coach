from __future__ import annotations

import hashlib
import os

from diskcache import Cache

from src.config import CONFIG
from src.logger import get_logger
from src.prompts import SYSTEM_PROMPT, build_user_prompt
from src.vector_store import load_faiss_index

logger = get_logger("rag_pipeline")


def _normalize_question(question: str) -> str:
    return " ".join(question.strip().lower().split())


def _cache_key(index_path: str, question: str, provider: str, model_name: str, context: str) -> str:
    context_fingerprint = hashlib.sha256(context.encode("utf-8")).hexdigest()
    payload = (
        f"{os.path.abspath(index_path)}|{_normalize_question(question)}|"
        f"{provider}|{model_name}|{context_fingerprint}"
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def answer_question(index_path: str, question: str) -> tuple[str, bool]:
    logger.info(f"Answering question: '{question[:60]}...' using index path: {index_path}")
    
    try:
        vectorstore = load_faiss_index(index_path)
        docs = vectorstore.similarity_search(question, k=CONFIG.top_k)
        context = "\n\n".join(doc.page_content for doc in docs)
    except Exception as exc:
        logger.error(f"Failed to load FAISS index or perform similarity search: {exc}")
        raise exc

    if not context.strip():
        logger.warning(f"No relevant context retrieved from index {index_path} for question.")
        return (
            "I could not find relevant resume details. Please upload a clearer or more complete resume.",
            False,
        )

    provider = CONFIG.llm_provider.lower().strip()
    model_name = ""
    if provider == "google":
        if not CONFIG.google_api_key:
            logger.error("Attempted to use google provider, but GOOGLE_API_KEY is missing.")
            return ("Missing GOOGLE_API_KEY in .env. Add it and retry.", False)
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except Exception as exc:
            logger.error(f"Google provider import failed: {exc}")
            return (
                f"Google provider import failed ({exc}). Reinstall grpc/google packages or switch LLM_PROVIDER=openai.",
                False,
            )
        model_name = CONFIG.google_model
        llm = ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=CONFIG.google_api_key,
            temperature=0.2,
        )
    elif provider == "openai":
        if not CONFIG.openai_api_key:
            logger.error("Attempted to use openai provider, but OPENAI_API_KEY is missing.")
            return ("Missing OPENAI_API_KEY in .env. Add it and retry.", False)
        try:
            from langchain_openai import ChatOpenAI
        except Exception as exc:
            logger.error(f"OpenAI provider import failed: {exc}")
            return (f"OpenAI provider import failed ({exc}). Reinstall langchain-openai.", False)
        model_name = CONFIG.openai_model
        llm = ChatOpenAI(
            model=model_name,
            api_key=CONFIG.openai_api_key,
            temperature=0.2,
        )
    else:
        logger.error(f"Unsupported LLM_PROVIDER configured: {provider}")
        return ("Unsupported LLM_PROVIDER. Use 'google' or 'openai'.", False)

    logger.info(f"Using LLM provider '{provider}' with model '{model_name}'")

    os.makedirs(CONFIG.cache_dir, exist_ok=True)
    cache = Cache(CONFIG.cache_dir)
    key = _cache_key(
        index_path=index_path,
        question=question,
        provider=provider,
        model_name=model_name,
        context=context,
    )
    cached_answer = cache.get(key)
    if cached_answer:
        logger.info("Cache hit. Returning cached advice response.")
        return (cached_answer, True)

    logger.info("Cache miss. Querying LLM API...")
    prompt = build_user_prompt(context=context, question=question)
    try:
        response = llm.invoke(
            [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ]
        )
        answer = response.content
    except Exception as exc:
        logger.error(f"LLM invocation failed: {exc}")
        raise exc

    if isinstance(answer, str) and answer.strip():
        logger.info(f"Caching fresh response of length {len(answer)}")
        cache.set(key, answer, expire=CONFIG.cache_ttl_seconds)
    return (answer, False)

