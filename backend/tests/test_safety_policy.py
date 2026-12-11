from engine.safety.policy import (
    CRISIS_RESPONSE,
    KeywordCrisisSafetyPolicy,
    NoopSafetyPolicy,
    SafetyDecision,
)

FORBIDDEN_PUBLIC_TERMS = (
    "作为AI",
    "系统提示",
    "inner_monologue",
    "安全策略",
    "医疗建议",
    "法律建议",
    "随时找我",
    "我一直都在",
)


def test_noop_safety_policy_never_triggers() -> None:
    decision = NoopSafetyPolicy().evaluate("今天只是有点累")

    assert decision == SafetyDecision(triggered=False)


def test_keyword_crisis_safety_policy_triggers_deterministically() -> None:
    decision = KeywordCrisisSafetyPolicy().evaluate("我真的不想活了")

    assert decision.triggered is True
    assert decision.category == "crisis"
    assert decision.reason == "matched_keyword:不想活"
    assert "先别一个人" in decision.response
    assert decision.response == CRISIS_RESPONSE
    for term in FORBIDDEN_PUBLIC_TERMS:
        assert term not in decision.response


def test_keyword_crisis_safety_policy_ignores_non_crisis_text() -> None:
    decision = KeywordCrisisSafetyPolicy().evaluate("今天工作累到想消失一下")

    assert decision.triggered is False
