from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.session import get_db
from app.main import app
from app.services.message_service import (
    decode_message_cursor,
    encode_message_cursor,
)

client = TestClient(app)


def test_message_cursor_round_trip() -> None:
    created_at = datetime(2026, 12, 2, 12, 30, tzinfo=UTC)
    message_id = uuid4()

    cursor = encode_message_cursor(created_at, message_id)

    decoded_at, decoded_id = decode_message_cursor(cursor)
    assert decoded_at == created_at
    assert decoded_id == message_id


def test_message_list_requires_authentication() -> None:
    response = client.get(f"/api/v1/conversations/{uuid4()}/messages")

    assert response.status_code == 401


def test_message_list_returns_messages_in_response() -> None:
    conversation_id = uuid4()
    message = SimpleNamespace(
        id=uuid4(),
        conversation_id=conversation_id,
        direction="in",
        sender_type="customer",
        content="Where is my order?",
        content_type="text",
        ai_meta={},
        created_at=datetime.now(UTC),
    )
    result = MagicMock()
    result.scalars.return_value.all.return_value = [message]

    session = AsyncMock()
    session.get = AsyncMock(return_value=SimpleNamespace(id=conversation_id))
    session.execute = AsyncMock(return_value=result)

    async def override_get_db():
        yield session

    async def override_current_user():
        return SimpleNamespace(id=uuid4())

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_current_user
    try:
        response = client.get(
            f"/api/v1/conversations/{conversation_id}/messages?limit=10"
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 1
    assert body["items"][0]["content"] == "Where is my order?"
    assert body["items"][0]["sender_type"] == "customer"
    assert body["next_cursor"] is None


def test_send_agent_message_creates_outbound_message() -> None:
    conversation_id = uuid4()
    agent = SimpleNamespace(id=uuid4())
    conversation = SimpleNamespace(
        id=conversation_id, channel="webchat", last_message_at=None
    )
    session = AsyncMock()
    session.get = AsyncMock(return_value=conversation)
    session.add = MagicMock()

    async def refresh_message(message) -> None:
        message.id = uuid4()
        message.created_at = datetime.now(UTC)

    session.refresh = AsyncMock(side_effect=refresh_message)

    async def override_get_db():
        yield session

    async def override_current_user():
        return agent

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_current_user
    try:
        response = client.post(
            f"/api/v1/conversations/{conversation_id}/messages",
            json={"content": "I am checking that for you."},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    body = response.json()
    assert body["conversation_id"] == str(conversation_id)
    assert body["direction"] == "out"
    assert body["sender_type"] == "agent"
    assert body["content"] == "I am checking that for you."
    session.add.assert_called_once()
    session.commit.assert_awaited_once()
