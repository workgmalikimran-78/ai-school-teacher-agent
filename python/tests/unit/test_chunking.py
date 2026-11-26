from app.core.config import Settings
from app.data.ingestion.chunking import split_into_chunks


def test_split_into_chunks_respects_configured_chunk_size():
    settings = Settings(_env_file=None, chunk_size=50, chunk_overlap=10)

    chunks = split_into_chunks("A" * 120, settings)

    assert len(chunks) > 1
    assert all(len(chunk) <= 50 for chunk in chunks)


def test_split_into_chunks_drops_blank_chunks():
    settings = Settings(_env_file=None, chunk_size=1000, chunk_overlap=0)

    chunks = split_into_chunks("   \n\n   ", settings)

    assert chunks == []
