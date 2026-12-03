from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.channels.telegram import TelegramAdapter, parse_telegram_message
from app.core.config import settings
from app.db.session import get_db
from app.main import app

client = TestClient(app)


def test_parse_telegram_text_message() -> None:
    normalized = parse_telegram_message(
        {
            "update_id": 10,
            "message": {
                "message_id": 42,
                "chat": {"id": 123456},
                "from": {"first_name": "Ada", "last_name": "Lovelace", "username": "ada"},
                "text": "  I need help  ",
            },
        }
    )

    assert normalized == {
        "chat_id": "123456",
        "message_id": "42",
        "content": "I need help",
        "customer_name": "Ada Lovelace",
        "username": "ada",
    }


def test_parse_telegram_ignores_non_text_updates() -> None:
    assert parse_telegram_message({"update_id": 1, "callback_query": {}}) is None
    assert parse_telegram_message(
        {"message": {"message_id": 1, "chat": {"id": 2}, "photo": []}}
    ) is None


@pytest.mark.asyncio
async def test_telegram_adapter_sends_text(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"ok": True, "result": {"message_id": 77}}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, url, *, json=None, params=None):
            assert url.endswith("/sendMessage")
            assert json == {"chat_id": "123", "text": "Hello"}
            return FakeResponse()

    monkeypatch.setattr("app.channels.telegram.httpx.AsyncClient", lambda **_kwargs: FakeClient())
    adapter = TelegramAdapter("test-token")

    assert await adapter.send_text("123", "Hello") == "77"


@pytest.mark.asyncio
async def test_telegram_adapter_returns_long_poll_updates(monkeypatch: pytest.MonkeyPatch) -> None:
    updates = [{"update_id": 5, "message": {"message_id": 1}}]

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"ok": True, "result": updates}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, url, *, json=None, params=None):
            assert url.endswith("/getUpdates")
            assert params["timeout"] == 10
            return FakeResponse()

    monkeypatch.setattr("app.channels.telegram.httpx.AsyncClient", lambda **_kwargs: FakeClient())
    adapter = TelegramAdapter("test-token")

    assert await adapter.get_updates(timeout=10) == updates


def test_telegram_webhook_rejects_invalid_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setattr(settings, "TELEGRAM_WEBHOOK_SECRET", "expected-secret")
    session = AsyncMock()

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        response = client.post(
            "/api/v1/webhooks/telegram",
            json={"update_id": 1},
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong-secret"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 403


def test_telegram_webhook_accepts_valid_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setattr(settings, "TELEGRAM_WEBHOOK_SECRET", "expected-secret")
    receive = AsyncMock(return_value=None)
    monkeypatch.setattr("app.api.routes.webhooks.receive_telegram_update", receive)
    session = AsyncMock()

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        response = client.post(
            "/api/v1/webhooks/telegram",
            json={"update_id": 1},
            headers={"X-Telegram-Bot-Api-Secret-Token": "expected-secret"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"ok": True}
    receive.assert_awaited_once()
