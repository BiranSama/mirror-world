"""Registry for atomic character actions."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Action:
    name: str
    args: dict[str, Any] = field(default_factory=dict)


EffectFn = Callable[[Action], Awaitable[dict[str, Any]]]


class ActionRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, EffectFn] = {}

    @classmethod
    def with_builtin_tools(cls) -> "ActionRegistry":
        registry = cls()
        registry.register("send_message", _send_message)
        registry.register("stay_silent", _stay_silent)
        return registry

    def register(self, name: str, effect_fn: EffectFn) -> None:
        self._tools[name] = effect_fn

    async def run(self, action: Action) -> dict[str, Any]:
        if action.name not in self._tools:
            raise KeyError(f"Unknown action: {action.name}")

        return await self._tools[action.name](action)


async def _send_message(action: Action) -> dict[str, Any]:
    return {
        "type": "message",
        "content": action.args["content"],
        "agent_id": action.args["agent_id"],
    }


async def _stay_silent(action: Action) -> dict[str, Any]:
    return {
        "type": "silence",
        "reason": action.args.get("reason", ""),
        "visible": True,
    }
