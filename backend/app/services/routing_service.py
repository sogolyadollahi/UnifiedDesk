"""Deterministic agent routing for active conversations."""
from __future__ import annotations

from enum import Enum
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.conversation import Conversation
from app.models.enums import AgentStatus, ConversationStatus, UserRole
from app.models.team import Team
from app.models.user import User


class RoutingStrategy(str, Enum):
    ROUND_ROBIN = "round_robin"
    LEAST_LOADED = "least_loaded"


class NoAvailableAgentError(Exception):
    """Raised when a team has no eligible online agents."""


async def auto_assign_conversation(
    db: AsyncSession,
    conversation: Conversation,
    *,
    strategy: RoutingStrategy = RoutingStrategy.LEAST_LOADED,
    team_id: UUID | None = None,
    commit: bool = True,
) -> Conversation:
    """Assign an active conversation to an online agent in its team.

    A row lock on the team serializes routing decisions for that team, making
    round-robin selection stable across concurrent requests on PostgreSQL.
    """
    selected_team_id = team_id or conversation.team_id
    if selected_team_id is None:
        raise NoAvailableAgentError("A team must be selected before routing.")

    team = await db.scalar(
        select(Team).where(Team.id == selected_team_id).with_for_update()
    )
    if team is None:
        raise ValueError("Team not found.")

    if conversation.status == ConversationStatus.RESOLVED:
        raise ValueError("Resolved conversations cannot be auto-assigned.")

    agents_result = await db.execute(
        select(User)
        .where(
            User.team_id == selected_team_id,
            User.status == AgentStatus.ONLINE,
            User.role.in_([UserRole.AGENT, UserRole.SUPERVISOR]),
        )
        .order_by(User.id)
    )
    agents = list(agents_result.scalars().all())
    if not agents:
        raise NoAvailableAgentError(
            f"Team '{team.name}' has no online agents available."
        )

    load_result = await db.execute(
        select(Conversation.assignee_id, func.count(Conversation.id))
        .where(
            Conversation.team_id == selected_team_id,
            Conversation.assignee_id.in_([agent.id for agent in agents]),
            Conversation.status.in_(
                [ConversationStatus.OPEN, ConversationStatus.PENDING]
            ),
        )
        .group_by(Conversation.assignee_id)
    )
    loads = {agent_id: count for agent_id, count in load_result.all()}

    if strategy == RoutingStrategy.LEAST_LOADED:
        selected_agent = min(
            agents,
            key=lambda agent: (loads.get(agent.id, 0), str(agent.id)),
        )
    else:
        last_assignee_id = await db.scalar(
            select(Conversation.assignee_id)
            .where(
                Conversation.team_id == selected_team_id,
                Conversation.assignee_id.in_([agent.id for agent in agents]),
                Conversation.id != conversation.id,
            )
            .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
            .limit(1)
        )
        agent_ids = [agent.id for agent in agents]
        if last_assignee_id in agent_ids:
            next_index = (agent_ids.index(last_assignee_id) + 1) % len(agent_ids)
        else:
            next_index = 0
        selected_agent = agents[next_index]

    conversation.team_id = selected_team_id
    conversation.assignee_id = selected_agent.id
    await db.flush()
    if commit:
        await db.commit()
        await db.refresh(conversation)
    return conversation
