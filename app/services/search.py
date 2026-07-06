import json
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import Settings
from app.constants import DEFAULT_TOP_K
from app.constants import MAX_QUESTION_LENGTH
from app.models.document import Document
from app.models.search import SearchHistory
from app.services.embeddings import EmbeddingService
from app.services.embeddings import EmbeddingServiceError
from app.services.vector_search import VectorSearchService
from app.utils.logging import logger


class SearchServiceError(Exception):
    """Raised when semantic search cannot be completed."""

    def __init__(self, message: str, error: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.error = error
        self.status_code = status_code


@dataclass(frozen=True)
class SearchResult:
    document_id: int
    document_title: str
    page_number: int
    chunk_id: int
    snippet: str
    score: float


class SearchService:
    """Performs semantic vector search and records search history."""

    def __init__(
        self,
        db: Session,
        settings: Settings,
        embedding_service: EmbeddingService | None = None,
        vector_service: VectorSearchService | None = None,
    ) -> None:
        self.db = db
        self.settings = settings
        self.embedding_service = embedding_service or EmbeddingService(settings=settings)
        self.vector_service = vector_service or VectorSearchService(settings=settings)

    def search(self, query: str, top_k: int = DEFAULT_TOP_K, save_history: bool = True) -> tuple[list[SearchResult], SearchHistory | None]:
        query = self._validate_query(query)
        top_k = max(1, min(top_k, 20))

        try:
            [query_embedding] = self.embedding_service.create_embeddings([query])
        except EmbeddingServiceError as exc:
            raise SearchServiceError(
                message="Search is unavailable because embeddings could not be generated.",
                error="embedding_failed",
                status_code=503,
            ) from exc

        raw_results = self.vector_service.similarity_search(query_embedding=query_embedding, top_k=top_k)
        results = [self._format_result(result) for result in raw_results]
        history = self._save_history(query, results) if save_history else None
        logger.info("Semantic search completed: results=%s", len(results))
        return results, history

    def list_history(self) -> list[SearchHistory]:
        return (
            self.db.query(SearchHistory)
            .order_by(SearchHistory.created_at.desc(), SearchHistory.id.desc())
            .all()
        )

    def _validate_query(self, query: str) -> str:
        normalized = " ".join(query.split())
        if len(normalized) < 3:
            raise SearchServiceError("Please enter a longer question.", "query_too_short")
        if len(normalized) > MAX_QUESTION_LENGTH:
            raise SearchServiceError("Question is too long.", "query_too_long")
        return normalized

    def _format_result(self, result: dict) -> SearchResult:
        document = self.db.get(Document, result["document_id"])
        title = document.title if document else "Unknown document"
        text = result.get("text", "")
        snippet = text[:320] + ("..." if len(text) > 320 else "")
        return SearchResult(
            document_id=result["document_id"],
            document_title=title,
            page_number=result.get("page_number", 0),
            chunk_id=result["chunk_id"],
            snippet=snippet,
            score=round(float(result.get("score", 0.0)), 4),
        )

    def _save_history(self, query: str, results: list[SearchResult]) -> SearchHistory:
        payload = [result.__dict__ for result in results]
        history = SearchHistory(
            query=query,
            results_json=json.dumps(payload),
            result_count=len(results),
        )
        self.db.add(history)
        self.db.commit()
        self.db.refresh(history)
        return history
