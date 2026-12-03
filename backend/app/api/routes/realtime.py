from typing import Literal
from uuid import UUID

import jwt
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.realtime.events import build_event
from app.realtime.manager import realtime_manager

router = APIRouter()


class TypingCommand(BaseModel):
    type: Literal["typing.started", "typing.stopped"]
    conversation_id: UUID


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(..., min_length=1),
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        user_id = decode_access_token(token)
    except (jwt.InvalidTokenError, ValueError):
        await websocket.close(code=4401)
        return

    user = await db.get(User, user_id)
    if user is None:
        await websocket.close(code=4401)
        return

    await realtime_manager.connect(websocket, user_id)
    try:
        while True:
            raw_message = await websocket.receive_text()
            if raw_message == "ping":
                await websocket.send_json({"type": "pong"})
                continue

            try:
                command = TypingCommand.model_validate_json(raw_message)
            except ValidationError:
                await websocket.send_json(
                    {"type": "error", "detail": "Unsupported realtime command"}
                )
                continue

            await realtime_manager.publish(
                build_event(
                    command.type,
                    {
                        "conversation_id": str(command.conversation_id),
                        "agent_id": str(user_id),
                    },
                ),
                exclude=websocket,
            )
    except WebSocketDisconnect:
        pass
    finally:
        await realtime_manager.disconnect(websocket, user_id)
