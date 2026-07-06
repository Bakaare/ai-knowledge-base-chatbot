from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import Settings
from app.models.chunk import DocumentChunk
from app.models.conversation import Conversation
from app.models.document import Document
from app.models.search import SearchHistory
from app.services.vector_search import VectorSearchService


class AnalyticsService:
    """Provides dashboard analytics across documents, chunks, vectors, chats, and searches."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings

    def get_summary(self) -> dict[str, str]:
        return {
            "documents": str(self.db.query(func.count(Document.id)).scalar() or 0),
            "chunks": str(self.db.query(func.count(DocumentChunk.id)).scalar() or 0),
            "embeddings": str(VectorSearchService(self.settings).count_vectors()),
            "chats": str(self.db.query(func.count(Conversation.id)).scalar() or 0),
            "searches": str(self.db.query(func.count(SearchHistory.id)).scalar() or 0),
        }
