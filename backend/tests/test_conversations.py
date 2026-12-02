from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.session import get_db
from app.main import app
from app.services.conversation_service import decode_cursor, encode_cursor

client = TestClient(app)


def test_cursor_round_trip() -> None:
    timestamp = datetime(2026, 12, 2, 12, 30, tzinfo=UTC)
    conversation_id = __import__("uuid").uuid4()

    cursor = encode_cursor(timestamp, conversation_id)

    decoded_timestamp, decoded_id = decode_cursor(cursor)
    assert decoded_timestamp == timestamp
    assert decoded_id == conversation_id


def test_invalid_cursor_returns_bad_request() -> None:
    try:
        decode_cursor("not-a-valid-cursor")
    except HTTPException as exc:
        assert exc.status_code == 400
        assert exc.detail == "Invalid pagination cursor"
    else:
        raise AssertionError("Expected invalid cursor to raise HTTPException")


def test_conversation_list_requires_authentication() -> None:
    response = client.get("/api/v1/conversations")

    assert response.status_code == 401


def test_conversation_list_returns_page() -> None:
    now = datetime.now(UTC)
    customer = SimpleNamespace(id=__import__("uuid").uuid4(), name="Demo Customer")
    conversation = SimpleNamespace(
        id=__import__("uuid").uuid4(),
        customer=customer,
        channel="telegram",
        status="open",
        priority="high",
        assignee=None,
        team=None,
        tags=["demo"],
        intent="order_status",
        sentiment=0.2,
        last_message_at=now,
        created_at=now,
    )

    result = MagicMock()
    result.scalars.return_value.all.return_value = [conversation]
    session = AsyncMock()
    session.execute = AsyncMock(return_value=result)

    async def override_get_db():
        yield session

    async def override_current_user():
        return SimpleNamespace(id=__import__("uuid").uuid4())

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_current_user
    try:
        response = client.get("/api/v1/conversations?status=open&limit=10")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 1
    assert body["items"][0]["customer"]["name"] == "Demo Customer"
    assert body["items"][0]["channel"] == "telegram"
    assert body["next_cursor"] is None
