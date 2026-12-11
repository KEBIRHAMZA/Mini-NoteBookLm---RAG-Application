from uuid import UUID

from pydantic import BaseModel


class DocumentUploadResponse(BaseModel):
    document_id: UUID
    notebook_id: UUID
    filename: str
    page_count: int
    chunk_count: int
