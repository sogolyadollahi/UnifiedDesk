from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.core.security import create_access_token
from app.db.session import get_db
from app.main import app

client = TestClient(app)


def test_websocket_rejects_invalid_token() -> None:
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/api/v1/ws?token=not-a-valid-token"):
            pass

    assert exc_info.value.code == 4401


def test_websocket_accepts_valid_token_and_answers_ping() -> None:
    user = SimpleNamespace(id=uuid4())
    session = AsyncMock()
    session.get = AsyncMock(return_value=user)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        token = create_access_token(user.id)
        with client.websocket_connect("/api/v1/ws?token=" + token) as websocket:
            websocket.send_text("ping")
            assert websocket.receive_json() == {"type": "pong"}
    finally:
        app.dependency_overrides.clear()
