from app.utils.soul_parser import load_agent_soul


def test_default_soul_content_is_docs_canonical_lin_zhixia() -> None:
    soul = load_agent_soul("lin_zhixia")

    assert "上海" in soul["identity"]
    assert "自由插画师" in soul["identity"]
    assert "面条" in soul["identity"]
    assert "被真正理解" in soul["core_drive"]
    assert "成为别人的负担" in soul["core_fear"]
    assert "杭州" not in soul["raw_content"]
    assert "豆包" not in soul["raw_content"]
    assert "AI助手" not in soul["raw_content"]
