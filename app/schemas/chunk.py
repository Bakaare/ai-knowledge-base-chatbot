from datetime import datetime

from pydantic import BaseModel
from pydantic import ConfigDict


class DocumentChunkResponse(BaseModel):
    id: int
    document_id: int
    page_number: int
    chunk_index: int
    text: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
