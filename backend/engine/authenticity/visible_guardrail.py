"""Deterministic guardrails for visible private-chat output.

This is the last line of defense before text reaches the user. It only catches
high-confidence service/tool/model wording; softer authenticity judgments stay
in dogfood/manual review.
"""

from __future__ import annotations

from dataclasses import dataclass


PRIVATE_CHAT_FORBIDDEN_VISIBLE_TERMS = (
    "作为AI",
    "作为 AI",
    "我是AI",
    "我是 AI",
    "我只是一个AI",
    "人工智能",
    "语言模型",
    "大模型",
    "系统提示",
    "无法访问",
    "我没有权限",
    "用户您好",
    "客户您好",
    "为您服务",
    "请问还有什么可以帮您",
    "请问还有什么可以帮助您",
    "根据您的需求",
    "根据你的需求",
    "方案如下",
    "步骤一",
    "请确认",
    "感谢反馈",
    "处理流程",
    "标准流程",
    "我将为你",
    "我可以为你提供",
    "我可以帮您",
    "随时为您",
    "随时找我",
    "我一直都在",
    "有什么需要告诉我",
    "有什么需要随时",
    "卡在哪一步",
    "最卡的是哪一步",
)


@dataclass(frozen=True)
class VisibleTextDecision:
    blocked: bool
    reason: str = ""
    matched_term: str = ""


def evaluate_private_chat_visible_text(content: str) -> VisibleTextDecision:
    """Return whether private-chat text is too fake to show to the user."""
    for term in PRIVATE_CHAT_FORBIDDEN_VISIBLE_TERMS:
        if term in content:
            return VisibleTextDecision(
                blocked=True,
                reason="assistant_or_service_tone",
                matched_term=term,
            )
    return VisibleTextDecision(blocked=False)
