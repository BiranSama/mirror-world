import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.messages import get_db
from app.db.database import Base
from app.main import app
from app.services.llm_provider import LLMService


FORBIDDEN_RETRIEVAL_CONTRACT_TERMS = {
    "retrieval_query",
    "recent_visible_history",
    "prompt_memory_lines",
    "runtime_bridge",
    "query_context",
    "guardrail_diagnostics",
    "used_recent_history",
    "topic_shift_fallback",
    "filtered_history_count",
    "visible_history_count",
    "retrieval_query_source",
}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def fake_generate_response(self, messages, max_tokens=500, temperature=0.8):
        return "嗯，刚刚在画一张草稿。面条趴在旁边睡得很沉。"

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
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_messages_api_fast_path_returns_real_agent_response(client: TestClient) -> None:
    response = client.post(
        "/api/messages",
        json={
            "user_id": "smoke_user",
            "agent_id": "lin_zhixia",
            "content": "你在干嘛？",
            "enable_waiting_window": False,
            "enable_split_delivery": True,
        },
    )

    assert response.status_code == 200
    body = response.json()
    response.close()
    assert body["content"] == "嗯，刚刚在画一张草稿。面条趴在旁边睡得很沉。"
    assert body["message_id"] > 0
    assert body["agent_id"] == "lin_zhixia"
    assert body["conversation_id"] > 0
    assert body["content"] != "消息已接收，等待处理..."
    assert body["chunks"][0]["content"].startswith("嗯，刚刚")
    assert body["chunks"][0]["chunk_index"] == 0
    assert body["chunks"][0]["is_final"] is True
    assert body["chunks"][0]["typing_delay_ms"] == 400
    assert body["chunks"][0]["chunk_delay_ms"] > 0
    assert body["chunks"][0]["deliver_after_ms"] >= (
        body["chunks"][0]["typing_delay_ms"] + body["chunks"][0]["chunk_delay_ms"]
    )
    assert FORBIDDEN_RETRIEVAL_CONTRACT_TERMS.isdisjoint(body)
    assert all(
        FORBIDDEN_RETRIEVAL_CONTRACT_TERMS.isdisjoint(chunk)
        for chunk in body["chunks"]
    )


def test_messages_api_waiting_window_returns_real_agent_response(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/messages",
        json={
            "user_id": "smoke_user",
            "agent_id": "lin_zhixia",
            "content": "今天好累",
            "enable_waiting_window": True,
            "enable_split_delivery": True,
        },
    )

    assert response.status_code == 200
    body = response.json()
    response.close()
    assert body["content"] == "嗯，刚刚在画一张草稿。面条趴在旁边睡得很沉。"
    assert body["conversation_id"] > 0
    assert body["content"] != "消息已接收，等待处理..."
    assert body["chunks"][0]["content"].startswith("嗯，刚刚")
    assert body["chunks"][0]["typing_delay_ms"] == 400
    assert body["chunks"][0]["chunk_delay_ms"] > 0
    assert body["chunks"][0]["deliver_after_ms"] >= (
        body["chunks"][0]["typing_delay_ms"] + body["chunks"][0]["chunk_delay_ms"]
    )
    assert FORBIDDEN_RETRIEVAL_CONTRACT_TERMS.isdisjoint(body)
    assert all(
        FORBIDDEN_RETRIEVAL_CONTRACT_TERMS.isdisjoint(chunk)
        for chunk in body["chunks"]
    )


def test_messages_api_continues_same_conversation_and_persists_messages(
    client: TestClient,
) -> None:
    first = client.post(
        "/api/messages",
        json={
            "user_id": "smoke_user",
            "agent_id": "lin_zhixia",
            "content": "今天画得顺吗？",
            "enable_waiting_window": False,
            "enable_split_delivery": True,
        },
    )
    assert first.status_code == 200
    first_body = first.json()
    first.close()

    conversation_id = first_body["conversation_id"]
    assert conversation_id > 0

    with client.websocket_connect("/ws/events/smoke_user/lin_zhixia") as websocket:
        second = client.post(
            "/api/messages",
            json={
                "conversation_id": str(conversation_id),
                "user_id": "smoke_user",
                "agent_id": "lin_zhixia",
                "content": "那面条呢？",
                "enable_waiting_window": False,
                "enable_split_delivery": True,
            },
        )
        assert second.status_code == 200
        second_body = second.json()
        second.close()

        typing_event = websocket.receive_json()
        chunk_event = websocket.receive_json()

    assert second_body["conversation_id"] == conversation_id
    assert typing_event["type"] == "typing"
    assert typing_event["conversation_key"] == "smoke_user_lin_zhixia"
    assert chunk_event["type"] == "chunk"
    assert chunk_event["conversation_key"] == "smoke_user_lin_zhixia"
    assert chunk_event["content"].startswith("嗯，刚刚")
