from functools import lru_cache
from pathlib import Path
from typing import Protocol

from app.core.config import get_settings


class DocumentStorage(Protocol):
    def save(self, document_id: str, filename: str, content: bytes) -> str: ...


class LocalDocumentStorage:
    """Stores uploaded source documents on local disk, keyed by the ingestion pipeline's document_id.

    A stand-in for S3/object storage in later environments — swap the implementation behind this same
    `DocumentStorage` protocol without touching ingestion or API code.
    """

    def __init__(self, base_directory: str) -> None:
        self._base_directory = Path(base_directory)
        self._base_directory.mkdir(parents=True, exist_ok=True)

    def save(self, document_id: str, filename: str, content: bytes) -> str:
        destination = self._base_directory / f"{document_id}_{Path(filename).name}"
        destination.write_bytes(content)
        return str(destination)


@lru_cache
def get_document_storage() -> DocumentStorage:
    return LocalDocumentStorage(get_settings().document_storage_directory)
