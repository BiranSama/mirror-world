from app.services.message_delivery import MessageDeliveryService
from engine.delivery.timing import build_delivery_timing, build_silence_timing


def test_delivery_timing_is_deterministic_for_chunks() -> None:
    chunks = ["hi", "a second chunk text!"]

    first = build_delivery_timing(chunks)
    second = build_delivery_timing(chunks)

    assert first == second
    assert first["typing"] == {"delay_ms": 400}
    assert first["chunks"][0] == {
        "chunk_index": 0,
        "typing_delay_ms": 400,
        "chunk_delay_ms": 880,
        "deliver_after_ms": 1280,
    }
    assert first["chunks"][1]["chunk_delay_ms"] == 1600
    assert first["chunks"][1]["deliver_after_ms"] == 3180


def test_delivery_timing_can_include_waiting_window_offset() -> None:
    timing = build_delivery_timing(["hello"], initial_delay_ms=3000)

    assert timing["typing"] == {"delay_ms": 400}
    assert timing["chunks"][0] == {
        "chunk_index": 0,
        "typing_delay_ms": 400,
        "chunk_delay_ms": 1000,
        "deliver_after_ms": 4400,
    }


def test_silence_timing_is_deterministic() -> None:
    timing = build_silence_timing()

    assert timing == {
        "read_after_ms": 500,
        "silence_after_ms": 1200,
        "deliver_after_ms": 1700,
        "possible_followup_after_ms": 900000,
    }


def test_silence_timing_can_include_waiting_window_offset() -> None:
    timing = build_silence_timing(initial_delay_ms=3000)

    assert timing["deliver_after_ms"] == 4700
    assert timing["possible_followup_after_ms"] == 900000


def test_message_delivery_service_plans_chunks_with_timing_metadata() -> None:
    service = MessageDeliveryService()

    chunks = service.plan_message("hello", enable_split=True)

    assert chunks == [
        {
            "content": "hello",
            "chunk_index": 0,
            "total_chunks": 1,
            "is_final": True,
            "typing_delay_ms": 400,
            "chunk_delay_ms": 1000,
            "deliver_after_ms": 1400,
        }
    ]


def test_message_delivery_service_plans_chunks_with_initial_delay() -> None:
    service = MessageDeliveryService()

    chunks = service.plan_message("hello", enable_split=True, initial_delay_ms=3000)

    assert chunks[0]["typing_delay_ms"] == 400
    assert chunks[0]["chunk_delay_ms"] == 1000
    assert chunks[0]["deliver_after_ms"] == 4400
