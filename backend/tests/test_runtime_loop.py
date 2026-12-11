import pytest

from engine.actions.registry import Action, ActionRegistry
from engine.runtime.loop import RuntimeContext, RuntimeLoop, ThinkerDecision


class FakeThinker:
    def __init__(self, decision: ThinkerDecision):
        self.decision = decision
        self.seen_contexts: list[RuntimeContext] = []

    async def decide(self, context: RuntimeContext) -> ThinkerDecision:
        self.seen_contexts.append(context)
        return self.decision


@pytest.mark.asyncio
async def test_runtime_loop_keeps_inner_monologue_private_for_send_message() -> None:
    registry = ActionRegistry.with_builtin_tools()
    thinker = FakeThinker(
        ThinkerDecision(
            inner_monologue="我有点想回，但不要显得太热情。",
            actions=[
                Action(
                    name="send_message",
                    args={
                        "content": "嗯，刚刚在画草稿。",
                        "agent_id": "lin_zhixia",
                    },
                )
            ],
        )
    )
    loop = RuntimeLoop(thinker=thinker, registry=registry)

    result = await loop.on_trigger(
        RuntimeContext(
            user_id="user_1",
            agent_id="lin_zhixia",
            user_message="你在干嘛？",
            prompt_messages=[{"role": "user", "content": "你在干嘛？"}],
        )
    )

    assert result.inner_monologue == "我有点想回，但不要显得太热情。"
    assert result.visible_events == [
        {
            "type": "message",
            "content": "嗯，刚刚在画草稿。",
            "agent_id": "lin_zhixia",
        }
    ]
    assert "我有点想回" not in str(result.visible_events)


@pytest.mark.asyncio
async def test_runtime_loop_treats_stay_silent_as_visible_action() -> None:
    registry = ActionRegistry.with_builtin_tools()
    thinker = FakeThinker(
        ThinkerDecision(
            inner_monologue="她现在没力气回，晚点再说比较真实。",
            actions=[Action(name="stay_silent", args={"reason": "low_energy"})],
        )
    )
    loop = RuntimeLoop(thinker=thinker, registry=registry)

    result = await loop.on_trigger(
        RuntimeContext(
            user_id="user_1",
            agent_id="lin_zhixia",
            user_message="在吗？",
            prompt_messages=[{"role": "user", "content": "在吗？"}],
        )
    )

    assert result.visible_events == [
        {"type": "silence", "reason": "low_energy", "visible": True}
    ]
    assert "没力气回" not in str(result.visible_events)
