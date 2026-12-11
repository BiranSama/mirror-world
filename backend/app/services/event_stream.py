"""In-memory event stream for thin clients."""

import asyncio
from collections import defaultdict
from typing import Any


class EventStream:
    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue]] = defaultdict(set)

    def subscribe(self, conversation_key: str) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        self._subscribers[conversation_key].add(queue)
        return queue

    def unsubscribe(self, conversation_key: str, queue: asyncio.Queue) -> None:
        subscribers = self._subscribers.get(conversation_key)
        if not subscribers:
            return

        subscribers.discard(queue)
        if not subscribers:
            self._subscribers.pop(conversation_key, None)

    async def publish(self, conversation_key: str, event: dict[str, Any]) -> None:
        subscribers = list(self._subscribers.get(conversation_key, set()))
        for queue in subscribers:
            await queue.put(event)


event_stream = EventStream()
