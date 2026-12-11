from engine.world.event_log import EventLog


def test_event_log_appends_events_and_reads_since_cursor() -> None:
    log = EventLog()

    first = log.append(
        actor_id="user_1",
        target_id="lin_zhixia",
        event_type="user_message",
        payload={"content": "在吗？"},
    )
    second = log.append(
        actor_id="lin_zhixia",
        target_id="user_1",
        event_type="message",
        payload={"content": "嗯。"},
    )

    assert first.id == 1
    assert second.id == 2
    assert log.since(0) == [first, second]
    assert log.since(first.id) == [second]
    assert log.since(second.id) == []


def test_event_log_is_append_only_from_reader_perspective() -> None:
    log = EventLog()
    event = log.append(
        actor_id="user_1",
        target_id="lin_zhixia",
        event_type="user_message",
        payload={"content": "今天好累"},
    )

    read_events = log.since(0)
    read_events.clear()

    assert log.since(0) == [event]
