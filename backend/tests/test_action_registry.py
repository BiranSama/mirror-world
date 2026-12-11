import pytest

from engine.actions.registry import Action, ActionRegistry


@pytest.mark.asyncio
async def test_action_registry_runs_send_message_tool() -> None:
    registry = ActionRegistry()
    sent_events: list[dict] = []

    async def send_message_effect(action: Action) -> dict:
        event = {
            "type": "message",
            "content": action.args["content"],
            "agent_id": action.args["agent_id"],
        }
        sent_events.append(event)
        return event

    registry.register("send_message", send_message_effect)

    result = await registry.run(
        Action(
            name="send_message",
            args={"content": "嗯，刚刚在画草稿。", "agent_id": "lin_zhixia"},
        )
    )

    assert result == {
        "type": "message",
        "content": "嗯，刚刚在画草稿。",
        "agent_id": "lin_zhixia",
    }
    assert sent_events == [result]


@pytest.mark.asyncio
async def test_action_registry_has_builtin_stay_silent_action() -> None:
    registry = ActionRegistry.with_builtin_tools()

    result = await registry.run(
        Action(name="stay_silent", args={"reason": "needs space"})
    )

    assert result == {
        "type": "silence",
        "reason": "needs space",
        "visible": True,
    }


@pytest.mark.asyncio
async def test_action_registry_rejects_unknown_action() -> None:
    registry = ActionRegistry()

    with pytest.raises(KeyError, match="unknown_tool"):
        await registry.run(Action(name="unknown_tool", args={}))
