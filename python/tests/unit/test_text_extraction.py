from unittest.mock import MagicMock, patch

import pytest

from app.core.exceptions import AppError
from app.data.ingestion.text_extraction import extract_pages


def test_extract_pages_from_txt_file():
    pages = extract_pages("notes.txt", "Fractions are parts of a whole.".encode("utf-8"))

    assert pages == [(None, "Fractions are parts of a whole.")]


def test_extract_pages_from_pdf_file():
    fake_page_1 = MagicMock()
    fake_page_1.extract_text.return_value = "Page one content."
    fake_page_2 = MagicMock()
    fake_page_2.extract_text.return_value = "Page two content."

    with patch("app.data.ingestion.text_extraction.PdfReader") as mock_reader:
        mock_reader.return_value.pages = [fake_page_1, fake_page_2]
        pages = extract_pages("textbook.pdf", b"irrelevant-bytes")

    assert pages == [(1, "Page one content."), (2, "Page two content.")]


def test_extract_pages_skips_blank_pdf_pages():
    blank_page = MagicMock()
    blank_page.extract_text.return_value = "   "
    content_page = MagicMock()
    content_page.extract_text.return_value = "Real content."

    with patch("app.data.ingestion.text_extraction.PdfReader") as mock_reader:
        mock_reader.return_value.pages = [blank_page, content_page]
        pages = extract_pages("textbook.pdf", b"irrelevant-bytes")

    assert pages == [(2, "Real content.")]


def test_extract_pages_rejects_unsupported_file_type():
    with pytest.raises(AppError) as exc_info:
        extract_pages("image.png", b"bytes")

    assert exc_info.value.status_code == 400
    assert exc_info.value.error_code == "UNSUPPORTED_FILE_TYPE"
