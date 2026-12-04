import asyncio
from collections import defaultdict
from uuid import UUID

from fastapi import WebSocket

from app.realtime.events import RealtimeEvent


class ConnectionManager:
    """In-process fan-out for a single API process.

    The interface is intentionally small so a Redis-backed publisher can
    replace it when the application is deployed with multiple API workers.
    """

    def __init__(self) -> None:
        self._connections: dict[UUID, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, user_id: UUID) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[user_id].add(websocket)

    async def disconnect(self, websocket: WebSocket, user_id: UUID) -> None:
        async with self._lock:
            user_connections = self._connections.get(user_id)
            if user_connections is None:
                return
            user_connections.discard(websocket)
            if not user_connections:
                self._connections.pop(user_id, None)

    async def publish(
        self,
        event: RealtimeEvent,
        *,
        exclude: WebSocket | None = None,
    ) -> None:
        async with self._lock:
            connections = [
                connection
                for user_connections in self._connections.values()
                for connection in user_connections
                if connection is not exclude
            ]

        if not connections:
            return

        results = await asyncio.gather(
            *(connection.send_json(event.model_dump(mode="json")) for connection in connections),
            return_exceptions=True,
        )
        failed = {
            connection
            for connection, result in zip(connections, results)
            if isinstance(result, BaseException)
        }
        if failed:
            async with self._lock:
                for user_id, user_connections in list(self._connections.items()):
                    user_connections.difference_update(failed)
                    if not user_connections:
                        self._connections.pop(user_id, None)

    async def connection_count(self) -> int:
        async with self._lock:
            return sum(len(items) for items in self._connections.values())


realtime_manager = ConnectionManager()
