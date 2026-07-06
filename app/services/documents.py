from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import Settings
from app.constants import ALLOWED_FILE_EXTENSIONS
from app.constants import ALLOWED_MIME_TYPES
from app.constants import MAX_UPLOAD_SIZE_BYTES
from app.constants import PROCESSING_STATUS_COMPLETED
from app.constants import PROCESSING_STATUS_FAILED
from app.constants import PROCESSING_STATUS_PENDING
from app.models.document import Document
from app.models.chunk import DocumentChunk
from app.schemas.document import DocumentCreate
from app.utils.files import format_file_size
from app.utils.files import sanitize_filename
from app.services.vector_search import VectorSearchService


class DocumentServiceError(Exception):
    """Raised when document operations fail validation or lookup."""

    def __init__(self, message: str, error: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.error = error
        self.status_code = status_code


class DocumentService:
    """Handles PDF document upload, metadata persistence, listing, lookup, and deletion."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.upload_dir = settings.upload_dir
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    async def upload_document(self, file: UploadFile) -> Document:
        original_filename = sanitize_filename(file.filename or "")
        self._validate_filename(original_filename)
        self._validate_mime_type(file.content_type)
        self._ensure_filename_is_unique(original_filename)

        content = await file.read()
        self._validate_file_content(content)

        stored_filename = self._build_stored_filename(original_filename)
        file_path = self.upload_dir / stored_filename
        file_path.write_bytes(content)

        document_data = DocumentCreate(
            title=Path(original_filename).stem,
            original_filename=original_filename,
            stored_filename=stored_filename,
            file_path=str(file_path),
            file_size=len(content),
            mime_type=file.content_type or "application/pdf",
            upload_status="uploaded",
            processing_status=PROCESSING_STATUS_PENDING,
            processing_error=None,
            total_pages=None,
        )

        document = Document(**document_data.model_dump())
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def list_documents(self) -> list[Document]:
        return (
            self.db.query(Document)
            .order_by(Document.created_at.desc(), Document.id.desc())
            .all()
        )

    def get_document(self, document_id: int) -> Document:
        document = self.db.get(Document, document_id)
        if document is None:
            raise DocumentServiceError(
                message="Document was not found.",
                error="document_not_found",
                status_code=404,
            )
        return document

    def delete_document(self, document_id: int) -> None:
        document = self.get_document(document_id)
        file_path = Path(document.file_path)

        if file_path.exists():
            file_path.unlink()

        VectorSearchService(settings=self.settings).delete_vectors(document_id)
        self.db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).delete()
        self.db.delete(document)
        self.db.commit()

    def get_dashboard_summary(self) -> dict[str, str]:
        total_documents = self.db.query(func.count(Document.id)).scalar() or 0
        total_size = self.db.query(func.coalesce(func.sum(Document.file_size), 0)).scalar() or 0
        processed_documents = (
            self.db.query(func.count(Document.id))
            .filter(Document.processing_status == PROCESSING_STATUS_COMPLETED)
            .scalar()
            or 0
        )
        pending_documents = (
            self.db.query(func.count(Document.id))
            .filter(Document.processing_status == PROCESSING_STATUS_PENDING)
            .scalar()
            or 0
        )
        failed_documents = (
            self.db.query(func.count(Document.id))
            .filter(Document.processing_status == PROCESSING_STATUS_FAILED)
            .scalar()
            or 0
        )
        total_chunks = self.db.query(func.count(DocumentChunk.id)).scalar() or 0
        last_upload = (
            self.db.query(Document)
            .order_by(Document.created_at.desc(), Document.id.desc())
            .first()
        )

        return {
            "total_documents": str(total_documents),
            "total_uploaded_size": format_file_size(int(total_size)),
            "last_upload": last_upload.created_at.strftime("%Y-%m-%d %H:%M UTC") if last_upload else "No uploads yet",
            "storage_location": str(self.upload_dir),
            "processed_documents": str(processed_documents),
            "pending_documents": str(pending_documents),
            "failed_documents": str(failed_documents),
            "total_chunks": str(total_chunks),
        }

    def _validate_filename(self, filename: str) -> None:
        if not filename:
            raise DocumentServiceError(
                message="Please choose a PDF file to upload.",
                error="missing_filename",
            )

        if Path(filename).suffix.lower() not in ALLOWED_FILE_EXTENSIONS:
            raise DocumentServiceError(
                message="Only PDF files are supported.",
                error="invalid_file_extension",
            )

    def _validate_mime_type(self, mime_type: str | None) -> None:
        if mime_type not in ALLOWED_MIME_TYPES:
            raise DocumentServiceError(
                message="Invalid file type. Please upload a valid PDF document.",
                error="invalid_mime_type",
            )

    def _ensure_filename_is_unique(self, original_filename: str) -> None:
        duplicate = (
            self.db.query(Document)
            .filter(Document.original_filename == original_filename)
            .first()
        )
        if duplicate is not None:
            raise DocumentServiceError(
                message="A document with this filename already exists.",
                error="duplicate_filename",
                status_code=409,
            )

    def _validate_file_content(self, content: bytes) -> None:
        if not content:
            raise DocumentServiceError(
                message="The uploaded file is empty.",
                error="empty_file",
            )

        if len(content) > MAX_UPLOAD_SIZE_BYTES:
            raise DocumentServiceError(
                message=f"File size exceeds the {format_file_size(MAX_UPLOAD_SIZE_BYTES)} limit.",
                error="file_too_large",
            )

        if not content.startswith(b"%PDF-"):
            raise DocumentServiceError(
                message="The uploaded file appears to be corrupted or is not a valid PDF.",
                error="invalid_pdf_content",
            )

    def _build_stored_filename(self, original_filename: str) -> str:
        extension = Path(original_filename).suffix.lower()
        while True:
            stored_filename = f"{uuid4().hex}{extension}"
            if not (self.upload_dir / stored_filename).exists():
                return stored_filename
