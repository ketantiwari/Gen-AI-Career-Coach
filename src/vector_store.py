from __future__ import annotations

import json
import os
import shutil
import time

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from src.config import CONFIG
from src.logger import get_logger

logger = get_logger("vector_store")


def _get_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(model_name=CONFIG.embedding_model)


def _metadata_path() -> str:
    return os.path.join(CONFIG.index_dir, "metadata.json")


def _load_metadata() -> dict:
    path = _metadata_path()
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read().strip()
        if not raw:
            return {}
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _save_metadata(metadata: dict) -> None:
    os.makedirs(CONFIG.index_dir, exist_ok=True)
    with open(_metadata_path(), "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)


def _touch_metadata(resume_id: str, index_path: str) -> None:
    metadata = _load_metadata()
    now = int(time.time())
    entry = metadata.get(resume_id, {})
    entry["index_path"] = index_path
    entry["created_at"] = entry.get("created_at", now)
    entry["last_accessed_at"] = now
    metadata[resume_id] = entry
    _save_metadata(metadata)


def cleanup_expired_indexes() -> None:
    logger.info("Starting expired vector indexes cleanup check")
    ttl_seconds = max(CONFIG.index_ttl_hours, 1) * 3600
    cutoff = int(time.time()) - ttl_seconds
    metadata = _load_metadata()
    updated = {}
    cleaned_count = 0
    for resume_id, entry in metadata.items():
        last_accessed = int(entry.get("last_accessed_at", 0))
        index_path = entry.get("index_path", "")
        if last_accessed >= cutoff and os.path.isdir(index_path):
            updated[resume_id] = entry
        elif index_path and os.path.isdir(index_path):
            logger.info(f"Removing expired FAISS index directory: {index_path}")
            shutil.rmtree(index_path, ignore_errors=True)
            cleaned_count += 1
    _save_metadata(updated)
    if cleaned_count > 0:
        logger.info(f"Cleaned up {cleaned_count} expired indexes.")
    else:
        logger.info("No expired indexes required cleanup.")


def get_or_build_faiss_index(resume_text: str, resume_id: str) -> tuple[str, bool]:
    os.makedirs(CONFIG.index_dir, exist_ok=True)
    cleanup_expired_indexes()
    index_path = os.path.join(CONFIG.index_dir, resume_id)
    if os.path.isdir(index_path):
        logger.info(f"Found existing FAISS index for resume_id {resume_id} at {index_path}. Reusing index.")
        _touch_metadata(resume_id=resume_id, index_path=index_path)
        return (index_path, True)

    logger.info(f"FAISS index not found for resume_id {resume_id}. Starting index build...")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CONFIG.chunk_size,
        chunk_overlap=CONFIG.chunk_overlap,
    )
    chunks = splitter.split_text(resume_text)
    logger.info(f"Split resume text into {len(chunks)} chunks (size={CONFIG.chunk_size}, overlap={CONFIG.chunk_overlap})")
    docs = [Document(page_content=chunk, metadata={"source": "resume"}) for chunk in chunks]

    logger.info(f"Initializing HuggingFace embeddings model '{CONFIG.embedding_model}'")
    embeddings = _get_embeddings()
    logger.info("Generating FAISS vector store from document chunks...")
    vectorstore = FAISS.from_documents(docs, embeddings)

    if os.path.exists(index_path):
        shutil.rmtree(index_path)
    os.makedirs(index_path, exist_ok=True)
    vectorstore.save_local(index_path)
    logger.info(f"Successfully saved built FAISS index locally to: {index_path}")
    _touch_metadata(resume_id=resume_id, index_path=index_path)
    return (index_path, False)


def load_faiss_index(index_path: str) -> FAISS:
    logger.info(f"Loading FAISS index from local storage path: {index_path}")
    embeddings = _get_embeddings()
    return FAISS.load_local(index_path, embeddings, allow_dangerous_deserialization=True)

