from engine.perspective.cognitive_map import Belief, CognitiveMap


def test_cognitive_map_adds_and_gets_beliefs_about_user() -> None:
    cognitive_map = CognitiveMap(owner_id="lin_zhixia")

    belief = cognitive_map.add_belief(
        about_id="user_1",
        fact="用户今天工作很累",
        source="direct_message",
        confidence=0.8,
    )

    assert belief.fact == "用户今天工作很累"
    assert belief.source == "direct_message"
    assert belief.confidence == 0.8
    assert cognitive_map.get_beliefs("user_1") == [belief]
    assert cognitive_map.get_beliefs("other_user") == []


def test_cognitive_map_reader_cannot_mutate_internal_beliefs() -> None:
    cognitive_map = CognitiveMap(owner_id="lin_zhixia")
    belief = cognitive_map.add_belief(
        about_id="user_1",
        fact="用户养了一只猫",
        source="direct_message",
        confidence=0.9,
    )

    read_beliefs: list[Belief] = cognitive_map.get_beliefs("user_1")
    read_beliefs.clear()

    assert cognitive_map.get_beliefs("user_1") == [belief]
