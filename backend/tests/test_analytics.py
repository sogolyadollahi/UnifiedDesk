import asyncio
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.session import get_db
from app.main import app
from app.models.enums import ConversationStatus, MessageDirection, MessageSenderType
from app.services.analytics_service import get_analytics_overview

client = TestClient(app)


def _result(items):
    result = MagicMock()
    result.scalars.return_value.all.return_value = items
    return result


def test_analytics_endpoint_requires_authentication() -> None:
    response = client.get("/api/v1/analytics/overview")
    assert response.status_code == 401


def test_analytics_endpoint_rejects_unsupported_period() -> None:
    session = AsyncMock()

    async def override_get_db():
        yield session

    async def override_current_user():
        return SimpleNamespace(id=uuid4())

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_current_user
    try:
        response = client.get("/api/v1/analytics/overview?days=14")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 422


def test_analytics_aggregates_conversations_messages_and_agents() -> None:
    today = date(2026, 12, 4)
    created = datetime(2026, 12, 3, 10, 0, tzinfo=UTC)
    resolved = created + timedelta(hours=2)
    agent_id = uuid4()
    conversation_id = uuid4()
    conversation = SimpleNamespace(
        id=conversation_id,
        created_at=created,
        status=ConversationStatus.RESOLVED,
        resolved_at=resolved,
        channel="telegram",
        assignee_id=agent_id,
    )
    messages = [
        SimpleNamespace(
            id=uuid4(),
            conversation_id=conversation_id,
            direction=MessageDirection.INBOUND,
            sender_type=MessageSenderType.CUSTOMER,
            created_at=created + timedelta(minutes=5),
        ),
        SimpleNamespace(
            id=uuid4(),
            conversation_id=conversation_id,
            direction=MessageDirection.OUTBOUND,
            sender_type=MessageSenderType.AGENT,
            created_at=created + timedelta(minutes=20),
        ),
    ]
    agent = SimpleNamespace(id=agent_id, name="Demo Agent")
    session = AsyncMock()
    session.execute = AsyncMock(
        side_effect=[
            _result([conversation]),
            _result(messages),
            _result([agent]),
        ]
    )

    overview = asyncio.run(get_analytics_overview(session, period_days=7, today=today))

    assert overview.kpis.total_conversations == 1
    assert overview.kpis.resolved_conversations == 1
    assert overview.kpis.avg_first_response_minutes == 15.0
    assert overview.kpis.avg_resolution_hours == 2.0
    assert overview.kpis.inbound_messages == 1
    assert overview.kpis.outbound_messages == 1
    assert overview.channels[0].label == "telegram"
    assert overview.agents[0].name == "Demo Agent"
    assert overview.daily[-2].conversations == 1


def test_analytics_returns_empty_metrics_without_conversations() -> None:
    session = AsyncMock()
    session.execute = AsyncMock(
        side_effect=[_result([]), _result([])]
    )

    overview = asyncio.run(
        get_analytics_overview(session, period_days=7, today=date(2026, 12, 4))
    )

    assert overview.kpis.total_conversations == 0
    assert overview.kpis.avg_first_response_minutes is None
    assert overview.kpis.avg_resolution_hours is None
    assert len(overview.daily) == 7


def test_analytics_service_rejects_unsupported_period() -> None:
    session = AsyncMock()
    try:
        asyncio.run(get_analytics_overview(session, period_days=14))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 422
    else:
        raise AssertionError("Expected unsupported period to be rejected")
