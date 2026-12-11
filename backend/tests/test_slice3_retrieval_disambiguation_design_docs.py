from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = REPO_ROOT / "docs" / "current" / "Slice3-retrieval-disambiguation-design.md"


def test_retrieval_disambiguation_design_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Retrieval Disambiguation Design v0",
        "../../eval/baseline.json",
        "../../eval/scenarios/long_memory_multi_turn.json",
        "../../eval/scenarios/similar_memory_interference.json",
        "Slice3-retrieval-guardrail-review-findings-v0.md",
        "Slice3-retrieval-guardrail-manual-review-pack.md",
        "slice2-scenario-gap-expansion-v0",
        "scenario_count: 12",
    ]
    for term in required_terms:
        assert term in document


def test_retrieval_disambiguation_design_summarizes_target_risks() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "long_memory_multi_turn",
        "similar_memory_interference",
        "真实检索风险",
        "相似记忆污染风险",
        "小黑/挑食",
        "杯子/画桌",
        "小黑/猫粮",
    ]
    for term in required_terms:
        assert term in document


def test_retrieval_disambiguation_design_compares_three_options() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_options = [
        "方案 A：memory grouping",
        "方案 B：query-term disambiguation",
        "方案 C：prompt memory labeling",
    ]
    for option in required_options:
        assert option in document

    required_axes = [
        "有限视角",
        "避免相似记忆串线",
        "AI 味",
        "可测试性",
        "运行时风险",
    ]
    for axis in required_axes:
        assert axis in document


def test_retrieval_disambiguation_design_recommends_minimal_runtime_patch() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "推荐方案：方案 C",
        "最小 runtime patch",
        "prompt memory labeling",
        "不改变 MemoryStream.retrieve 排序",
        "不把 label 暴露给 REST response",
        "不把 label 暴露给 WebSocket event",
        "不改 fake/local 回复",
    ]
    for term in required_terms:
        assert term in document


def test_retrieval_disambiguation_design_preserves_boundaries() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_boundaries = [
        "不改运行时行为",
        "不新增场景数量",
        "不接真实 LLM",
        "不新增真实 LLM judge",
        "不做前端",
        "不做多角色",
        "REST/WebSocket contract",
    ]
    for boundary in required_boundaries:
        assert boundary in document


def test_retrieval_disambiguation_design_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Retrieval Disambiguation Design" in docs_index
    assert "current/Slice3-retrieval-disambiguation-design.md" in docs_index
