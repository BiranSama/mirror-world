import asyncio

import pytest

from app.services.message_queue import MessageQueueService


@pytest.mark.asyncio
async def test_waiting_window_returns_merged_callback_result_to_all_callers() -> None:
    service = MessageQueueService()
    seen: list[str] = []

    async def callback(merged_content: str) -> dict[str, str]:
        seen.append(merged_content)
        return {"content": merged_content}

    first = asyncio.create_task(
        service.add_message("conversation-1", "今天", callback, wait_seconds=0.01)
    )
    await asyncio.sleep(0)
    second = asyncio.create_task(
        service.add_message("conversation-1", "好累", callback, wait_seconds=0.01)
    )

    assert await first == {"content": "今天\n好累"}
    assert await second == {"content": "今天\n好累"}
    assert seen == ["今天\n好累"]


@pytest.mark.asyncio
async def test_waiting_window_propagates_callback_errors() -> None:
    service = MessageQueueService()

    async def callback(merged_content: str) -> dict[str, str]:
        raise RuntimeError(f"failed: {merged_content}")

    with pytest.raises(RuntimeError, match="failed: ping"):
        await asyncio.wait_for(
            service.add_message("conversation-2", "ping", callback, wait_seconds=0.01),
            timeout=1,
        )
