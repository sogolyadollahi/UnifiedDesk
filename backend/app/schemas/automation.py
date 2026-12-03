from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


SUPPORTED_TRIGGERS = {
    "message_received",
    "keyword_match",
    "sentiment_negative",
    "agent_unavailable",
}
SUPPORTED_ACTIONS = {
    "add_tag",
    "set_priority",
    "assign_to_team",
    "escalate_to_human",
    "send_auto_reply",
}


class AutomationAction(BaseModel):
    type: str
    value: str | None = None

    @model_validator(mode="after")
    def validate_action(self):
        if self.type not in SUPPORTED_ACTIONS:
            raise ValueError(f"Unsupported automation action: {self.type}")
        if self.type in {"add_tag", "set_priority", "assign_to_team", "send_auto_reply"} and not self.value:
            raise ValueError(f"Action '{self.type}' requires a value")
        if self.type == "set_priority" and self.value not in {"low", "normal", "high", "urgent"}:
            raise ValueError("Invalid priority value")
        return self


class AutomationRuleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    enabled: bool = True
    trigger: str
    conditions: dict[str, Any] = Field(default_factory=dict)
    actions: list[AutomationAction] = Field(min_length=1, max_length=20)
    execution_order: int = Field(default=100, ge=0, le=10000)

    @model_validator(mode="after")
    def validate_trigger(self):
        if self.trigger not in SUPPORTED_TRIGGERS:
            raise ValueError(f"Unsupported automation trigger: {self.trigger}")
        return self


class AutomationRuleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    enabled: bool | None = None
    trigger: str | None = None
    conditions: dict[str, Any] | None = None
    actions: list[AutomationAction] | None = Field(default=None, min_length=1, max_length=20)
    execution_order: int | None = Field(default=None, ge=0, le=10000)

    @model_validator(mode="after")
    def validate_fields(self):
        if self.trigger is not None and self.trigger not in SUPPORTED_TRIGGERS:
            raise ValueError(f"Unsupported automation trigger: {self.trigger}")
        return self


class AutomationRuleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    enabled: bool
    trigger: str
    conditions: dict[str, Any]
    actions: list[dict[str, Any]]
    execution_order: int
    created_at: datetime
    updated_at: datetime


class AutomationLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    rule_id: UUID | None
    conversation_id: UUID | None
    succeeded: bool
    details: dict[str, Any]
    error_message: str | None
    created_at: datetime


class AutomationDryRunRequest(BaseModel):
    trigger: str
    content: str = Field(min_length=1, max_length=10000)
    sentiment: float | None = Field(default=None, ge=-1, le=1)
    conditions: dict[str, Any] = Field(default_factory=dict)


class AutomationDryRunResult(BaseModel):
    matched: bool
    rule_id: UUID
    rule_name: str
    actions: list[dict[str, Any]]
