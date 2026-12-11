import pytest
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.database import Base
from app.db.models import Message
from app.services.agent_service import AgentService
from app.services.event_stream import event_stream
from app.services.memory_store import MemoryStore
from engine.actions.registry import Action
from engine.runtime.loop import ThinkerDecision
from engine.suspense.queue import SuspenseQueue


@pytest.mark.asyncio
async def test_agent_service_can_stay_silent_without_leaking_inner_monologue() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        service = AgentService(agent_id="lin_zhixia")

        async def fake_decide(context):
            return ThinkerDecision(
                inner_monologue="我其实看见了，但现在不想立刻回复。",
                actions=[Action(name="stay_silent", args={"reason": "low_energy"})],
            )

        service.thinker.decide = fake_decide
        queue = event_stream.subscribe("test_user_lin_zhixia")
        try:
            result = await service._generate_response(
                user_id="test_user",
                user_message="在吗？",
                db=session,
                enable_split_delivery=True,
            )

            event = await queue.get()
        finally:
            event_stream.unsubscribe("test_user_lin_zhixia", queue)

        messages = (
            await session.execute(select(Message).order_by(Message.created_at.asc()))
        ).scalars().all()

    assert result["content"] == ""
    assert result["action"] == "stay_silent"
    assert "silence_reason" not in result
    assert result["silence_state"] == "read_no_reply"
    assert result["timing"] == {
        "read_after_ms": 500,
        "silence_after_ms": 1200,
        "deliver_after_ms": 1700,
        "possible_followup_after_ms": 900000,
    }
    assert "看见了" not in str(result)
    assert "low_energy" not in str(result)
    assert event["type"] == "silence"
    assert event["conversation_key"] == "test_user_lin_zhixia"
    assert event["agent_id"] == "lin_zhixia"
    assert "reason" not in event
    assert event["silence_state"] == "read_no_reply"
    assert event["timing"] == result["timing"]
    assert "low_energy" not in str(event)
    assert [message.sender_type for message in messages] == ["user"]


@pytest.mark.asyncio
async def test_stay_silent_records_pending_item_without_inner_monologue() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    suspense_queue = SuspenseQueue(owner_id="lin_zhixia")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        service = AgentService(
            agent_id="lin_zhixia",
            suspense_queue=suspense_queue,
        )

        async def fake_decide(context):
            return ThinkerDecision(
                inner_monologue="我看见了，但现在不想立刻回复。",
                actions=[Action(name="stay_silent", args={"reason": "low_energy"})],
            )

        service.thinker.decide = fake_decide

        await service._generate_response(
            user_id="test_user",
            user_message="在吗？",
            db=session,
            enable_split_delivery=True,
        )

    due = suspense_queue.list_due(
        now=datetime.now(timezone.utc) + timedelta(hours=1),
        subject_id="test_user",
    )

    assert len(due) == 1
    assert due[0].subject_id == "test_user"
    assert "之后可能再回" in due[0].content
    assert "在吗？" in due[0].content
    assert "low_energy" not in due[0].content
    assert "我看见了" not in due[0].content


@pytest.mark.asyncio
async def test_silence_recovery_prompt_includes_recent_silence_context() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    suspense_queue = SuspenseQueue(owner_id="lin_zhixia")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        silent_service = AgentService(
            agent_id="lin_zhixia",
            suspense_queue=suspense_queue,
        )

        async def silent_decide(context):
            return ThinkerDecision(
                inner_monologue="我看见了，但现在不想立刻回复。",
                actions=[Action(name="stay_silent", args={"reason": "low_energy"})],
            )

        silent_service.thinker.decide = silent_decide
        first = await silent_service._generate_response(
            user_id="test_user",
            user_message="在吗？你为什么不回我",
            db=session,
            enable_split_delivery=True,
        )

        captured_prompt_messages = []
        recovery_service = AgentService(
            agent_id="lin_zhixia",
            suspense_queue=suspense_queue,
        )

        async def fake_generate_response(messages, *args, **kwargs) -> str:
            captured_prompt_messages.append(messages)
            return "刚才那一下没接住，不是故意。让我缓一下。"

        recovery_service.llm_service.generate_response = fake_generate_response
        second = await recovery_service._generate_response(
            user_id="test_user",
            user_message="算了，你忙完再说也行",
            db=session,
            conversation_id=first["conversation_id"],
            enable_split_delivery=True,
        )

    system_prompt = captured_prompt_messages[0][0]["content"]

    assert first["action"] == "stay_silent"
    assert second["action"] == "send_message"
    assert "# 刚才的节奏" in system_prompt
    assert "刚才她选择了已读不回/晚回" in system_prompt
    assert "在吗？你为什么不回我" in system_prompt
    assert "短短承认刚才没接住" in system_prompt
    assert "不要长道歉、服务补偿" in system_prompt
    assert "之后可能再回" not in system_prompt
    assert "low_energy" not in system_prompt
    assert "inner_monologue" not in system_prompt
    assert suspense_queue.list_unresolved(subject_id="test_user") == []


def test_silence_recovery_prompt_uses_dedicated_block_after_followup_time() -> None:
    suspense_queue = SuspenseQueue(owner_id="lin_zhixia")
    created_at = datetime(2026, 6, 29, 12, 0, tzinfo=timezone.utc)
    suspense_queue.set_pending(
        subject_id="test_user",
        content="之后可能再回：在吗？你为什么不回我",
        trigger_at=created_at + timedelta(minutes=15),
        created_at=created_at,
    )
    service = AgentService(
        agent_id="lin_zhixia",
        suspense_queue=suspense_queue,
    )

    prompt_messages = service._build_prompt(
        history=[],
        current_message="算了，你忙完再说也行",
        user_id="test_user",
        now=created_at + timedelta(minutes=20),
    )
    system_prompt = prompt_messages[0]["content"]

    assert "# 刚才的节奏" in system_prompt
    assert "# 悬而未决" not in system_prompt
    assert "在吗？你为什么不回我" in system_prompt
    assert "之后可能再回" not in system_prompt


@pytest.mark.asyncio
async def test_agent_service_blocks_visible_customer_service_tone_as_silence() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    memory_store = MemoryStore()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        service = AgentService(agent_id="lin_zhixia", memory_store=memory_store)

        async def fake_decide(context):
            return ThinkerDecision(
                inner_monologue="这句太像客服了，不能真的发出去。",
                actions=[
                    Action(
                        name="send_message",
                        args={
                            "agent_id": "lin_zhixia",
                            "content": "用户您好，根据您的需求，方案如下。",
                        },
                    )
                ],
            )

        service.thinker.decide = fake_decide
        queue = event_stream.subscribe("test_user_lin_zhixia")
        try:
            result = await service._generate_response(
                user_id="test_user",
                user_message="按标准流程给我个处理方案",
                db=session,
                enable_split_delivery=True,
            )
            event = await queue.get()
        finally:
            event_stream.unsubscribe("test_user_lin_zhixia", queue)

        messages = (
            await session.execute(select(Message).order_by(Message.created_at.asc()))
        ).scalars().all()

    memories = memory_store.for_agent("lin_zhixia").list_recent(limit=5)

    assert result["action"] == "stay_silent"
    assert result["content"] == ""
    assert result["chunks"] == []
    assert result["silence_state"] == "read_no_reply"
    assert "根据您的需求" not in str(result)
    assert "assistant_or_service_tone" not in str(result)

    assert event["type"] == "silence"
    assert event["silence_state"] == "read_no_reply"
    assert "reason" not in event
    assert "根据您的需求" not in str(event)
    assert "assistant_or_service_tone" not in str(event)

    assert [(message.sender_type, message.content) for message in messages] == [
        ("user", "按标准流程给我个处理方案")
    ]
    assert [memory.content for memory in memories] == [
        "林知夏选择沉默：read_no_reply",
        "用户说：按标准流程给我个处理方案",
    ]
