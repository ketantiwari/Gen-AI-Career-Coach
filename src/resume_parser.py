from __future__ import annotations

import hashlib
from io import BytesIO

from PyPDF2 import PdfReader

from src.logger import get_logger

logger = get_logger("resume_parser")


def get_resume_fingerprint(pdf_bytes: bytes) -> str:
    logger.info("Computing SHA-256 fingerprint for uploaded resume.")
    return hashlib.sha256(pdf_bytes).hexdigest()


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    logger.info("Starting text extraction from PDF bytes...")
    try:
        reader = PdfReader(BytesIO(pdf_bytes))
        page_count = len(reader.pages)
        logger.info(f"PDF parsed successfully. Total pages to extract: {page_count}")
        pages = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            logger.info(f"Extracted {len(text)} characters from page {i+1}")
            pages.append(text)
        full_text = "\n".join(pages).strip()
        cleaned_text = " ".join(full_text.split())
        logger.info(f"Finished text extraction. Cleaned text length: {len(cleaned_text)} characters.")
        return cleaned_text
    except Exception as exc:
        logger.error(f"Error extracting text from PDF: {exc}")
        return ""

