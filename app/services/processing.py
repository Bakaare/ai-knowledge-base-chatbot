from sqlalchemy.orm import Session

from app.config import Settings
from app.constants import PROCESSING_STATUS_COMPLETED
from app.constants import PROCESSING_STATUS_FAILED
from app.constants import PROCESSING_STATUS_PENDING
from app.constants import PROCESSING_STATUS_PROCESSING
from app.models.chunk import DocumentChunk
from app.models.document import Document
from app.services.chunking import ChunkingService
from app.services.embeddings import EmbeddingService
from app.services.pdf import PDFService
from app.services.vector_search import VectorSearchService
from app.utils.logging import logger


class ProcessingService:
    """Runs extraction, chunking, embedding, and vector indexing for documents."""

    def __init__(
        self,
        db: Session,
        settings: Settings,
        pdf_service: PDFService | None = None,
        chunking_service: ChunkingService | None = None,
        embedding_service: EmbeddingService | None = None,
        vector_service: VectorSearchService | None = None,
    ) -> None:
        self.db = db
        self.settings = settings
        self.pdf_service = pdf_service or PDFService()
        self.chunking_service = chunking_service or ChunkingService()
        self.embedding_service = embedding_service or EmbeddingService(settings=settings)
        self.vector_service = vector_service or VectorSearchService(settings=settings)

    def process_document(self, document_id: int) -> Document:
        document = self.db.get(Document, document_id)
        if document is None:
            raise ValueError("Document was not found.")

        logger.info("Starting document processing: document_id=%s", document_id)
        self._set_status(document, PROCESSING_STATUS_PROCESSING)

        try:
            self._clear_existing_processing(document_id)

            pages = self.pdf_service.extract_pages(document.file_path)
            document.total_pages = len(pages)

            text_chunks = self.chunking_service.chunk_pages(pages)
            if not text_chunks:
                raise ValueError("No extractable text was found in this PDF.")

            chunks: list[DocumentChunk] = []
            for text_chunk in text_chunks:
                chunk = DocumentChunk(
                    document_id=document.id,
                    page_number=text_chunk.page_number,
                    chunk_index=text_chunk.chunk_index,
                    text=text_chunk.text,
                )
                self.db.add(chunk)
                chunks.append(chunk)

            self.db.flush()

            embeddings = self.embedding_service.create_embeddings([chunk.text for chunk in chunks])
            if len(embeddings) != len(chunks):
                raise ValueError("Embedding count did not match chunk count.")

            vectors = [
                {
                    "chunk_id": chunk.id,
                    "document_id": document.id,
                    "page_number": chunk.page_number,
                    "chunk_index": chunk.chunk_index,
                    "embedding": embedding,
                    "text": chunk.text,
                }
                for chunk, embedding in zip(chunks, embeddings, strict=True)
            ]
            self.vector_service.add_vectors(vectors)

            document.processing_status = PROCESSING_STATUS_COMPLETED
            document.processing_error = None
            self.db.commit()
            self.db.refresh(document)
            logger.info("Completed document processing: document_id=%s chunks=%s", document_id, len(chunks))
            return document
        except Exception as exc:
            self.db.rollback()
            self.vector_service.delete_vectors(document_id)
            failed_document = self.db.get(Document, document_id)
            if failed_document is not None:
                failed_document.processing_status = PROCESSING_STATUS_FAILED
                failed_document.processing_error = str(exc)
                self.db.commit()
                self.db.refresh(failed_document)
                logger.error("Document processing failed: document_id=%s error=%s", document_id, exc)
                return failed_document

            logger.error("Document processing failed after document disappeared: document_id=%s error=%s", document_id, exc)
            raise

    def mark_pending(self, document: Document) -> Document:
        document.processing_status = PROCESSING_STATUS_PENDING
        document.processing_error = None
        self.db.commit()
        self.db.refresh(document)
        return document

    def _set_status(self, document: Document, status: str) -> None:
        document.processing_status = status
        document.processing_error = None
        self.db.commit()
        self.db.refresh(document)

    def _clear_existing_processing(self, document_id: int) -> None:
        self.vector_service.delete_vectors(document_id)
        self.db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).delete(
            synchronize_session=False
        )
        self.db.expire_all()
        self.db.flush()
        logger.info("Cleared existing processing artifacts: document_id=%s", document_id)
