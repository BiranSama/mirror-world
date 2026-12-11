"""Single-character runtime loop."""

from dataclasses import dataclass, field
from typing import Any, Protocol

from engine.actions.registry import Action, ActionRegistry
from engine.world.event_log import EventLog


@dataclass(frozen=True)
class RuntimeContext:
    user_id: str
    agent_id: str
    user_message: str
    prompt_messages: list[dict[str, str]]


@dataclass(frozen=True)
class ThinkerDecision:
    inner_monologue: str
    actions: list[Action] = field(default_factory=list)


@dataclass(frozen=True)
class RuntimeResult:
    inner_monologue: str
    visible_events: list[dict[str, Any]]


class Thinker(Protocol):
    async def decide(self, context: RuntimeContext) -> ThinkerDecision:
        ...


class RuntimeLoop:
    def __init__(
        self,
        thinker: Thinker,
        registry: ActionRegistry,
        event_log: EventLog | None = None,
    ) -> None:
        self._thinker = thinker
        self._registry = registry
        self._event_log = event_log

    async def on_trigger(self, context: RuntimeContext) -> RuntimeResult:
        decision = await self._thinker.decide(context)
        visible_events = []

        for action in decision.actions:
            visible_event = await self._registry.run(action)
            visible_events.append(visible_event)
            if self._event_log is not None:
                self._event_log.append(
                    actor_id=context.agent_id,
                    target_id=context.user_id,
                    event_type=visible_event["type"],
                    payload=visible_event,
                )

        return RuntimeResult(
            inner_monologue=decision.inner_monologue,
            visible_events=visible_events,
        )
