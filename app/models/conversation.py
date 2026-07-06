from sqlalchemy import Integer
from sqlalchemy import Text
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from app.database import Base
from app.models.base import TimestampedIdMixin


class Conversation(TimestampedIdMixin, Base):
    """Stores user questions and generated RAG answers."""

    __tablename__ = "conversations"

    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    citations_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    retrieved_chunks: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
