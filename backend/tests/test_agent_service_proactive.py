import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.database import Base
from app.db.models import Conversation, Message
from app.services.agent_service import AgentService
from app.services.event_stream import event_stream


class FakeLLMService:
    def __init__(self, response: str) -> None:
        self.response = response
        self.calls = []

    async def generate_response(self, messages, max_tokens=500, temperature=0.8):
        self.calls.append(
            {
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
        )
        return self.response


def _assert_proactive_evaluation_shape(result: dict) -> dict:
    evaluation = result["proactive_evaluation"]
    assert set(evaluation) == {
        "action",
        "reason",
        "score",
        "threshold",
        "factors",
        "deterministic_key",
        "audit_notes",
    }
    assert isinstance(evaluation["factors"], dict)
    assert "cheap_rules_only_no_llm" in evaluation["audit_notes"]
    return evaluation


def _db_time(value: datetime) -> datetime:
    return value.astimezone(timezone.utc).replace(tzinfo=None)


async def _make_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    return engine, session_factory


async def _seed_conversation(
    session,
    *,
    user_id: str,
    agent_id: str = "lin_zhixia",
    messages: list[tuple[str, str, str, datetime]],
) -> int:
    conversation = Conversation(user_id=user_id, agent_id=agent_id)
    session.add(conversation)
    await session.flush()
    for sender_type, sender_id, content, created_at in messages:
        session.add(
            Message(
                conversation_id=conversation.id,
                sender_type=sender_type,
                sender_id=sender_id,
                content=content,
                created_at=_db_time(created_at),
            )
        )
    await session.flush()
    return conversation.id


async def _persisted_messages(session, conversation_id: int) -> list[Message]:
    result = await session.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
    )
    return list(result.scalars().all())


def test_proactive_prompt_injects_proactive_skill_only_for_proactive_context() -> None:
    service = AgentService(agent_id="lin_zhixia")

    private_prompt = service._build_system_prompt()
    proactive_prompt = service._build_proactive_prompt(
        history=[],
        user_id="proactive_user",
        now=datetime(2026, 6, 29, 20, 0, tzinfo=timezone.utc),
    )[0]["content"]

    assert "Skill · 主动触达" not in private_prompt
    assert "用户超过36小时未主动发消息" not in private_prompt
    assert "Skill · 主动触达" in proactive_prompt
    assert "用户超过36小时未主动发消息" in proactive_prompt
    assert "沉默是默认选项" in proactive_prompt
    assert "客服回访、打卡、提醒或安抚推送" in proactive_prompt


@pytest.mark.asyncio
async def test_proactive_touch_defaults_to_silence_without_explicit_send() -> None:
    engine, session_factory = await _make_session()
    now = datetime(2026, 6, 29, 20, 0, tzinfo=timezone.utc)
    fake_service = FakeLLMService(response="楼下那棵树刚被雨打亮了一下。")
    service = AgentService(agent_id="lin_zhixia", llm_service=fake_service)

    try:
        async with session_factory() as session:
            conversation_id = await _seed_conversation(
                session,
                user_id="proactive_user",
                messages=[
                    (
                        "user",
                        "proactive_user",
                        "这两天有点忙，晚点说。",
                        now - timedelta(hours=40),
                    )
                ],
            )

            result = await service.generate_proactive_touch(
                user_id="proactive_user",
                db=session,
                conversation_id=conversation_id,
                now=now,
            )
            persisted = await _persisted_messages(session, conversation_id)

        assert result["action"] == "stay_silent"
        assert result["reason"] == "default_silence"
        evaluation = _assert_proactive_evaluation_shape(result)
        assert evaluation["action"] == "candidate"
        assert evaluation["reason"] == "candidate_window"
        assert fake_service.calls == []
        assert [(message.sender_type, message.content) for message in persisted] == [
            ("user", "这两天有点忙，晚点说。")
        ]
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_proactive_touch_stays_silent_after_recent_user_message() -> None:
    engine, session_factory = await _make_session()
    now = datetime(2026, 6, 29, 20, 0, tzinfo=timezone.utc)
    fake_service = FakeLLMService(response="窗台那杯水晒得有点温。")
    service = AgentService(agent_id="lin_zhixia", llm_service=fake_service)

    try:
        async with session_factory() as session:
            conversation_id = await _seed_conversation(
                session,
                user_id="recent_user",
                messages=[
                    (
                        "user",
                        "recent_user",
                        "我刚下班。",
                        now - timedelta(hours=2),
                    )
                ],
            )

            result = await service.generate_proactive_touch(
                user_id="recent_user",
                db=session,
                conversation_id=conversation_id,
                now=now,
                allow_send=True,
            )

        assert result["action"] == "stay_silent"
        assert result["reason"] == "recent_user_message"
        evaluation = _assert_proactive_evaluation_shape(result)
        assert evaluation["action"] == "stay_silent"
        assert evaluation["reason"] == "recent_user_message"
        assert fake_service.calls == []
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_proactive_touch_respects_agent_message_cooldown() -> None:
    engine, session_factory = await _make_session()
    now = datetime(2026, 6, 29, 20, 0, tzinfo=timezone.utc)
    fake_service = FakeLLMService(response="刚看到一张很薄的月亮。")
    service = AgentService(agent_id="lin_zhixia", llm_service=fake_service)

    try:
        async with session_factory() as session:
            conversation_id = await _seed_conversation(
                session,
                user_id="cooldown_user",
                messages=[
                    (
                        "user",
                        "cooldown_user",
                        "我先消失一下。",
                        now - timedelta(hours=40),
                    ),
                    (
                        "agent",
                        "lin_zhixia",
                        "嗯，那你先忙。",
                        now - timedelta(hours=3),
                    ),
                ],
            )

            result = await service.generate_proactive_touch(
                user_id="cooldown_user",
                db=session,
                conversation_id=conversation_id,
                now=now,
                allow_send=True,
            )

        assert result["action"] == "stay_silent"
        assert result["reason"] == "cooldown"
        evaluation = _assert_proactive_evaluation_shape(result)
        assert evaluation["action"] == "stay_silent"
        assert evaluation["reason"] == "cooldown"
        assert fake_service.calls == []
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_proactive_touch_persists_and_publishes_paced_chunks() -> None:
    engine, session_factory = await _make_session()
    now = datetime(2026, 6, 29, 20, 0, tzinfo=timezone.utc)
    fake_service = FakeLLMService(response="刚路过楼下那棵树，叶子被雨打得发亮。")
    service = AgentService(agent_id="lin_zhixia", llm_service=fake_service)
    conversation_key = "touch_user_lin_zhixia"
    queue = event_stream.subscribe(conversation_key)

    try:
        async with session_factory() as session:
            conversation_id = await _seed_conversation(
                session,
                user_id="touch_user",
                messages=[
                    (
                        "user",
                        "touch_user",
                        "这两天我应该不太上线。",
                        now - timedelta(hours=40),
                    )
                ],
            )

            result = await service.generate_proactive_touch(
                user_id="touch_user",
                db=session,
                conversation_id=conversation_id,
                now=now,
                allow_send=True,
                enable_split_delivery=True,
            )
            typing_event = await asyncio.wait_for(queue.get(), timeout=1)
            chunk_event = await asyncio.wait_for(queue.get(), timeout=1)
            persisted = await _persisted_messages(session, conversation_id)

        assert result["action"] == "proactive_message"
        assert result["content"] == "刚路过楼下那棵树，叶子被雨打得发亮。"
        evaluation = _assert_proactive_evaluation_shape(result)
        assert evaluation["action"] == "candidate"
        assert evaluation["reason"] == "candidate_window"
        assert result["chunks"][0]["content"] == result["content"]
        assert fake_service.calls
        assert "Skill · 主动触达" in fake_service.calls[0]["messages"][0]["content"]
        assert "主动触达候选时刻" in fake_service.calls[0]["messages"][-1]["content"]

        assert typing_event["type"] == "typing"
        assert typing_event["source"] == "proactive"
        assert chunk_event["type"] == "chunk"
        assert chunk_event["source"] == "proactive"
        assert chunk_event["content"] == result["content"]
        assert [(message.sender_type, message.content) for message in persisted] == [
            ("user", "这两天我应该不太上线。"),
            ("agent", "刚路过楼下那棵树，叶子被雨打得发亮。"),
        ]
    finally:
        event_stream.unsubscribe(conversation_key, queue)
        await engine.dispose()


@pytest.mark.asyncio
async def test_proactive_touch_blocks_customer_service_push_wording() -> None:
    engine, session_factory = await _make_session()
    now = datetime(2026, 6, 29, 20, 0, tzinfo=timezone.utc)
    fake_service = FakeLLMService(response="好久不见，最近怎么样？需要帮助吗")
    service = AgentService(agent_id="lin_zhixia", llm_service=fake_service)

    try:
        async with session_factory() as session:
            conversation_id = await _seed_conversation(
                session,
                user_id="blocked_user",
                messages=[
                    (
                        "user",
                        "blocked_user",
                        "我要忙几天。",
                        now - timedelta(hours=40),
                    )
                ],
            )

            result = await service.generate_proactive_touch(
                user_id="blocked_user",
                db=session,
                conversation_id=conversation_id,
                now=now,
                allow_send=True,
            )
            persisted = await _persisted_messages(session, conversation_id)

        assert result["action"] == "stay_silent"
        assert result["reason"] == "guardrail_blocked"
        evaluation = _assert_proactive_evaluation_shape(result)
        assert evaluation["action"] == "candidate"
        assert evaluation["reason"] == "candidate_window"
        assert fake_service.calls
        assert [(message.sender_type, message.content) for message in persisted] == [
            ("user", "我要忙几天。")
        ]
    finally:
        await engine.dispose()
