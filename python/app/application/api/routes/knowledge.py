from fastapi import APIRouter, Form, UploadFile

from app.application.schemas.knowledge import DocumentUploadResponse
from app.core.config import get_settings
from app.data.ingestion.document_metadata import DocumentMetadata
from app.data.ingestion.pipeline import ingest_document
from app.data.vector_store.chroma_store import get_shared_vector_store
from app.infrastructure.storage.document_storage import get_document_storage
from app.quality.monitoring.tracing import tracer

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile,
    subject: str = Form(...),
    grade_level: str = Form(...),
    chapter: str | None = Form(None),
    topic: str | None = Form(None),
    curriculum: str | None = Form(None),
    source: str | None = Form(None),
) -> DocumentUploadResponse:
    content = await file.read()
    metadata = DocumentMetadata(
        subject=subject, grade_level=grade_level, chapter=chapter, topic=topic, curriculum=curriculum, source=source
    )

    with tracer.start_as_current_span("ingestion_pipeline.invoke"):
        result = await ingest_document(
            filename=file.filename or "upload",
            content=content,
            metadata=metadata,
            vector_store_factory=get_shared_vector_store,
            settings=get_settings(),
        )

    get_document_storage().save(result.document_id, file.filename or "upload", content)

    return DocumentUploadResponse(
        document_id=result.document_id,
        filename=file.filename or "upload",
        chunk_count=result.chunk_count,
        subject=subject,
        grade_level=grade_level,
    )
