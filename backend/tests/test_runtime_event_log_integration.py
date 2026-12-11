import pytest

from engine.actions.registry import Action, ActionRegistry
from engine.runtime.loop import RuntimeContext, RuntimeLoop, ThinkerDecision
from engine.world.event_log import EventLog


class FakeThinker:
    def __init__(self, decision: ThinkerDecision):
        self.decision = decision

    async def decide(self, context: RuntimeContext) -> ThinkerDecision:
        return self.decision


@pytest.mark.asyncio
async def test_runtime_loop_writes_visible_action_results_to_event_log() -> None:
    event_log = EventLog()
    loop = RuntimeLoop(
        thinker=FakeThinker(
            ThinkerDecision(
                inner_monologue="想回一句短的。",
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
        ),
        registry=ActionRegistry.with_builtin_tools(),
        event_log=event_log,
    )

    result = await loop.on_trigger(
        RuntimeContext(
            user_id="user_1",
            agent_id="lin_zhixia",
            user_message="你在干嘛？",
            prompt_messages=[{"role": "user", "content": "你在干嘛？"}],
        )
    )

    assert result.visible_events == [
        {
            "type": "message",
            "content": "嗯，刚刚在画草稿。",
            "agent_id": "lin_zhixia",
        }
    ]
    logged = event_log.since(0)
    assert len(logged) == 1
    assert logged[0].actor_id == "lin_zhixia"
    assert logged[0].target_id == "user_1"
    assert logged[0].event_type == "message"
    assert logged[0].payload == {
        "type": "message",
        "content": "嗯，刚刚在画草稿。",
        "agent_id": "lin_zhixia",
    }


@pytest.mark.asyncio
async def test_runtime_loop_logs_stay_silent_action() -> None:
    event_log = EventLog()
    loop = RuntimeLoop(
        thinker=FakeThinker(
            ThinkerDecision(
                inner_monologue="此刻不回更自然。",
                actions=[Action(name="stay_silent", args={"reason": "low_energy"})],
            )
        ),
        registry=ActionRegistry.with_builtin_tools(),
        event_log=event_log,
    )

    await loop.on_trigger(
        RuntimeContext(
            user_id="user_1",
            agent_id="lin_zhixia",
            user_message="在吗？",
            prompt_messages=[{"role": "user", "content": "在吗？"}],
        )
    )

    logged = event_log.since(0)
    assert len(logged) == 1
    assert logged[0].event_type == "silence"
    assert logged[0].actor_id == "lin_zhixia"
    assert logged[0].target_id == "user_1"
    assert logged[0].payload == {
        "type": "silence",
        "reason": "low_energy",
        "visible": True,
    }
