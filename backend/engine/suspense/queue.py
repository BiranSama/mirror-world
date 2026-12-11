"""Minimal deterministic suspense queue."""

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class PendingItem:
    id: int
    owner_id: str
    subject_id: str
    content: str
    trigger_at: datetime
    weight: float
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    resolved: bool = False

    def to_prompt_line(self) -> str:
        return (
            f"{self.content} "
            f"(trigger_at: {self.trigger_at.isoformat()}, weight: {self.weight})"
        )


class SuspenseQueue:
    def __init__(self, owner_id: str) -> None:
        self.owner_id = owner_id
        self._items: list[PendingItem] = []
        self._next_id = 1

    def set_pending(
        self,
        subject_id: str,
        content: str,
        trigger_at: datetime | None = None,
        weight: float = 0.5,
        created_at: datetime | None = None,
    ) -> PendingItem:
        item = PendingItem(
            id=self._next_id,
            owner_id=self.owner_id,
            subject_id=subject_id,
            content=content,
            trigger_at=trigger_at or datetime.now(timezone.utc),
            weight=weight,
            created_at=created_at or datetime.now(timezone.utc),
        )
        self._items.append(item)
        self._next_id += 1
        return item

    def list_due(
        self,
        now: datetime | None = None,
        subject_id: str | None = None,
    ) -> list[PendingItem]:
        now = now or datetime.now(timezone.utc)
        due_items = []
        for item in self._items:
            if item.resolved:
                continue
            if subject_id is not None and item.subject_id != subject_id:
                continue
            if _normalize_dt(item.trigger_at) > _normalize_dt(now):
                continue
            if self._is_filtered(item, now):
                continue
            due_items.append(item)
        return sorted(due_items, key=lambda item: (item.trigger_at, item.id))

    def list_unresolved(
        self,
        subject_id: str | None = None,
    ) -> list[PendingItem]:
        items = []
        for item in self._items:
            if item.resolved:
                continue
            if subject_id is not None and item.subject_id != subject_id:
                continue
            items.append(item)
        return sorted(items, key=lambda item: (item.created_at, item.id))

    def mark_resolved(self, item_id: int) -> PendingItem | None:
        for item in self._items:
            if item.id == item_id:
                item.resolved = True
                return item
        return None

    def _is_filtered(self, item: PendingItem, now: datetime) -> bool:
        if item.weight >= 0.7:
            return False
        age_days = (_normalize_dt(now) - _normalize_dt(item.trigger_at)).total_seconds() / 86400
        return item.weight < 0.3 and age_days >= 7


def _normalize_dt(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value
