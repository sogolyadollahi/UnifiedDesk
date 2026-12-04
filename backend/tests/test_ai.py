import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.ai.factory import get_ai_provider
from app.ai.mock import MockAIProvider
from app.api.deps import get_current_user
from app.db.session import get_db
from app.main import app
from app.models.enums import MessageDirection, MessageSenderType
from app.schemas.ai import CopilotAnalysis
from app.services import ai_service

client = TestClient(app)


def _message(content: str, direction: MessageDirection = MessageDirection.INBOUND):
    return SimpleNamespace(
        id=uuid4(),
        direction=direction,
        sender_type=(
            MessageSenderType.CUSTOMER
            if direction == MessageDirection.INBOUND
            else MessageSenderType.AGENT
        ),
        content=content,
        created_at=datetime.now(UTC),
    )


def test_mock_provider_classifies_refund_and_negative_sentiment() -> None:
    result = asyncio.run(
        MockAIProvider().analyze(
            [
                {
                    "role": "customer",
                    "content": "I am frustrated. I need a refund for this broken item.",
                }
            ]
        )
    )

    assert result.intent == "refund_request"
    assert result.sentiment == -0.75
    assert result.sentiment_label == "negative"
    assert "refund" in result.suggested_reply.casefold()
    assert result.summary


def test_copilot_endpoint_requires_authentication() -> None:
    response = client.post(f"/api/v1/ai/conversations/{uuid4()}/copilot")

    assert response.status_code == 401


def test_copilot_endpoint_returns_analysis_and_updates_conversation() -> None:
    conversation_id = uuid4()
    conversation = SimpleNamespace(
        id=conversation_id,
        intent=None,
        sentiment=None,
    )
    messages = [
        _message("Thank you, the delivery arrived and everything is great.")
    ]
    query_result = MagicMock()
    query_result.scalars.return_value.all.return_value = messages
    session = AsyncMock()
    session.get = AsyncMock(return_value=conversation)
    session.execute = AsyncMock(return_value=query_result)
    provider = MockAIProvider()

    async def override_get_db():
        yield session

    async def override_current_user():
        return SimpleNamespace(id=uuid4())

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_current_user
    app.dependency_overrides[get_ai_provider] = lambda: provider
    try:
        response = client.post(
            f"/api/v1/ai/conversations/{conversation_id}/copilot"
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["conversation_id"] == str(conversation_id)
    assert body["provider"] == "mock"
    assert body["intent"] == "general_inquiry"
    assert body["sentiment_label"] == "positive"
    assert body["suggested_reply"]
    assert conversation.intent == "general_inquiry"
    assert conversation.sentiment == 0.65
    session.commit.assert_awaited_once()


def test_copilot_rejects_empty_conversation() -> None:
    conversation_id = uuid4()
    conversation = SimpleNamespace(id=conversation_id, intent=None, sentiment=None)
    query_result = MagicMock()
    query_result.scalars.return_value.all.return_value = []
    session = AsyncMock()
    session.get = AsyncMock(return_value=conversation)
    session.execute = AsyncMock(return_value=query_result)

    async def override_get_db():
        yield session

    async def override_current_user():
        return SimpleNamespace(id=uuid4())

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_current_user
    app.dependency_overrides[get_ai_provider] = lambda: MockAIProvider()
    try:
        response = client.post(
            f"/api/v1/ai/conversations/{conversation_id}/copilot"
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 409
    assert "at least one message" in response.json()["detail"].casefold()


def test_negative_analysis_runs_sentiment_automation(monkeypatch) -> None:
    conversation_id = uuid4()
    conversation = SimpleNamespace(
        id=conversation_id,
        intent=None,
        sentiment=None,
    )
    query_result = MagicMock()
    query_result.scalars.return_value.all.return_value = [
        _message("This is terrible and I am frustrated.")
    ]
    session = AsyncMock()
    session.get = AsyncMock(return_value=conversation)
    session.execute = AsyncMock(return_value=query_result)
    session.refresh = AsyncMock()
    automation = AsyncMock(return_value=[{"rule_id": str(uuid4()), "succeeded": True}])
    monkeypatch.setattr(ai_service, "execute_automations", automation)

    class NegativeProvider:
        name = "test"

        async def analyze(self, messages):
            return CopilotAnalysis(
                summary="Customer is unhappy.",
                intent="complaint",
                sentiment=-0.8,
                sentiment_label="negative",
                confidence=0.9,
                suggested_reply="I'm sorry about this. I will review it.",
            )

    result = asyncio.run(
        ai_service.analyze_conversation(
            session, conversation_id, NegativeProvider()
        )
    )

    assert result.sentiment == -0.8
    automation.assert_awaited_once()
    assert automation.await_args.kwargs["trigger"] == "sentiment_negative"
    assert automation.await_args.kwargs["content"] == (
        "This is terrible and I am frustrated."
    )
