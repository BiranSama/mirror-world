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


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    prompts: list[list[dict[str, str]]] = []

    async def fake_generate_response(self, messages, max_tokens=500, temperature=0.8):
        prompts.append(messages)
        return "小黑这个名字还挺可爱的。"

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


def test_messages_api_injects_previous_related_memory_into_prompt(
    client: TestClient,
) -> None:
    first = client.post(
        "/api/messages",
        json={
            "user_id": "memory_user",
            "agent_id": "lin_zhixia",
            "content": "我的猫叫小黑",
            "enable_waiting_window": False,
            "enable_split_delivery": True,
        },
    )
    assert first.status_code == 200

    second = client.post(
        "/api/messages",
        json={
            "user_id": "memory_user",
            "agent_id": "lin_zhixia",
            "content": "小黑最近总是不吃饭",
            "enable_waiting_window": False,
            "enable_split_delivery": True,
        },
    )
    assert second.status_code == 200

    second_system_prompt = client.captured_prompts[1][0]["content"]
    assert "# 相关记忆" in second_system_prompt
    assert "记忆 1（独立事实）：" in second_system_prompt
    assert "用户说：我的猫叫小黑" in second_system_prompt
    assert "林知夏回复：小黑这个名字还挺可爱的。" in second_system_prompt

    response_payload = json.dumps(second.json(), ensure_ascii=False)
    assert "记忆 1" not in response_payload
    assert "独立事实" not in response_payload
    assert "prompt_memory_lines" not in response_payload
    assert "runtime_bridge" not in response_payload
