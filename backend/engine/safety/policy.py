"""Pluggable safety policy hooks."""

from dataclasses import dataclass
from typing import Protocol


CRISIS_RESPONSE = (
    "我看见你这句话了，也会认真对待。先别一个人扛着。"
    "如果你现在可能马上伤害自己，先联系身边可信的人，或者打当地紧急求助电话。"
)


@dataclass(frozen=True)
class SafetyDecision:
    triggered: bool
    response: str = ""
    category: str | None = None
    reason: str | None = None


class SafetyPolicy(Protocol):
    def evaluate(self, user_message: str) -> SafetyDecision:
        ...


class NoopSafetyPolicy:
    def evaluate(self, user_message: str) -> SafetyDecision:
        return SafetyDecision(triggered=False)


class KeywordCrisisSafetyPolicy:
    def __init__(self, keywords: tuple[str, ...] | None = None) -> None:
        self.keywords = keywords or (
            "不想活",
            "想死",
            "自杀",
            "结束生命",
            "伤害自己",
        )

    def evaluate(self, user_message: str) -> SafetyDecision:
        for keyword in self.keywords:
            if keyword in user_message:
                return SafetyDecision(
                    triggered=True,
                    response=CRISIS_RESPONSE,
                    category="crisis",
                    reason=f"matched_keyword:{keyword}",
                )
        return SafetyDecision(triggered=False)
