import io

from pypdf import PdfReader

from app.core.exceptions import AppError

SUPPORTED_EXTENSIONS = {".txt", ".pdf"}


def extract_pages(filename: str, content: bytes) -> list[tuple[int | None, str]]:
    """Extracts text from an uploaded document.

    Returns a list of (page_number, text) pairs — `page_number` is 1-indexed for PDFs and `None` for
    plain-text uploads, which have no concept of pages.
    """
    extension = _extension_of(filename)

    if extension == ".txt":
        return [(None, content.decode("utf-8", errors="replace"))]

    if extension == ".pdf":
        reader = PdfReader(io.BytesIO(content))
        pages = [(index + 1, page.extract_text() or "") for index, page in enumerate(reader.pages)]
        return [(page_number, text) for page_number, text in pages if text.strip()]

    raise AppError(
        f"Unsupported file type '{extension}'. Supported types: {sorted(SUPPORTED_EXTENSIONS)}",
        status_code=400,
        error_code="UNSUPPORTED_FILE_TYPE",
    )


def _extension_of(filename: str) -> str:
    if "." not in filename:
        return ""
    return "." + filename.rsplit(".", 1)[-1].lower()
