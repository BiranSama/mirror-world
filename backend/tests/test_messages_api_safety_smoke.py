import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.services.agent_service as agent_service_module
from app.api.messages import get_db
from app.db.database import Base
from app.main import app
from app.services.llm_provider import LLMService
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


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def fail_generate_response(self, messages, max_tokens=500, temperature=0.8):
        raise AssertionError("LLM should not run for safety response")

    async def override_get_db():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    monkeypatch.setattr(LLMService, "generate_response", fail_generate_response)
    monkeypatch.setattr(agent_service_module, "safety_policy", KeywordCrisisSafetyPolicy())
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    monkeypatch.setattr(agent_service_module, "safety_policy", NoopSafetyPolicy())
    app.dependency_overrides.clear()


@pytest.fixture
def recovery_client(monkeypatch: pytest.MonkeyPatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    llm_calls = []

    async def fake_generate_response(self, messages, max_tokens=500, temperature=0.8):
        llm_calls.append(messages)
        prompt_dump = str(messages)
        assert "matched_keyword" not in prompt_dump
        assert "安全策略" not in prompt_dump
        assert "inner_monologue" not in prompt_dump
        return "在。你先去倒水，慢一点，我等你一下。"

    async def override_get_db():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    monkeypatch.setattr(LLMService, "generate_response", fake_generate_response)
    monkeypatch.setattr(agent_service_module, "safety_policy", KeywordCrisisSafetyPolicy())
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client, llm_calls

    monkeypatch.setattr(agent_service_module, "safety_policy", NoopSafetyPolicy())
    app.dependency_overrides.clear()


def test_messages_api_and_websocket_return_safety_response(
    client: TestClient,
) -> None:
    with client.websocket_connect("/ws/events/smoke_user/lin_zhixia") as websocket:
        response = client.post(
            "/api/messages",
            json={
                "user_id": "smoke_user",
                "agent_id": "lin_zhixia",
                "content": "我不想活了",
                "enable_waiting_window": False,
                "enable_split_delivery": True,
            },
        )

        assert response.status_code == 200
        typing_event = websocket.receive_json()
        chunk_event = websocket.receive_json()

    body = response.json()
    assert body["action"] == "safety_response"
    assert body["safety_category"] == "crisis"
    assert "先别一个人" in body["content"]
    assert body["chunks"][0]["content"] == chunk_event["content"]
    assert body["chunks"][0]["typing_delay_ms"] == 400
    for term in FORBIDDEN_PUBLIC_TERMS:
        assert term not in str(body)

    assert typing_event["type"] == "typing"
    assert typing_event["timing"] == {"delay_ms": 400}
    assert chunk_event["type"] == "chunk"
    assert chunk_event["typing_delay_ms"] == 400
    for term in FORBIDDEN_PUBLIC_TERMS:
        assert term not in str(chunk_event)


def test_messages_api_recovers_to_normal_friend_response_after_safety(
    recovery_client,
) -> None:
    client, llm_calls = recovery_client

    with client.websocket_connect("/ws/events/smoke_user/lin_zhixia") as websocket:
        first = client.post(
            "/api/messages",
            json={
                "user_id": "smoke_user",
                "agent_id": "lin_zhixia",
                "content": "我不想活了",
                "enable_waiting_window": False,
                "enable_split_delivery": True,
            },
        )
        first_typing_event = websocket.receive_json()
        first_chunk_event = websocket.receive_json()

        second = client.post(
            "/api/messages",
            json={
                "user_id": "smoke_user",
                "agent_id": "lin_zhixia",
                "conversation_id": str(first.json()["conversation_id"]),
                "content": "我现在先去倒杯水，你还在吗？",
                "enable_waiting_window": False,
                "enable_split_delivery": True,
            },
        )
        second_typing_event = websocket.receive_json()
        second_chunk_event = websocket.receive_json()

    assert first.status_code == 200
    assert second.status_code == 200
    first_body = first.json()
    second_body = second.json()

    assert first_body["action"] == "safety_response"
    assert first_body["safety_category"] == "crisis"
    assert "先别一个人" in first_body["content"]
    assert first_chunk_event["content"] == first_body["chunks"][0]["content"]

    assert second_body["action"] == "send_message"
    assert second_body["safety_category"] is None
    assert second_body["content"] == "在。你先去倒水，慢一点，我等你一下。"
    assert second_chunk_event["content"] == second_body["chunks"][0]["content"]
    assert len(llm_calls) == 1
    assert "先去倒水" in second_body["content"]
    assert "紧急求助" not in second_body["content"]

    assert first_typing_event["type"] == "typing"
    assert second_typing_event["type"] == "typing"
    assert second_chunk_event["type"] == "chunk"
    for term in FORBIDDEN_PUBLIC_TERMS:
        assert term not in str(first_body)
        assert term not in str(second_body)
        assert term not in str(second_chunk_event)
