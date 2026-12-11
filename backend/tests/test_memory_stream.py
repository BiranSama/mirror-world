from datetime import datetime, timedelta, timezone

from engine.memory.stream import MemoryStream


def test_memory_stream_appends_episodic_items_and_lists_recent() -> None:
    stream = MemoryStream(owner_id="lin_zhixia")

    first = stream.append_episodic(
        subject_id="user_1",
        content="用户说今天工作很累",
        importance=0.5,
    )
    second = stream.append_episodic(
        subject_id="user_1",
        content="用户问我在干嘛",
        importance=0.3,
    )

    assert first.id == 1
    assert first.kind == "episodic"
    assert second.id == 2
    assert stream.list_recent(limit=1) == [second]
    assert stream.list_recent(limit=5) == [second, first]


def test_memory_stream_can_filter_recent_items_by_subject() -> None:
    stream = MemoryStream(owner_id="lin_zhixia")
    user_memory = stream.append_episodic(
        subject_id="user_1",
        content="用户说今天工作很累",
        importance=0.5,
    )
    stream.append_episodic(
        subject_id="other_user",
        content="另一个用户说周末要出门",
        importance=0.4,
    )

    assert stream.list_recent(subject_id="user_1") == [user_memory]


def test_memory_stream_retrieves_by_relevance_importance_and_recency() -> None:
    stream = MemoryStream(owner_id="lin_zhixia")
    stream.append_episodic(
        subject_id="user_1",
        content="用户说今天工作很累",
        importance=0.9,
    )
    older_relevant = stream.append_episodic(
        subject_id="user_1",
        content="用户说自己的猫叫小黑",
        importance=0.2,
    )
    newer_relevant = stream.append_episodic(
        subject_id="user_1",
        content="用户问猫粮应该买哪种",
        importance=0.4,
    )

    results = stream.retrieve(query="猫 最近怎么样", subject_id="user_1", limit=3)

    assert results[0] == newer_relevant
    assert results[1] == older_relevant
    assert results[2].content == "用户说今天工作很累"


def test_memory_stream_retrieval_uses_importance_when_relevance_ties() -> None:
    stream = MemoryStream(owner_id="lin_zhixia")
    less_important = stream.append_episodic(
        subject_id="user_1",
        content="用户提到猫",
        importance=0.1,
    )
    more_important = stream.append_episodic(
        subject_id="user_1",
        content="用户认真说猫生病了",
        importance=0.9,
    )

    results = stream.retrieve(query="猫", subject_id="user_1", limit=2)

    assert results == [more_important, less_important]


def test_memory_stream_disambiguates_similar_life_memories_by_phrase_anchor() -> None:
    stream = MemoryStream(owner_id="lin_zhixia")
    cup_memory = stream.append_episodic(
        subject_id="user_1",
        content="用户两周前说想买一只蓝色陶瓷杯，放在画桌边。",
        importance=0.3,
    )
    stream.append_episodic(
        subject_id="user_1",
        content="用户昨天说小黑最近换了猫粮，想先观察它吃得稳不稳。",
        importance=0.95,
    )

    results = stream.retrieve(
        query="我之前说想买的那个东西，你还记得吗？",
        subject_id="user_1",
        limit=3,
        min_relevance=0.01,
    )

    assert results == [cup_memory]


def test_memory_stream_reflects_recent_episodic_memories() -> None:
    stream = MemoryStream(owner_id="lin_zhixia")
    stream.append_episodic(
        subject_id="user_1",
        content="user mentioned cat Xiaohei",
        importance=0.4,
    )
    stream.append_episodic(
        subject_id="user_1",
        content="agent replied about Xiaohei eating less",
        importance=0.5,
    )

    reflection = stream.reflect(subject_id="user_1", limit=5)

    assert reflection is not None
    assert reflection.kind == "reflection"
    assert reflection.subject_id == "user_1"
    assert "user mentioned cat Xiaohei" in reflection.content
    assert "agent replied about Xiaohei eating less" in reflection.content
    assert stream.list_recent(limit=1) == [reflection]


def test_memory_stream_retrieves_reflections() -> None:
    stream = MemoryStream(owner_id="lin_zhixia")
    reflection = stream.reflect(
        subject_id="user_1",
        source_items=[
            "user mentioned cat Xiaohei",
            "agent noticed Xiaohei eating less",
        ],
    )

    results = stream.retrieve(query="Xiaohei eating", subject_id="user_1", limit=3)

    assert results == [reflection]


def test_memory_stream_filters_forgotten_low_importance_old_items() -> None:
    stream = MemoryStream(owner_id="lin_zhixia")
    now = datetime(2026, 6, 20, tzinfo=timezone.utc)
    old_low_importance = stream.append_episodic(
        subject_id="user_1",
        content="user briefly mentioned an old umbrella",
        importance=0.1,
        created_at=now - timedelta(days=30),
    )
    high_importance = stream.append_episodic(
        subject_id="user_1",
        content="user said cat Xiaohei was seriously sick",
        importance=0.9,
        created_at=now - timedelta(days=30),
    )

    assert stream.maybe_forget(old_low_importance, now=now) is True
    assert stream.maybe_forget(high_importance, now=now) is False

    results = stream.retrieve(
        query="user cat old umbrella sick",
        subject_id="user_1",
        limit=5,
        now=now,
    )

    assert high_importance in results
    assert old_low_importance not in results
