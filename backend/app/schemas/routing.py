from uuid import UUID

from pydantic import BaseModel

from app.schemas.conversation import ConversationDetail
from app.services.routing_service import RoutingStrategy


class AutoAssignmentRequest(BaseModel):
    strategy: RoutingStrategy = RoutingStrategy.LEAST_LOADED
    team_id: UUID | None = None


class AutoAssignmentResponse(BaseModel):
    conversation: ConversationDetail
    strategy: RoutingStrategy
    assigned_agent_id: UUID
