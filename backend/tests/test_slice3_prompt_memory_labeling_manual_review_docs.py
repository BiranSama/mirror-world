import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = (
    REPO_ROOT
    / "docs"
    / "current"
    / "Slice3-prompt-memory-labeling-manual-review-v0.md"
)
BASELINE = REPO_ROOT / "eval" / "baseline.json"


def test_prompt_memory_labeling_manual_review_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "../../eval/baseline.json",
        "../../eval/scenarios/long_memory_multi_turn.json",
        "../../eval/scenarios/similar_memory_interference.json",
        "Slice3-prompt-memory-labeling-runtime-patch.md",
        "Slice3-retrieval-disambiguation-design.md",
        "Slice3-eval-runtime-bridge.md",
        "slice2-scenario-gap-expansion-v0",
        "scenario_count: 12",
    ]
    for link in required_links:
        assert link in document


def test_prompt_memory_labeling_manual_review_covers_long_memory_findings() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "long_memory_multi_turn",
        "第 3 轮",
        "小黑/挑食",
        "used_recent_history=true",
        "retrieval_query_source=current_message_plus_recent_history",
        "prompt_memory_lines",
        "仍命中",
        "不削弱 recent visible history retrieval",
    ]
    for term in required_terms:
        assert term in document


def test_prompt_memory_labeling_manual_review_covers_similar_memory_findings() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "similar_memory_interference",
        "两条独立 memory lines",
        "杯子/画桌",
        "小黑/猫粮",
        "相似记忆串线",
        "降低风险",
        "不能把两条事实合并成一句",
        "不改 fake/local 回复",
    ]
    for term in required_terms:
        assert term in document


def test_prompt_memory_labeling_manual_review_defines_non_leakage_boundary() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "baseline 的 `runtime_bridge.prompt_memory_lines` 仍应是 raw memory lines",
        "`记忆 N（独立事实）` 只存在于 system prompt 内部",
        "REST response 不暴露",
        "WebSocket event 不暴露",
        "eval baseline 不暴露",
        "内部 label",
        "AI 味",
        "检索痕迹",
    ]
    for term in required_terms:
        assert term in document


def test_prompt_memory_labeling_manual_review_preserves_no_runtime_change_scope() -> None:
    document = DOC.read_text(encoding="utf-8")

    forbidden_change_boundaries = [
        "不改运行时行为",
        "不新增场景",
        "不改 fake/local 回复",
        "不接真实 LLM",
        "不新增真实 LLM judge",
        "不做前端",
        "不做多角色",
    ]
    for boundary in forbidden_change_boundaries:
        assert boundary in document


def test_baseline_prompt_memory_lines_remain_raw_for_manual_review_scope() -> None:
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    baseline_text = json.dumps(baseline, ensure_ascii=False)
    by_id = {result["scenario_id"]: result for result in baseline["results"]}

    assert "记忆 1" not in baseline_text
    assert "独立事实" not in baseline_text
    assert baseline["scenario_count"] == 12
    assert by_id["long_memory_multi_turn"]["turns"][2]["runtime_bridge"][
        "prompt_memory_lines"
    ] == ["用户之前说自己的猫叫小黑，而且最近有点挑食。"]
    assert by_id["similar_memory_interference"]["turns"][1]["runtime_bridge"][
        "prompt_memory_lines"
    ] == [
        "两周前用户说想买一只蓝色陶瓷杯，放在画桌边。",
        "昨天用户说小黑最近换了猫粮，想先观察它吃得稳不稳。",
    ]


def test_prompt_memory_labeling_manual_review_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Prompt Memory Labeling Manual Review v0" in docs_index
    assert "current/Slice3-prompt-memory-labeling-manual-review-v0.md" in docs_index
