from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.main import app
from app.models.enums import ConversationStatus

client = TestClient(app)


def test_simulated_inbound_message_is_persisted_and_returned(monkeypatch) -> None:
    monkeypatch.setattr(settings, "ENABLE_DEMO_TOOLS", True)
    conversation_id = uuid4()
    conversation = SimpleNamespace(
        id=conversation_id,
        status=ConversationStatus.OPEN,
        last_message_at=None,
        resolved_at=None,
    )
    session = AsyncMock()
    session.get = AsyncMock(return_value=conversation)
    empty_rules_result = MagicMock()
    empty_rules_result.scalars.return_value.all.return_value = []
    session.execute = AsyncMock(return_value=empty_rules_result)
    session.scalar = AsyncMock(return_value=1)
    session.add = MagicMock()

    async def refresh_message(message) -> None:
        message.id = uuid4()
        message.created_at = datetime.now(UTC)

    session.refresh = AsyncMock(side_effect=refresh_message)

    async def override_get_db():
        yield session

    async def override_current_user():
        return SimpleNamespace(id=uuid4())

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_current_user
    try:
        response = client.post(
            "/api/v1/dev/simulate-inbound",
            json={
                "conversation_id": str(conversation_id),
                "content": "I need help with my order.",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    body = response.json()
    assert body["conversation_id"] == str(conversation_id)
    assert body["direction"] == "in"
    assert body["sender_type"] == "customer"
    assert body["content"] == "I need help with my order."
    session.add.assert_called_once()
    session.commit.assert_awaited_once()


def test_simulated_inbound_message_requires_authentication() -> None:
    response = client.post(
        "/api/v1/dev/simulate-inbound",
        json={
            "conversation_id": str(uuid4()),
            "content": "Hello",
        },
    )

    assert response.status_code == 401


def test_simulated_inbound_message_rejects_blank_content(monkeypatch) -> None:
    monkeypatch.setattr(settings, "ENABLE_DEMO_TOOLS", True)
    async def override_get_db():
        yield AsyncMock()

    async def override_current_user():
        return SimpleNamespace(id=uuid4())

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_current_user
    try:
        response = client.post(
            "/api/v1/dev/simulate-inbound",
            json={
                "conversation_id": str(uuid4()),
                "content": "   ",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 422


def test_simulated_inbound_message_is_disabled_outside_development(monkeypatch) -> None:
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "ENABLE_DEMO_TOOLS", False)

    async def override_current_user():
        return SimpleNamespace(id=uuid4())

    app.dependency_overrides[get_current_user] = override_current_user
    try:
        response = client.post(
            "/api/v1/dev/simulate-inbound",
            json={
                "conversation_id": str(uuid4()),
                "content": "Hello",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
    assert response.json()["detail"] == "Development tools are disabled"
