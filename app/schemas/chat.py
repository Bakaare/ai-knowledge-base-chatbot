from datetime import datetime
from typing import Any

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field

from app.constants import DEFAULT_TOP_K
from app.constants import MAX_QUESTION_LENGTH


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=MAX_QUESTION_LENGTH)
    top_k: int = Field(default=DEFAULT_TOP_K, ge=1, le=10)


class CitationResponse(BaseModel):
    document_id: int
    document_title: str
    page_number: int
    chunk_id: int
    snippet: str
    score: float


class ChatResponse(BaseModel):
    answer: str
    citations: list[CitationResponse]
    conversation_id: int


class ConversationHistoryResponse(BaseModel):
    id: int
    question: str
    answer: str
    citations: list[dict[str, Any]]
    retrieved_chunks: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
