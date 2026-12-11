from datetime import datetime, timedelta, timezone

from engine.suspense.queue import SuspenseQueue


def test_suspense_queue_sets_lists_due_and_resolves_items() -> None:
    now = datetime(2026, 6, 20, 10, 0, tzinfo=timezone.utc)
    queue = SuspenseQueue(owner_id="lin_zhixia")
    due_item = queue.set_pending(
        subject_id="user_1",
        content="reply later about the interview",
        trigger_at=now,
        weight=0.8,
    )
    queue.set_pending(
        subject_id="user_1",
        content="future topic",
        trigger_at=now + timedelta(hours=1),
        weight=0.8,
    )

    assert due_item.id == 1
    assert due_item.resolved is False
    assert queue.list_due(now=now, subject_id="user_1") == [due_item]

    resolved = queue.mark_resolved(due_item.id)

    assert resolved == due_item
    assert due_item.resolved is True
    assert queue.list_due(now=now, subject_id="user_1") == []


def test_suspense_queue_filters_low_weight_expired_items_deterministically() -> None:
    now = datetime(2026, 6, 20, 10, 0, tzinfo=timezone.utc)
    queue = SuspenseQueue(owner_id="lin_zhixia")
    old_low_weight = queue.set_pending(
        subject_id="user_1",
        content="minor old pending",
        trigger_at=now - timedelta(days=8),
        weight=0.1,
    )
    old_high_weight = queue.set_pending(
        subject_id="user_1",
        content="important old pending",
        trigger_at=now - timedelta(days=8),
        weight=0.9,
    )

    due = queue.list_due(now=now, subject_id="user_1")

    assert old_high_weight in due
    assert old_low_weight not in due
