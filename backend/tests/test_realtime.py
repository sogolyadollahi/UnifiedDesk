from uuid import uuid4

import pytest

from app.realtime.events import build_event
from app.realtime.manager import ConnectionManager


class FakeWebSocket:
    def __init__(self) -> None:
        self.accepted = False
        self.messages: list[dict] = []

    async def accept(self) -> None:
        self.accepted = True

    async def send_json(self, payload: dict) -> None:
        self.messages.append(payload)


@pytest.mark.asyncio
async def test_connection_manager_broadcasts_to_connected_agents() -> None:
    manager = ConnectionManager()
    first_socket = FakeWebSocket()
    second_socket = FakeWebSocket()

    await manager.connect(first_socket, uuid4())
    await manager.connect(second_socket, uuid4())
    event = build_event(
        "message.created",
        {"conversation_id": str(uuid4()), "message": {"content": "Hello"}},
    )

    await manager.publish(event)

    assert first_socket.accepted is True
    assert second_socket.accepted is True
    assert first_socket.messages == [event.model_dump(mode="json")]
    assert second_socket.messages == [event.model_dump(mode="json")]
    assert await manager.connection_count() == 2


@pytest.mark.asyncio
async def test_connection_manager_can_exclude_sender() -> None:
    manager = ConnectionManager()
    sender = FakeWebSocket()
    receiver = FakeWebSocket()
    await manager.connect(sender, uuid4())
    await manager.connect(receiver, uuid4())

    await manager.publish(
        build_event("typing.started", {"conversation_id": str(uuid4())}),
        exclude=sender,
    )

    assert sender.messages == []
    assert len(receiver.messages) == 1


@pytest.mark.asyncio
async def test_disconnect_removes_empty_connection_bucket() -> None:
    manager = ConnectionManager()
    socket = FakeWebSocket()
    user_id = uuid4()
    await manager.connect(socket, user_id)

    await manager.disconnect(socket, user_id)

    assert await manager.connection_count() == 0
