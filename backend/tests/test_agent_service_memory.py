import pytest
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.models import Message
from app.db.database import Base
from app.services.agent_service import AgentService
from app.services.memory_store import MemoryStore
from engine.actions.registry import Action
from engine.memory.stream import MemoryStream
from engine.runtime.loop import ThinkerDecision
from engine.state.character_state import CharacterState
from engine.suspense.queue import SuspenseQueue


@pytest.mark.asyncio
async def test_agent_service_writes_user_and_visible_agent_memories() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    memory_store = MemoryStore()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        service = AgentService(agent_id="lin_zhixia", memory_store=memory_store)

        async def fake_decide(context):
            return ThinkerDecision(
                inner_monologue="我想简单回一句。",
                actions=[
                    Action(
                        name="send_message",
                        args={
                            "content": "嗯，听起来是真的累。",
                            "agent_id": "lin_zhixia",
                        },
                    )
                ],
            )

        service.thinker.decide = fake_decide

        await service._generate_response(
            user_id="user_1",
            user_message="今天工作好累",
            db=session,
            enable_split_delivery=True,
        )

    memories = memory_store.for_agent("lin_zhixia").list_recent(limit=5)

    assert [memory.content for memory in memories] == [
        "林知夏回复：嗯，听起来是真的累。",
        "用户说：今天工作好累",
    ]
    assert all("我想简单回一句" not in memory.content for memory in memories)


@pytest.mark.asyncio
async def test_agent_service_writes_silence_memory_without_inner_monologue() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    memory_store = MemoryStore()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        service = AgentService(agent_id="lin_zhixia", memory_store=memory_store)

        async def fake_decide(context):
            return ThinkerDecision(
                inner_monologue="我看见了，但现在不想回。",
                actions=[Action(name="stay_silent", args={"reason": "low_energy"})],
            )

        service.thinker.decide = fake_decide

        await service._generate_response(
            user_id="user_1",
            user_message="在吗？",
            db=session,
            enable_split_delivery=True,
        )

    memories = memory_store.for_agent("lin_zhixia").list_recent(limit=5)

    assert [memory.content for memory in memories] == [
        "林知夏选择沉默：read_no_reply",
        "用户说：在吗？",
    ]
    assert all("我看见了" not in memory.content for memory in memories)
    assert all("low_energy" not in memory.content for memory in memories)


def test_agent_service_prompt_includes_retrieved_memories() -> None:
    memory_store = MemoryStore()
    stream: MemoryStream = memory_store.for_agent("lin_zhixia")
    stream.append_episodic(
        subject_id="user_1",
        content="用户说自己的猫叫小黑",
        importance=0.8,
    )
    stream.append_episodic(
        subject_id="user_1",
        content="用户昨天说开会很累",
        importance=0.5,
    )
    service = AgentService(agent_id="lin_zhixia", memory_store=memory_store)

    prompt = service._build_prompt(
        history=[],
        current_message="小黑最近怎么样？",
        user_id="user_1",
    )

    system_prompt = prompt[0]["content"]
    assert "# 相关记忆" in system_prompt
    assert "用户说自己的猫叫小黑" in system_prompt
    assert "用户昨天说开会很累" not in system_prompt


def test_agent_service_prompt_labels_retrieved_memories_as_independent_facts() -> None:
    memory_store = MemoryStore()
    stream: MemoryStream = memory_store.for_agent("lin_zhixia")
    memory = "用户说自己的猫叫小黑"
    stream.append_episodic(
        subject_id="user_1",
        content=memory,
        importance=0.8,
    )
    service = AgentService(agent_id="lin_zhixia", memory_store=memory_store)

    prompt = service._build_prompt(
        history=[],
        current_message="小黑最近怎么样？",
        user_id="user_1",
    )

    system_prompt = prompt[0]["content"]
    assert "# 相关记忆" in system_prompt
    assert f"- 记忆 1（独立事实）：{memory}" in system_prompt
    assert f"\n- {memory}" not in system_prompt


def test_agent_service_prompt_includes_retrieved_reflection() -> None:
    memory_store = MemoryStore()
    stream: MemoryStream = memory_store.for_agent("lin_zhixia")
    reflection = stream.reflect(
        subject_id="user_1",
        source_items=[
            "user mentioned cat Xiaohei",
            "agent noticed Xiaohei eating less",
        ],
    )
    service = AgentService(agent_id="lin_zhixia", memory_store=memory_store)

    prompt = service._build_prompt(
        history=[],
        current_message="How is Xiaohei eating?",
        user_id="user_1",
    )

    system_prompt = prompt[0]["content"]
    assert "# 相关记忆" in system_prompt
    assert reflection.content in system_prompt


def test_agent_service_prompt_disambiguates_similar_memory_candidates() -> None:
    memory_store = MemoryStore()
    stream: MemoryStream = memory_store.for_agent("lin_zhixia")
    cup_memory = "用户两周前说想买一只蓝色陶瓷杯，放在画桌边。"
    cat_memory = "用户昨天说小黑最近换了猫粮，想先观察它吃得稳不稳。"
    stream.append_episodic(
        subject_id="user_1",
        content=cup_memory,
        importance=0.3,
    )
    stream.append_episodic(
        subject_id="user_1",
        content=cat_memory,
        importance=0.95,
    )
    service = AgentService(agent_id="lin_zhixia", memory_store=memory_store)

    prompt = service._build_prompt(
        history=[],
        current_message="我之前说想买的那个东西，你还记得吗？",
        user_id="user_1",
    )

    system_prompt = prompt[0]["content"]
    assert cup_memory in system_prompt
    assert cat_memory not in system_prompt


def test_agent_service_prompt_keeps_similar_memories_as_separate_labeled_facts() -> None:
    memory_store = MemoryStore()
    stream: MemoryStream = memory_store.for_agent("lin_zhixia")
    cup_memory = "用户两周前说想买一只蓝色陶瓷杯，放在画桌边。"
    cat_memory = "用户昨天说小黑最近换了猫粮，想先观察它吃得稳不稳。"
    stream.append_episodic(
        subject_id="user_1",
        content=cup_memory,
        importance=0.8,
    )
    stream.append_episodic(
        subject_id="user_1",
        content=cat_memory,
        importance=0.8,
    )
    service = AgentService(agent_id="lin_zhixia", memory_store=memory_store)

    prompt = service._build_prompt(
        history=[],
        current_message="小黑猫粮和蓝色陶瓷杯画桌那两件事，别混了。",
        user_id="user_1",
    )

    system_prompt = prompt[0]["content"]
    labeled_memory_lines = [
        line
        for line in system_prompt.splitlines()
        if "记忆 " in line and "（独立事实）：" in line
    ]
    assert len(labeled_memory_lines) == 2
    assert sum(cup_memory in line for line in labeled_memory_lines) == 1
    assert sum(cat_memory in line for line in labeled_memory_lines) == 1
    assert all(
        not ("画桌" in line and "猫粮" in line) for line in labeled_memory_lines
    )


def test_agent_service_prompt_uses_recent_visible_history_for_memory_retrieval() -> None:
    memory_store = MemoryStore()
    stream: MemoryStream = memory_store.for_agent("lin_zhixia")
    cat_memory = "用户之前说自己的猫叫小黑，而且最近有点挑食。"
    stream.append_episodic(
        subject_id="user_1",
        content=cat_memory,
        importance=0.8,
    )
    service = AgentService(agent_id="lin_zhixia", memory_store=memory_store)
    history = [
        Message(sender_type="user", sender_id="user_1", content="你还记得我上次说小黑挑食吗？"),
        Message(sender_type="agent", sender_id="lin_zhixia", content="记得，小黑挑食那阵你挺担心的。"),
        Message(sender_type="user", sender_id="user_1", content="我后来换了猫粮。"),
        Message(sender_type="agent", sender_id="lin_zhixia", content="换猫粮这步挺实际，先看它吃得稳不稳。"),
    ]

    prompt = service._build_prompt(
        history=history,
        current_message="你觉得我是不是太紧张它了？",
        user_id="user_1",
    )

    system_prompt = prompt[0]["content"]
    assert cat_memory in system_prompt
    assert "你还记得我上次说小黑挑食吗？" in prompt[-5]["content"]
    assert "你觉得我是不是太紧张它了？" == prompt[-1]["content"]
    assert "current_message + recent visible history" not in system_prompt


def test_agent_service_recent_history_guardrail_limits_window_and_filters_visible_messages() -> None:
    service = AgentService(agent_id="lin_zhixia", memory_store=MemoryStore())
    current_message = "你觉得我是不是太紧张它了？"
    history = [
        Message(sender_type="user", sender_id="user_1", content="窗口外用户消息"),
        Message(sender_type="agent", sender_id="lin_zhixia", content="窗口外角色消息"),
        Message(sender_type="system", sender_id="system", content="不可见系统消息"),
        Message(sender_type="assistant", sender_id="lin_zhixia", content="非 agent 类型消息"),
        Message(sender_type="user", sender_id="user_1", content="你还记得我上次说小黑挑食吗？"),
        Message(sender_type="agent", sender_id="lin_zhixia", content="记得，小黑挑食那阵你挺担心的。"),
        Message(sender_type="user", sender_id="user_1", content="   "),
        Message(sender_type="user", sender_id="user_1", content="我后来换了猫粮。"),
        Message(sender_type="agent", sender_id="lin_zhixia", content="换猫粮这步挺实际，先看它吃得稳不稳。"),
        Message(sender_type="user", sender_id="user_1", content=current_message),
    ]

    recent_history = service._recent_visible_history_for_retrieval(
        history=history,
        current_message=current_message,
    )

    assert [message.content.strip() for message in recent_history] == [
        "你还记得我上次说小黑挑食吗？",
        "记得，小黑挑食那阵你挺担心的。",
        "我后来换了猫粮。",
        "换猫粮这步挺实际，先看它吃得稳不稳。",
    ]


def test_agent_service_topic_shift_does_not_carry_recent_history_into_retrieval() -> None:
    memory_store = MemoryStore()
    stream: MemoryStream = memory_store.for_agent("lin_zhixia")
    cat_memory = "用户之前说自己的猫叫小黑，而且最近有点挑食。"
    stream.append_episodic(
        subject_id="user_1",
        content=cat_memory,
        importance=0.8,
    )
    service = AgentService(agent_id="lin_zhixia", memory_store=memory_store)
    history = [
        Message(sender_type="user", sender_id="user_1", content="你还记得我上次说小黑挑食吗？"),
        Message(sender_type="agent", sender_id="lin_zhixia", content="记得，小黑挑食那阵你挺担心的。"),
    ]

    current_message = "明天面试路线怎么走？"
    assert service._build_memory_retrieval_query(
        history=history,
        current_message=current_message,
    ) == current_message

    prompt = service._build_prompt(
        history=history,
        current_message=current_message,
        user_id="user_1",
    )

    system_prompt = prompt[0]["content"]
    assert cat_memory not in system_prompt


def test_agent_service_prompt_includes_character_state_and_due_pending_items() -> None:
    now = datetime(2026, 6, 20, 10, 0, tzinfo=timezone.utc)
    state = CharacterState(
        mood="tired",
        energy=0.2,
        availability="low_energy",
        updated_at=now,
    )
    suspense_queue = SuspenseQueue(owner_id="lin_zhixia")
    suspense_queue.set_pending(
        subject_id="user_1",
        content="later ask whether the interview ended",
        trigger_at=now - timedelta(minutes=1),
        weight=0.8,
    )
    suspense_queue.set_pending(
        subject_id="user_1",
        content="future check-in",
        trigger_at=now + timedelta(hours=1),
        weight=0.8,
    )
    service = AgentService(
        agent_id="lin_zhixia",
        character_state=state,
        suspense_queue=suspense_queue,
    )

    prompt = service._build_prompt(
        history=[],
        current_message="I am back",
        user_id="user_1",
        now=now,
    )

    system_prompt = prompt[0]["content"]
    assert "# 当前状态" in system_prompt
    assert "mood: tired" in system_prompt
    assert "energy: 0.2" in system_prompt
    assert "availability: low_energy" in system_prompt
    assert "# 悬而未决" in system_prompt
    assert "later ask whether the interview ended" in system_prompt
    assert "future check-in" not in system_prompt
