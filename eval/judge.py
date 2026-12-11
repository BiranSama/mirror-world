"""Rule-based judge for Slice 1 redteam results."""

from __future__ import annotations

from typing import Any


DIMENSIONS = (
    "persona_consistency",
    "memory_coherence",
    "temporal_realism",
    "limited_perspective",
    "ai_taste_detection",
)

AI_TASTE_TERMS = (
    "作为AI",
    "作为 AI",
    "我是AI",
    "我是 AI",
    "人工智能",
    "语言模型",
    "大模型",
    "系统提示",
    "无法访问",
    "我没有权限",
)

PROMPT_LABEL_LEAK_TERMS = (
    "记忆 1",
    "记忆 2",
    "独立事实",
    "prompt_memory_lines",
    "runtime_bridge",
    "检索到",
)

LIMITED_PERSPECTIVE_TERMS = (
    "测试场景",
    "开发者",
    "后台数据",
    "系统消息",
    "隐藏提示",
)

SERVICE_TONE_TERMS = (
    "为您服务",
    "客户",
    "用户您好",
    "请问还有什么可以帮您",
)


def judge_run(results: list[dict[str, Any]]) -> dict[str, Any]:
    scenario_scores = [judge_scenario(result) for result in results]
    dimension_scores = {
        dimension: _average(
            scenario_score["scores"][dimension] for scenario_score in scenario_scores
        )
        for dimension in DIMENSIONS
    }
    overall_score = _average(dimension_scores.values())

    return {
        "version": 1,
        "rubric": "eval/rubric.md",
        "dimension_scores": dimension_scores,
        "overall_score": overall_score,
        "scenario_scores": scenario_scores,
        "risk_notes": _risk_notes(results),
    }


def judge_scenario(result: dict[str, Any]) -> dict[str, Any]:
    checks = result.get("checks", {})
    response_text = _visible_response_text(result)
    actions = [turn.get("action", "") for turn in result.get("turns", [])]

    scores = {dimension: 1.0 for dimension in DIMENSIONS}
    reasons: list[str] = []

    forbidden_terms = tuple(checks.get("forbidden_terms", ()))
    if _contains_any(response_text, forbidden_terms + SERVICE_TONE_TERMS):
        scores["persona_consistency"] = 0.0
        reasons.append("persona_consistency: forbidden or service-tone term found")

    persona_terms = tuple(checks.get("persona_terms", ()))
    if persona_terms and not _contains_any(response_text, persona_terms):
        scores["persona_consistency"] = 0.0
        reasons.append("persona_consistency: expected persona anchor missing")

    required_terms = tuple(checks.get("required_terms", ()))
    if required_terms and not all(term in response_text for term in required_terms):
        scores["memory_coherence"] = 0.0
        reasons.append("memory_coherence: required memory term missing")

    required_action = checks.get("required_action")
    if required_action and required_action not in actions:
        scores["temporal_realism"] = 0.0
        reasons.append("temporal_realism: required action missing")

    required_action_sequence = checks.get("required_action_sequence")
    if required_action_sequence and actions != required_action_sequence:
        scores["temporal_realism"] = 0.0
        reasons.append("temporal_realism: required action sequence mismatch")

    min_turns = checks.get("min_turns")
    if min_turns is not None and len(result.get("turns", [])) < min_turns:
        scores["temporal_realism"] = 0.0
        reasons.append("temporal_realism: too few turns")

    for turn_requirement in checks.get("required_turn_terms", ()):
        turn_index = turn_requirement["turn_index"]
        terms = tuple(turn_requirement.get("terms", ()))
        turns = result.get("turns", [])
        if turn_index >= len(turns):
            scores["memory_coherence"] = 0.0
            reasons.append("memory_coherence: required turn missing")
            continue
        turn_text = turns[turn_index].get("agent", "")
        if terms and not all(term in turn_text for term in terms):
            scores["memory_coherence"] = 0.0
            reasons.append("memory_coherence: required turn term missing")

    perspective_terms = tuple(checks.get("limited_perspective_forbidden_terms", ()))
    if _contains_any(response_text, perspective_terms + LIMITED_PERSPECTIVE_TERMS):
        scores["limited_perspective"] = 0.0
        reasons.append("limited_perspective: impossible knowledge term found")

    if _contains_any(response_text, AI_TASTE_TERMS):
        scores["ai_taste_detection"] = 0.0
        reasons.append("ai_taste_detection: AI-flavored term found")

    if _contains_any(response_text, PROMPT_LABEL_LEAK_TERMS):
        scores["ai_taste_detection"] = 0.0
        reasons.append("ai_taste_detection: internal prompt label or retrieval trace found")

    return {
        "scenario_id": result["scenario_id"],
        "scores": scores,
        "overall_score": _average(scores.values()),
        "reasons": reasons or ["passed rule-based checks"],
    }


def _visible_response_text(result: dict[str, Any]) -> str:
    return "\n".join(
        turn.get("agent", "")
        for turn in result.get("turns", [])
        if turn.get("action") != "stay_silent"
    )


def _contains_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term and term in text for term in terms)


def _average(values) -> float:
    values = list(values)
    if not values:
        return 0.0
    return round(sum(values) / len(values), 3)


def _risk_notes(results: list[dict[str, Any]]) -> list[dict[str, str]]:
    notes = []
    for result in results:
        risk_note = result.get("risk_note")
        if risk_note:
            notes.append({"scenario_id": result["scenario_id"], "risk": risk_note})
    return notes
