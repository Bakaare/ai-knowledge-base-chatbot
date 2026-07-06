from datetime import datetime
from typing import Any

from pydantic import BaseModel
from pydantic import ConfigDict
from pydantic import Field

from app.constants import DEFAULT_TOP_K
from app.constants import MAX_QUESTION_LENGTH


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=MAX_QUESTION_LENGTH)
    top_k: int = Field(default=DEFAULT_TOP_K, ge=1, le=20)


class SearchResultResponse(BaseModel):
    document_id: int
    document_title: str
    page_number: int
    chunk_id: int
    snippet: str
    score: float


class SearchResponse(BaseModel):
    results: list[SearchResultResponse]
    search_id: int


class SearchHistoryResponse(BaseModel):
    id: int
    query: str
    results: list[dict[str, Any]]
    result_count: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
