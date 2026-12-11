import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.models import Message
from app.db.database import Base
from app.services.agent_service import AgentService
from app.services.llm_provider import FakeProvider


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


@pytest.mark.asyncio
async def test_agent_service_can_use_injected_fake_provider_end_to_end() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    provider = FakeProvider(response="fake provider reply")
    service = AgentService(agent_id="lin_zhixia", llm_provider=provider)

    async with session_factory() as session:
        result = await service._generate_response(
            user_id="test_user",
            user_message="hello from test",
            db=session,
            enable_split_delivery=True,
        )

    assert result["content"] == "fake provider reply"
    assert result["agent_id"] == "lin_zhixia"
    assert result["chunks"][0]["content"] == "fake provider reply"
    assert provider.calls
    assert provider.calls[0]["messages"][-1] == {
        "role": "user",
        "content": "hello from test",
    }
    assert [
        message
        for message in provider.calls[0]["messages"]
        if message == {"role": "user", "content": "hello from test"}
    ] == [{"role": "user", "content": "hello from test"}]


@pytest.mark.asyncio
async def test_agent_service_can_use_injected_fake_llm_service() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    fake_service = FakeLLMService(response="fake service reply")
    service = AgentService(agent_id="lin_zhixia", llm_service=fake_service)

    async with session_factory() as session:
        result = await service._generate_response(
            user_id="test_user",
            user_message="hello from service",
            db=session,
            enable_split_delivery=False,
        )

    assert result["content"] == "fake service reply"
    assert fake_service.calls
    assert fake_service.calls[0]["messages"][-1] == {
        "role": "user",
        "content": "hello from service",
    }
    assert [
        message
        for message in fake_service.calls[0]["messages"]
        if message == {"role": "user", "content": "hello from service"}
    ] == [{"role": "user", "content": "hello from service"}]


@pytest.mark.asyncio
async def test_agent_service_continues_same_conversation_and_persists_messages() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    fake_service = FakeLLMService(response="嗯，刚刚在画一张草稿。")
    service = AgentService(agent_id="lin_zhixia", llm_service=fake_service)

    async with session_factory() as session:
        first = await service._generate_response(
            user_id="test_user",
            user_message="今天画得顺吗？",
            db=session,
            enable_split_delivery=True,
        )
        conversation_id = first["conversation_id"]

        second = await service._generate_response(
            user_id="test_user",
            user_message="那面条呢？",
            db=session,
            conversation_id=conversation_id,
            enable_split_delivery=True,
        )

        result = await session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
        )
        persisted_messages = [
            (message.sender_type, message.content)
            for message in result.scalars().all()
        ]

    assert second["conversation_id"] == conversation_id
    assert persisted_messages == [
        ("user", "今天画得顺吗？"),
        ("agent", "嗯，刚刚在画一张草稿。"),
        ("user", "那面条呢？"),
        ("agent", "嗯，刚刚在画一张草稿。"),
    ]
