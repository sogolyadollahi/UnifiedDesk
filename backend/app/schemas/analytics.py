from datetime import date
from uuid import UUID

from pydantic import BaseModel


class AnalyticsKpis(BaseModel):
    total_conversations: int
    open_conversations: int
    pending_conversations: int
    resolved_conversations: int
    avg_first_response_minutes: float | None
    avg_resolution_hours: float | None
    inbound_messages: int
    outbound_messages: int


class DailyMetric(BaseModel):
    date: date
    conversations: int
    resolved: int


class BreakdownMetric(BaseModel):
    label: str
    count: int


class AgentWorkload(BaseModel):
    agent_id: UUID
    name: str
    active_conversations: int
    resolved_conversations: int


class AnalyticsOverview(BaseModel):
    period_days: int
    start_date: date
    end_date: date
    kpis: AnalyticsKpis
    daily: list[DailyMetric]
    channels: list[BreakdownMetric]
    statuses: list[BreakdownMetric]
    agents: list[AgentWorkload]
