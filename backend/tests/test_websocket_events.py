import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.services.agent_service as agent_service_module
from app.api.messages import get_db
from app.db.database import Base
from app.main import app
from app.services.llm_provider import LLMService
from app.services.memory_store import MemoryStore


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
    "记忆 1",
    "独立事实",
}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    prompts: list[list[dict[str, str]]] = []

    async def fake_generate_response(self, messages, max_tokens=500, temperature=0.8):
        prompts.append(messages)
        return "嗯，刚刚在画一张草稿。"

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
    monkeypatch.setattr(agent_service_module, "memory_store", MemoryStore())
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        test_client.captured_prompts = prompts
        yield test_client

    app.dependency_overrides.clear()


def test_message_post_publishes_typing_and_chunk_events(client: TestClient) -> None:
    with client.websocket_connect("/ws/events/smoke_user/lin_zhixia") as websocket:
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

        typing_event = websocket.receive_json()
        chunk_event = websocket.receive_json()

    assert typing_event["type"] == "typing"
    assert typing_event["conversation_key"] == "smoke_user_lin_zhixia"
    assert typing_event["agent_id"] == "lin_zhixia"
    assert typing_event["is_typing"] is True
    assert typing_event["timing"] == {"delay_ms": 400}
    assert FORBIDDEN_RETRIEVAL_CONTRACT_TERMS.isdisjoint(typing_event)

    assert chunk_event["type"] == "chunk"
    assert chunk_event["conversation_key"] == "smoke_user_lin_zhixia"
    assert chunk_event["agent_id"] == "lin_zhixia"
    assert chunk_event["content"] == "嗯，刚刚在画一张草稿。"
    assert chunk_event["chunk_index"] == 0
    assert chunk_event["is_final"] is True
    assert chunk_event["typing_delay_ms"] == 400
    assert chunk_event["chunk_delay_ms"] > 0
    assert chunk_event["deliver_after_ms"] >= (
        chunk_event["typing_delay_ms"] + chunk_event["chunk_delay_ms"]
    )
    assert FORBIDDEN_RETRIEVAL_CONTRACT_TERMS.isdisjoint(chunk_event)


def test_websocket_chunk_does_not_leak_prompt_memory_labels(
    client: TestClient,
) -> None:
    first = client.post(
        "/api/messages",
        json={
            "user_id": "label_user",
            "agent_id": "lin_zhixia",
            "content": "我的猫叫小黑",
            "enable_waiting_window": False,
            "enable_split_delivery": True,
        },
    )
    assert first.status_code == 200

    with client.websocket_connect("/ws/events/label_user/lin_zhixia") as websocket:
        second = client.post(
            "/api/messages",
            json={
                "user_id": "label_user",
                "agent_id": "lin_zhixia",
                "content": "小黑最近怎么样？",
                "enable_waiting_window": False,
                "enable_split_delivery": True,
            },
        )
        assert second.status_code == 200

        typing_event = websocket.receive_json()
        chunk_event = websocket.receive_json()

    second_system_prompt = client.captured_prompts[1][0]["content"]
    assert "记忆 1（独立事实）：" in second_system_prompt
    assert "用户说：我的猫叫小黑" in second_system_prompt

    assert FORBIDDEN_RETRIEVAL_CONTRACT_TERMS.isdisjoint(typing_event)
    assert FORBIDDEN_RETRIEVAL_CONTRACT_TERMS.isdisjoint(chunk_event)
    serialized_chunk = json.dumps(chunk_event, ensure_ascii=False)
    assert "记忆 1" not in serialized_chunk
    assert "独立事实" not in serialized_chunk
    assert "prompt_memory_lines" not in serialized_chunk
    assert "runtime_bridge" not in serialized_chunk
