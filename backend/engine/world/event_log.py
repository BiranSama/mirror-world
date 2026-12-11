"""Append-only world event log."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class Event:
    id: int
    actor_id: str
    target_id: str
    event_type: str
    payload: dict[str, Any]
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class EventLog:
    def __init__(self) -> None:
        self._events: list[Event] = []
        self._next_id = 1

    def append(
        self,
        actor_id: str,
        target_id: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> Event:
        event = Event(
            id=self._next_id,
            actor_id=actor_id,
            target_id=target_id,
            event_type=event_type,
            payload=dict(payload),
        )
        self._events.append(event)
        self._next_id += 1
        return event

    def since(self, cursor: int) -> list[Event]:
        return [event for event in self._events if event.id > cursor]
