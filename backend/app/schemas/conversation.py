from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ConversationPriority, ConversationStatus


class CustomerSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str | None


class AgentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    email: str


class TeamSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str


class ConversationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    customer: CustomerSummary
    channel: str
    status: ConversationStatus
    priority: ConversationPriority
    assignee: AgentSummary | None
    team: TeamSummary | None
    tags: list[str]
    intent: str | None
    sentiment: float | None
    last_message_at: datetime | None
    created_at: datetime


class ConversationDetail(ConversationSummary):
    customer_id: UUID
    assignee_id: UUID | None
    team_id: UUID | None
    resolved_at: datetime | None
    updated_at: datetime


class ConversationListResponse(BaseModel):
    items: list[ConversationSummary]
    next_cursor: str | None


class ConversationUpdate(BaseModel):
    status: ConversationStatus | None = None
    priority: ConversationPriority | None = None
    tags: list[str] | None = Field(default=None, max_length=30)


class ConversationAssignment(BaseModel):
    assignee_id: UUID | None = None
    team_id: UUID | None = None
