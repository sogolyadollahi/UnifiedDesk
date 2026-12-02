from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import MessageDirection, MessageSenderType


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=10_000)
    content_type: Literal["text"] = "text"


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
