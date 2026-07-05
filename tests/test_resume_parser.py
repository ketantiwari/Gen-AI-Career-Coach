from __future__ import annotations

from unittest.mock import MagicMock
import pytest
from src.resume_parser import get_resume_fingerprint, extract_text_from_pdf


def test_get_resume_fingerprint():
    data = b"hello pdf"
    fingerprint = get_resume_fingerprint(data)
    assert len(fingerprint) == 64
    # Expected SHA-256 for b"hello pdf"
    assert fingerprint == "9f275d73a74baf528734b92128a320df66ae66dab4935c842d8c3879d498e3f4"



def test_extract_text_from_pdf_mocked(mocker):
    # Mock PdfReader to prevent parsing of raw binary format in unit test
    mock_page1 = MagicMock()
    mock_page1.extract_text.return_value = "  Page 1   Content  "
    mock_page2 = MagicMock()
    mock_page2.extract_text.return_value = "Page 2 Content"

    mock_reader = MagicMock()
    mock_reader.pages = [mock_page1, mock_page2]

    mocker.patch("src.resume_parser.PdfReader", return_value=mock_reader)

    result = extract_text_from_pdf(b"dummy pdf bytes")
    # Output should join and normalize whitespace
    assert result == "Page 1 Content Page 2 Content"
