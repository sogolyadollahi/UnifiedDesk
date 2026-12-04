from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


IntentLabel = Literal[
    "order_status",
    "refund_request",
    "technical_support",
    "billing",
    "product_question",
    "complaint",
    "general_inquiry",
]


class CopilotAnalysis(BaseModel):
    summary: str = Field(min_length=1, max_length=1200)
    intent: IntentLabel
    sentiment: float = Field(ge=-1.0, le=1.0)
    sentiment_label: Literal["negative", "neutral", "positive"]
    confidence: float = Field(ge=0.0, le=1.0)
    suggested_reply: str = Field(min_length=1, max_length=2000)


class CopilotResponse(CopilotAnalysis):
    conversation_id: UUID
    provider: str
    automation_outcomes: list[dict] = Field(default_factory=list)
