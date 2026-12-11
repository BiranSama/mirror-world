import asyncio

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.services.agent_service as agent_service_module
from app.db.database import Base
from app.db.models import Message
from app.services.agent_service import AgentService
from app.services.event_stream import event_stream


@pytest.mark.asyncio
async def test_waiting_window_publishes_early_typing_then_merged_chunk(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(agent_service_module, "WAITING_WINDOW_SECONDS", 0.03)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    captured_prompts: list[list[dict[str, str]]] = []
    service = AgentService(agent_id="lin_zhixia")

    async def fake_generate_response(messages, *args, **kwargs) -> str:
        captured_prompts.append(messages)
        return "我刚才在擦画笔。你这两句我一起看到了。"

    service.llm_service.generate_response = fake_generate_response
    conversation_key = "window_user_lin_zhixia"
    queue = event_stream.subscribe(conversation_key)

    try:
        async with session_factory() as session:
            first = asyncio.create_task(
                service.process_message(
                    user_id="window_user",
                    user_message="今天有点累",
                    db=session,
                    enable_waiting_window=True,
                    enable_split_delivery=True,
                )
            )
            await asyncio.sleep(0)
            second = asyncio.create_task(
                service.process_message(
                    user_id="window_user",
                    user_message="但也还好",
                    db=session,
                    enable_waiting_window=True,
                    enable_split_delivery=True,
                )
            )

            typing_event = await asyncio.wait_for(queue.get(), timeout=1)
            first_result = await asyncio.wait_for(first, timeout=1)
            second_result = await asyncio.wait_for(second, timeout=1)
            chunk_event = await asyncio.wait_for(queue.get(), timeout=1)

            result = await session.execute(
                select(Message).order_by(Message.created_at.asc(), Message.id.asc())
            )
            messages = list(result.scalars().all())

        assert typing_event["type"] == "typing"
        assert typing_event["source"] == "waiting_window"
        assert typing_event["timing"] == {
            "delay_ms": 400,
            "waiting_window_ms": 30,
        }

        assert first_result == second_result
        assert first_result["action"] == "send_message"
        assert first_result["content"] == "我刚才在擦画笔。你这两句我一起看到了。"
        assert captured_prompts[0][-1]["content"] == "今天有点累\n但也还好"

        assert chunk_event["type"] == "chunk"
        assert chunk_event["content"] == first_result["content"]
        assert chunk_event["deliver_after_ms"] >= (
            typing_event["timing"]["waiting_window_ms"]
            + chunk_event["typing_delay_ms"]
            + chunk_event["chunk_delay_ms"]
        )

        assert [(message.sender_type, message.content) for message in messages] == [
            ("user", "今天有点累\n但也还好"),
            ("agent", "我刚才在擦画笔。你这两句我一起看到了。"),
        ]
    finally:
        event_stream.unsubscribe(conversation_key, queue)
        await engine.dispose()
