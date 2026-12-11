from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)

    @field_validator("question")
    @classmethod
    def strip_question(cls, value: str) -> str:
        question = value.strip()
        if not question:
            raise ValueError("Question must not be blank.")
        return question


class Citation(BaseModel):
    source_id: str
    document_id: UUID
    filename: str
    page_number: int


class ChatTurn(BaseModel):
    turn_id: UUID
    question: str
    answer: str
    citations: list[Citation]
    created_at: datetime
