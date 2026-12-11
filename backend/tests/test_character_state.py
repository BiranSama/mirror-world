from datetime import datetime, timezone

from engine.state.character_state import CharacterState


def test_character_state_can_be_created_and_updated() -> None:
    initial_time = datetime(2026, 6, 20, 10, 0, tzinfo=timezone.utc)
    updated_time = datetime(2026, 6, 20, 11, 30, tzinfo=timezone.utc)
    state = CharacterState(
        mood="quiet",
        energy=0.4,
        availability="busy",
        updated_at=initial_time,
    )

    state.update(mood="tired", energy=0.2, updated_at=updated_time)

    assert state.mood == "tired"
    assert state.energy == 0.2
    assert state.availability == "busy"
    assert state.updated_at == updated_time


def test_character_state_prompt_lines_are_stable() -> None:
    updated_at = datetime(2026, 6, 20, 10, 0, tzinfo=timezone.utc)
    state = CharacterState(
        mood="tired",
        energy=0.2,
        availability="low_energy",
        updated_at=updated_at,
    )

    assert state.to_prompt_lines() == [
        "mood: tired",
        "energy: 0.2",
        "availability: low_energy",
        "updated_at: 2026-06-20T10:00:00+00:00",
    ]
