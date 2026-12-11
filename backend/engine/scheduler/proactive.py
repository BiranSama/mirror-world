"""Deterministic proactive-touch candidate evaluation.

This layer decides whether a proactive touch is worth considering. It never
generates visible text and never calls a model; silence remains the default.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from typing import Any


PROACTIVE_MIN_INACTIVE = timedelta(hours=36)
PROACTIVE_COOLDOWN = timedelta(hours=24)
PROACTIVE_SCORE_THRESHOLD = 0.56
PROACTIVE_QUIET_HOUR_END = 8


@dataclass(frozen=True)
class ProactiveCandidateInput:
    agent_id: str
    user_id: str
    now: datetime
    latest_user_message_at: datetime | None
    latest_agent_message_at: datetime | None = None
    pending_weight: float = 0.0
    relationship_closeness: float = 0.35
    state_openness: float = 0.5


@dataclass(frozen=True)
class ProactiveCandidateDecision:
    action: str
    reason: str
    score: float
    threshold: float = PROACTIVE_SCORE_THRESHOLD
    factors: dict[str, float] = field(default_factory=dict)
    deterministic_key: str = ""
    audit_notes: tuple[str, ...] = ()

    @property
    def should_prompt(self) -> bool:
        return self.action == "candidate"

    def to_dict(self) -> dict[str, Any]:
        return {
            "action": self.action,
            "reason": self.reason,
            "score": round(self.score, 4),
            "threshold": round(self.threshold, 4),
            "factors": {
                key: round(value, 4) for key, value in sorted(self.factors.items())
            },
            "deterministic_key": self.deterministic_key,
            "audit_notes": list(self.audit_notes),
        }


def evaluate_proactive_candidate(
    candidate: ProactiveCandidateInput,
) -> ProactiveCandidateDecision:
    now = _normalize_dt(candidate.now)
    deterministic_key = _deterministic_key(candidate.agent_id, candidate.user_id, now)

    if candidate.latest_user_message_at is None:
        return _stay_silent(
            reason="no_user_history",
            deterministic_key=deterministic_key,
        )

    user_inactive_for = _age_since(candidate.latest_user_message_at, now)
    if user_inactive_for < PROACTIVE_MIN_INACTIVE:
        return _stay_silent(
            reason="recent_user_message",
            deterministic_key=deterministic_key,
            factors={
                "inactive_hours": user_inactive_for.total_seconds() / 3600,
            },
        )

    if now.hour < PROACTIVE_QUIET_HOUR_END:
        return _stay_silent(
            reason="quiet_hours",
            deterministic_key=deterministic_key,
            factors={"hour": float(now.hour)},
        )

    if candidate.latest_agent_message_at is not None:
        agent_silent_for = _age_since(candidate.latest_agent_message_at, now)
        if agent_silent_for < PROACTIVE_COOLDOWN:
            return _stay_silent(
                reason="cooldown",
                deterministic_key=deterministic_key,
                factors={
                    "agent_silent_hours": agent_silent_for.total_seconds() / 3600,
                },
            )

    inactive_hours = user_inactive_for.total_seconds() / 3600
    factors = {
        "inactivity": _inactivity_factor(inactive_hours),
        "time_window": _time_window_factor(now),
        "relationship": _clamped(candidate.relationship_closeness) * 0.10,
        "state": _clamped(candidate.state_openness) * 0.08,
        "pending": _clamped(candidate.pending_weight) * 0.15,
        "deterministic_variation": _deterministic_fraction(deterministic_key) * 0.04,
    }
    score = min(1.0, sum(factors.values()))

    audit_notes = (
        "cheap_rules_only_no_llm",
        "silence_is_default_until_explicit_send",
        "visible_text_must_pass_proactive_guardrails",
    )
    if score < PROACTIVE_SCORE_THRESHOLD:
        return ProactiveCandidateDecision(
            action="stay_silent",
            reason="low_signal",
            score=score,
            factors=factors,
            deterministic_key=deterministic_key,
            audit_notes=audit_notes,
        )

    return ProactiveCandidateDecision(
        action="candidate",
        reason="candidate_window",
        score=score,
        factors=factors,
        deterministic_key=deterministic_key,
        audit_notes=audit_notes,
    )


def _stay_silent(
    *,
    reason: str,
    deterministic_key: str,
    factors: dict[str, float] | None = None,
) -> ProactiveCandidateDecision:
    return ProactiveCandidateDecision(
        action="stay_silent",
        reason=reason,
        score=0.0,
        factors=factors or {},
        deterministic_key=deterministic_key,
        audit_notes=("cheap_rules_only_no_llm", "silence_is_default"),
    )


def _inactivity_factor(inactive_hours: float) -> float:
    extra_hours = max(0.0, inactive_hours - 36.0)
    return 0.25 + min(extra_hours / 48.0, 1.0) * 0.20


def _time_window_factor(now: datetime) -> float:
    hour = now.hour
    if 19 <= hour < 23:
        return 0.34
    if 18 <= hour < 19:
        return 0.18
    if 12 <= hour < 14:
        return 0.14
    if 14 <= hour < 18:
        return 0.08
    if 8 <= hour < 9:
        return 0.08
    if 9 <= hour < 12:
        return 0.04
    if 23 <= hour < 24:
        return 0.05
    return 0.0


def _deterministic_key(agent_id: str, user_id: str, now: datetime) -> str:
    return f"{agent_id}:{user_id}:{now.date().isoformat()}"


def _deterministic_fraction(key: str) -> float:
    digest = sha256(key.encode("utf-8")).hexdigest()
    return int(digest[:8], 16) / 0xFFFFFFFF


def _age_since(start: datetime, now: datetime) -> timedelta:
    return _normalize_dt(now) - _normalize_dt(start)


def _normalize_dt(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _clamped(value: float) -> float:
    return max(0.0, min(1.0, value))
