"""WebSocket event stream routes."""

import asyncio

from fastapi import APIRouter, WebSocket
from starlette.websockets import WebSocketDisconnect

from app.services.event_stream import event_stream

router = APIRouter(tags=["events"])


@router.websocket("/ws/events/{user_id}/{agent_id}")
async def stream_agent_events(websocket: WebSocket, user_id: str, agent_id: str):
    conversation_key = f"{user_id}_{agent_id}"
    await websocket.accept()
    queue = event_stream.subscribe(conversation_key)

    try:
        while True:
            event_task = asyncio.create_task(queue.get())
            receive_task = asyncio.create_task(websocket.receive())
            done, pending = await asyncio.wait(
                {event_task, receive_task},
                return_when=asyncio.FIRST_COMPLETED,
            )

            for task in pending:
                task.cancel()

            if receive_task in done:
                message = receive_task.result()
                if message["type"] == "websocket.disconnect":
                    break

            if event_task in done:
                await websocket.send_json(event_task.result())
    except WebSocketDisconnect:
        pass
    finally:
        event_stream.unsubscribe(conversation_key, queue)
