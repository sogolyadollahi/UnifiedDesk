from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import MessageDirection, MessageSenderType


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=10_000)
    content_type: Literal["text"] = "text"

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        content = value.strip()
        if not content:
            raise ValueError("Message content cannot be blank")
        return content


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    direction: MessageDirection
    sender_type: MessageSenderType
    content: str
    content_type: str
    ai_meta: dict[str, Any]
    created_at: datetime


class MessageListResponse(BaseModel):
    items: list[MessageRead]
    next_cursor: str | None
