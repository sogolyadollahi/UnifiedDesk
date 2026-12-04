from datetime import UTC, datetime
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


RealtimeEventType = Literal[
    "message.created",
    "conversation.updated",
    "conversation.assigned",
    "agent.status_changed",
    "typing.started",
    "typing.stopped",
]


class RealtimeEvent(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    type: RealtimeEventType
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: dict[str, Any]


def build_event(
    event_type: RealtimeEventType,
    payload: dict[str, Any],
) -> RealtimeEvent:
    return RealtimeEvent(type=event_type, payload=payload)
