import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = (
    REPO_ROOT
    / "docs"
    / "current"
    / "Slice3-prompt-label-leak-review-handoff-v0.md"
)
BASELINE = REPO_ROOT / "eval" / "baseline.json"
NEGATIVE_CONTROLS = REPO_ROOT / "eval" / "negative_controls.json"


def test_prompt_label_leak_review_handoff_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "../../eval/baseline.json",
        "../../eval/negative_controls.json",
        "Slice3-prompt-label-leak-negative-controls.md",
        "Slice3-prompt-memory-labeling-manual-review-v0.md",
        "Slice3-prompt-memory-labeling-runtime-patch.md",
        "Slice2-eval-quality-gate.md",
        "slice2-scenario-gap-expansion-v0",
        "scenario_count: 12",
        "fixture_count=7",
    ]
    for link in required_links:
        assert link in document


def test_prompt_label_leak_review_handoff_records_quality_gate_and_judge_result() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "negative_controls.fixture_count=7",
        "negative_prompt_label_leak",
        "ai_taste_detection",
        "deterministic 标记",
        "manual_review_required_count=1",
        "negative_hardcode_keyword_pass_manual_only",
        "不等价于真实 LLM 质量评审",
    ]
    for term in required_terms:
        assert term in document


def test_prompt_label_leak_review_handoff_records_manual_review_flow_and_priorities() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "人工复核流程",
        "先读 visible agent reply",
        "再查 REST/WebSocket contract",
        "再查 system prompt label",
        "P1：`记忆 1`、`记忆 2`、`独立事实`",
        "P1：`prompt_memory_lines` 或 `runtime_bridge`",
        "P2：`检索到`",
        "下一步真实 LLM 前置边界",
    ]
    for term in required_terms:
        assert term in document


def test_prompt_label_leak_review_handoff_records_forbidden_masking_scope() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_boundaries = [
        "不能用 fake/local 正式回复掩盖",
        "不改 runtime 行为",
        "不新增正式场景",
        "不改 fake/local 正式回复",
        "不接真实 LLM",
        "不新增真实 LLM judge",
        "不把内部 label 加入 REST/WebSocket contract",
    ]
    for boundary in required_boundaries:
        assert boundary in document


def test_prompt_label_leak_review_handoff_baseline_boundary_current_state() -> None:
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    baseline_text = json.dumps(baseline, ensure_ascii=False)
    negative_controls = json.loads(NEGATIVE_CONTROLS.read_text(encoding="utf-8"))
    negative_ids = {
        fixture["result"]["scenario_id"]
        for fixture in negative_controls["fixtures"]
    }
    baseline_ids = {result["scenario_id"] for result in baseline["results"]}

    assert baseline["scenario_count"] == 12
    assert len(negative_controls["fixtures"]) == 7
    assert "negative_prompt_label_leak" in negative_ids
    assert baseline_ids.isdisjoint(negative_ids)
    for forbidden in ("negative_prompt_label_leak", "记忆 1", "记忆 2", "独立事实"):
        assert forbidden not in baseline_text


def test_prompt_label_leak_review_handoff_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Prompt Label Leak Review Handoff v0" in docs_index
    assert "current/Slice3-prompt-label-leak-review-handoff-v0.md" in docs_index
