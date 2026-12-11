from datetime import datetime, timedelta, timezone

from engine.scheduler.proactive import (
    PROACTIVE_SCORE_THRESHOLD,
    ProactiveCandidateInput,
    evaluate_proactive_candidate,
)


def _candidate(
    *,
    now: datetime | None = None,
    latest_user_message_at: datetime | None = None,
    latest_agent_message_at: datetime | None = None,
    pending_weight: float = 0.0,
    relationship_closeness: float = 0.35,
    state_openness: float = 0.5,
) -> ProactiveCandidateInput:
    now = now or datetime(2026, 6, 29, 20, 0, tzinfo=timezone.utc)
    return ProactiveCandidateInput(
        agent_id="lin_zhixia",
        user_id="scheduler_user",
        now=now,
        latest_user_message_at=latest_user_message_at,
        latest_agent_message_at=latest_agent_message_at,
        pending_weight=pending_weight,
        relationship_closeness=relationship_closeness,
        state_openness=state_openness,
    )


def test_proactive_candidate_stays_silent_without_user_history() -> None:
    decision = evaluate_proactive_candidate(
        _candidate(latest_user_message_at=None)
    )

    assert decision.action == "stay_silent"
    assert decision.reason == "no_user_history"
    assert decision.should_prompt is False


def test_proactive_candidate_blocks_recent_user_message() -> None:
    now = datetime(2026, 6, 29, 20, 0, tzinfo=timezone.utc)
    decision = evaluate_proactive_candidate(
        _candidate(now=now, latest_user_message_at=now - timedelta(hours=2))
    )

    assert decision.action == "stay_silent"
    assert decision.reason == "recent_user_message"
    assert decision.factors["inactive_hours"] == 2.0


def test_proactive_candidate_blocks_quiet_hours() -> None:
    now = datetime(2026, 6, 29, 7, 30, tzinfo=timezone.utc)
    decision = evaluate_proactive_candidate(
        _candidate(now=now, latest_user_message_at=now - timedelta(hours=48))
    )

    assert decision.action == "stay_silent"
    assert decision.reason == "quiet_hours"
    assert decision.factors["hour"] == 7.0


def test_proactive_candidate_blocks_recent_agent_cooldown() -> None:
    now = datetime(2026, 6, 29, 20, 0, tzinfo=timezone.utc)
    decision = evaluate_proactive_candidate(
        _candidate(
            now=now,
            latest_user_message_at=now - timedelta(hours=48),
            latest_agent_message_at=now - timedelta(hours=3),
        )
    )

    assert decision.action == "stay_silent"
    assert decision.reason == "cooldown"
    assert decision.factors["agent_silent_hours"] == 3.0


def test_proactive_candidate_stays_silent_for_low_afternoon_signal() -> None:
    now = datetime(2026, 6, 29, 15, 0, tzinfo=timezone.utc)
    decision = evaluate_proactive_candidate(
        _candidate(
            now=now,
            latest_user_message_at=now - timedelta(hours=40),
            relationship_closeness=0.2,
            state_openness=0.2,
        )
    )

    assert decision.action == "stay_silent"
    assert decision.reason == "low_signal"
    assert decision.score < PROACTIVE_SCORE_THRESHOLD
    assert decision.factors["time_window"] == 0.08


def test_proactive_candidate_allows_high_evening_life_fragment_candidate() -> None:
    now = datetime(2026, 6, 29, 20, 0, tzinfo=timezone.utc)
    decision = evaluate_proactive_candidate(
        _candidate(
            now=now,
            latest_user_message_at=now - timedelta(hours=80),
            pending_weight=0.8,
            relationship_closeness=0.8,
            state_openness=0.9,
        )
    )

    assert decision.action == "candidate"
    assert decision.reason == "candidate_window"
    assert decision.should_prompt is True
    assert decision.score >= PROACTIVE_SCORE_THRESHOLD
    assert decision.factors["pending"] == 0.12


def test_proactive_candidate_is_deterministic_for_same_inputs() -> None:
    now = datetime(2026, 6, 29, 20, 0, tzinfo=timezone.utc)
    candidate = _candidate(
        now=now,
        latest_user_message_at=now - timedelta(hours=80),
        pending_weight=0.8,
        relationship_closeness=0.8,
        state_openness=0.9,
    )

    first = evaluate_proactive_candidate(candidate)
    second = evaluate_proactive_candidate(candidate)

    assert first == second
    assert first.deterministic_key == "lin_zhixia:scheduler_user:2026-06-29"


def test_proactive_candidate_audit_dict_exposes_no_visible_content_or_prompt() -> None:
    now = datetime(2026, 6, 29, 20, 0, tzinfo=timezone.utc)
    decision = evaluate_proactive_candidate(
        _candidate(
            now=now,
            latest_user_message_at=now - timedelta(hours=80),
            pending_weight=0.8,
            relationship_closeness=0.8,
            state_openness=0.9,
        )
    )

    payload = decision.to_dict()

    assert set(payload) == {
        "action",
        "reason",
        "score",
        "threshold",
        "factors",
        "deterministic_key",
        "audit_notes",
    }
    assert "cheap_rules_only_no_llm" in payload["audit_notes"]
    assert "visible_text_must_pass_proactive_guardrails" in payload["audit_notes"]
    for forbidden_key in ("content", "visible_content", "prompt", "messages", "model"):
        assert forbidden_key not in payload
