from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class NotebookInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("Notebook name must not be blank.")
        return name


class Notebook(BaseModel):
    notebook_id: UUID
    name: str
    created_at: datetime
    updated_at: datetime


class DocumentSource(BaseModel):
    document_id: UUID
    filename: str
    page_count: int
    chunk_count: int
