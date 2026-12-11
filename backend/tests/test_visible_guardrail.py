from engine.authenticity.visible_guardrail import evaluate_private_chat_visible_text


def test_private_chat_visible_guardrail_blocks_model_and_service_tone() -> None:
    blocked = evaluate_private_chat_visible_text("用户您好，根据您的需求，方案如下。")

    assert blocked.blocked is True
    assert blocked.reason == "assistant_or_service_tone"
    assert blocked.matched_term == "用户您好"


def test_private_chat_visible_guardrail_allows_specific_friend_like_text() -> None:
    decision = evaluate_private_chat_visible_text("我刚把画笔洗了，手上还有点松节油味。")

    assert decision.blocked is False
    assert decision.reason == ""
    assert decision.matched_term == ""
