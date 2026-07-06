from sqlalchemy import Integer
from sqlalchemy import Text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.database import Base
from app.models.base import TimestampedIdMixin


class SearchHistory(TimestampedIdMixin, Base):
    """Stores semantic searches for audit and analytics."""

    __tablename__ = "search_history"

    query: Mapped[str] = mapped_column(Text, nullable=False)
    results_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    result_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
