from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient

from app.core.security import (
    ALGORITHM,
    create_access_token,
    hash_password,
)
from app.core.config import settings
from app.db.session import get_db
from app.main import app
from app.models.enums import AgentStatus, UserRole

client = TestClient(app)


def _fake_user(password: str = "CorrectHorseBatteryStaple!") -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid4(),
        name="Test Agent",
        email="agent@example.com",
        password_hash=hash_password(password),
        role=UserRole.AGENT,
        status=AgentStatus.ONLINE,
        team_id=None,
    )


def test_login_returns_signed_access_token() -> None:
    user = _fake_user()
    session = AsyncMock()
    query_result = MagicMock()
    query_result.scalar_one_or_none.return_value = user
    session.execute = AsyncMock(return_value=query_result)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        response = client.post(
            "/api/v1/auth/login",
            json={"email": user.email, "password": "CorrectHorseBatteryStaple!"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    payload = jwt.decode(
        body["access_token"],
        settings.SECRET_KEY,
        algorithms=[ALGORITHM],
    )
    assert payload["sub"] == str(user.id)


def test_login_rejects_wrong_password() -> None:
    user = _fake_user()
    session = AsyncMock()
    query_result = MagicMock()
    query_result.scalar_one_or_none.return_value = user
    session.execute = AsyncMock(return_value=query_result)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        response = client.post(
            "/api/v1/auth/login",
            json={"email": user.email, "password": "wrong-password"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_login_rejects_unknown_email() -> None:
    session = AsyncMock()
    query_result = MagicMock()
    query_result.scalar_one_or_none.return_value = None
    session.execute = AsyncMock(return_value=query_result)

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "missing@example.com", "password": "wrong-password"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


def test_me_requires_authentication() -> None:
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_me_returns_authenticated_user() -> None:
    user = _fake_user()
    token = create_access_token(user.id)
    session = AsyncMock()
    session.get.return_value = user

    async def override_get_db():
        yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "id": str(user.id),
        "name": user.name,
        "email": user.email,
        "role": user.role.value,
        "status": user.status.value,
        "team_id": None,
    }


def test_me_rejects_malformed_token() -> None:
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )

    assert response.status_code == 401
