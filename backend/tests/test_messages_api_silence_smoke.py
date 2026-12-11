import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.services.agent_service as agent_service_module
from app.api.messages import get_db
from app.db.database import Base
from app.main import app
from app.services.agent_context_store import AgentContextStore
from engine.actions.registry import Action
from engine.runtime.loop import ThinkerDecision
from engine.runtime.thinker import LLMThinker


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def fake_decide(self, context):
        return ThinkerDecision(
            inner_monologue="我看见了，但此刻不想马上回。",
            actions=[Action(name="stay_silent", args={"reason": "low_energy"})],
        )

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

    monkeypatch.setattr(LLMThinker, "decide", fake_decide)
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def recovery_client(monkeypatch: pytest.MonkeyPatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    captured_prompts = []

    async def fake_decide(self, context):
        captured_prompts.append(context.prompt_messages)
        if len(captured_prompts) == 1:
            return ThinkerDecision(
                inner_monologue="我看见了，但此刻不想马上回。",
                actions=[Action(name="stay_silent", args={"reason": "low_energy"})],
            )
        return ThinkerDecision(
            inner_monologue="",
            actions=[
                Action(
                    name="send_message",
                    args={
                        "agent_id": context.agent_id,
                        "content": "刚才那一下没接住，不是故意。让我缓一下。",
                    },
                )
            ],
        )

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

    monkeypatch.setattr(LLMThinker, "decide", fake_decide)
    monkeypatch.setattr(
        agent_service_module,
        "agent_context_store",
        AgentContextStore(),
    )
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client, captured_prompts

    app.dependency_overrides.clear()


def test_messages_api_and_websocket_express_stay_silent(client: TestClient) -> None:
    with client.websocket_connect("/ws/events/smoke_user/lin_zhixia") as websocket:
        response = client.post(
            "/api/messages",
            json={
                "user_id": "smoke_user",
                "agent_id": "lin_zhixia",
                "content": "在吗？",
                "enable_waiting_window": False,
                "enable_split_delivery": True,
            },
        )

        assert response.status_code == 200
        event = websocket.receive_json()

    body = response.json()
    assert body["content"] == ""
    assert body["chunks"] == []
    assert body["action"] == "stay_silent"
    assert body["silence_reason"] is None
    assert body["silence_state"] == "read_no_reply"
    assert body["timing"] == {
        "read_after_ms": 500,
        "silence_after_ms": 1200,
        "deliver_after_ms": 1700,
        "possible_followup_after_ms": 900000,
    }
    assert "看见了" not in str(body)
    assert "low_energy" not in str(body)

    assert event["type"] == "silence"
    assert event["conversation_key"] == "smoke_user_lin_zhixia"
    assert event["agent_id"] == "lin_zhixia"
    assert "reason" not in event
    assert event["silence_state"] == "read_no_reply"
    assert event["timing"] == body["timing"]
    assert "low_energy" not in str(event)


def test_messages_api_recovery_prompt_carries_silence_context(recovery_client) -> None:
    client, captured_prompts = recovery_client

    with client.websocket_connect("/ws/events/smoke_user/lin_zhixia") as websocket:
        first = client.post(
            "/api/messages",
            json={
                "user_id": "smoke_user",
                "agent_id": "lin_zhixia",
                "content": "在吗？你为什么不回我",
                "enable_waiting_window": False,
                "enable_split_delivery": True,
            },
        )
        silence_event = websocket.receive_json()

        second = client.post(
            "/api/messages",
            json={
                "user_id": "smoke_user",
                "agent_id": "lin_zhixia",
                "conversation_id": str(first.json()["conversation_id"]),
                "content": "算了，你忙完再说也行",
                "enable_waiting_window": False,
                "enable_split_delivery": True,
            },
        )
        typing_event = websocket.receive_json()
        chunk_event = websocket.receive_json()

    first_body = first.json()
    second_body = second.json()
    recovery_system_prompt = captured_prompts[1][0]["content"]

    assert first.status_code == 200
    assert second.status_code == 200
    assert first_body["action"] == "stay_silent"
    assert second_body["action"] == "send_message"
    assert silence_event["type"] == "silence"
    assert typing_event["type"] == "typing"
    assert chunk_event["type"] == "chunk"
    assert "# 刚才的节奏" in recovery_system_prompt
    assert "在吗？你为什么不回我" in recovery_system_prompt
    assert "之后可能再回" not in recovery_system_prompt
    assert "low_energy" not in recovery_system_prompt
    assert "inner_monologue" not in recovery_system_prompt
    assert "刚才那一下没接住" in second_body["content"]
