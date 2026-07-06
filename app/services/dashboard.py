from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.config import Settings
from app.services.analytics import AnalyticsService


@dataclass(frozen=True)
class DashboardStat:
    label: str
    value: str
    description: str


class DashboardService:
    """Provides dashboard summary data for the placeholder Phase 1 UI."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self.analytics_service = AnalyticsService(db=db, settings=settings)

    def get_stats(self) -> list[DashboardStat]:
        summary = self.analytics_service.get_summary()
        return [
            DashboardStat(
                label="Documents",
                value=summary["documents"],
                description="Uploaded knowledge base files.",
            ),
            DashboardStat(
                label="Chunks",
                value=summary["chunks"],
                description="Extracted passages available for retrieval.",
            ),
            DashboardStat(
                label="Embeddings",
                value=summary["embeddings"],
                description="Local vectors available for semantic search.",
            ),
            DashboardStat(
                label="Chats",
                value=summary["chats"],
                description=f"Saved AI conversations. Searches: {summary['searches']}",
            ),
        ]
