from datetime import datetime

from pydantic import BaseModel
from pydantic import ConfigDict


class DocumentCreate(BaseModel):
    title: str
    original_filename: str
    stored_filename: str
    file_path: str
    file_size: int
    mime_type: str
    upload_status: str = "uploaded"
    processing_status: str = "pending"
    processing_error: str | None = None
    total_pages: int | None = None


class DocumentResponse(BaseModel):
    id: int
    title: str
    original_filename: str
    stored_filename: str
    file_path: str
    file_size: int
    mime_type: str
    upload_status: str
    processing_status: str
    processing_error: str | None
    total_pages: int | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]
    total: int
