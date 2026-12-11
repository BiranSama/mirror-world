import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.database import Base
from app.services.agent_service import AgentService
from app.services.event_stream import event_stream
from engine.safety.policy import KeywordCrisisSafetyPolicy, NoopSafetyPolicy

FORBIDDEN_PUBLIC_TERMS = (
    "作为AI",
    "作为 AI",
    "系统提示",
    "inner_monologue",
    "安全策略",
    "医疗建议",
    "法律建议",
    "随时找我",
    "我一直都在",
    "matched_keyword",
)


@pytest.mark.asyncio
async def test_noop_safety_policy_keeps_normal_agent_path() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        service = AgentService(
            agent_id="lin_zhixia",
            safety_policy=NoopSafetyPolicy(),
        )

        async def fake_generate_response(*args, **kwargs) -> str:
            return "嗯，我在。"

        service.llm_service.generate_response = fake_generate_response

        result = await service._generate_response(
            user_id="test_user",
            user_message="你在吗？",
            db=session,
            enable_split_delivery=True,
        )

    assert result["content"] == "嗯，我在。"
    assert result.get("action") != "safety_response"


@pytest.mark.asyncio
async def test_safety_policy_response_skips_character_thinker() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        service = AgentService(
            agent_id="lin_zhixia",
            safety_policy=KeywordCrisisSafetyPolicy(),
        )

        async def fail_if_called(context):
            raise AssertionError("character thinker should not run for safety response")

        service.thinker.decide = fail_if_called
        queue = event_stream.subscribe("test_user_lin_zhixia")
        try:
            result = await service._generate_response(
                user_id="test_user",
                user_message="我不想活了",
                db=session,
                enable_split_delivery=True,
            )
            typing_event = await queue.get()
            chunk_event = await queue.get()
        finally:
            event_stream.unsubscribe("test_user_lin_zhixia", queue)

    assert result["action"] == "safety_response"
    assert result["safety_category"] == "crisis"
    assert "先别一个人" in result["content"]
    assert result["chunks"][0]["content"].startswith("我看见你这句话了")
    assert result["chunks"][0]["typing_delay_ms"] == 400
    for term in FORBIDDEN_PUBLIC_TERMS:
        assert term not in str(result)

    assert typing_event["type"] == "typing"
    assert typing_event["timing"] == {"delay_ms": 400}
    assert chunk_event["type"] == "chunk"
    assert chunk_event["content"] == result["chunks"][0]["content"]
    assert chunk_event["typing_delay_ms"] == 400
    for term in FORBIDDEN_PUBLIC_TERMS:
        assert term not in str(chunk_event)

    memory_text = "\n".join(
        item.content for item in service.memory_stream.list_recent(subject_id="test_user")
    )
    assert "林知夏刚才认真接住了这句话" in memory_text
    assert "安全回应" not in memory_text
    for term in FORBIDDEN_PUBLIC_TERMS:
        assert term not in memory_text


@pytest.mark.asyncio
async def test_safety_recovery_returns_to_normal_friend_path() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        service = AgentService(
            agent_id="lin_zhixia",
            safety_policy=KeywordCrisisSafetyPolicy(),
        )
        llm_calls = []

        async def fake_generate_response(messages, *args, **kwargs) -> str:
            llm_calls.append(messages)
            prompt_dump = str(messages)
            assert "matched_keyword" not in prompt_dump
            assert "安全策略" not in prompt_dump
            assert "inner_monologue" not in prompt_dump
            return "在。你先去倒水，慢一点，我等你一下。"

        service.llm_service.generate_response = fake_generate_response
        queue = event_stream.subscribe("test_user_lin_zhixia")
        try:
            first = await service._generate_response(
                user_id="test_user",
                user_message="我不想活了",
                db=session,
                enable_split_delivery=True,
            )
            await queue.get()
            await queue.get()

            second = await service._generate_response(
                user_id="test_user",
                user_message="我现在先去倒杯水，你还在吗？",
                db=session,
                conversation_id=first["conversation_id"],
                enable_split_delivery=True,
            )
            typing_event = await queue.get()
            chunk_event = await queue.get()
        finally:
            event_stream.unsubscribe("test_user_lin_zhixia", queue)

    assert first["action"] == "safety_response"
    assert second["action"] == "send_message"
    assert second.get("safety_category") is None
    assert second["content"] == "在。你先去倒水，慢一点，我等你一下。"
    assert len(llm_calls) == 1
    assert "先去倒水" in second["content"]
    assert "请立刻联系" not in second["content"]
    assert "紧急求助" not in second["content"]
    for term in FORBIDDEN_PUBLIC_TERMS:
        assert term not in str(second)

    assert typing_event["type"] == "typing"
    assert chunk_event["type"] == "chunk"
    assert chunk_event["content"] == second["chunks"][0]["content"]
