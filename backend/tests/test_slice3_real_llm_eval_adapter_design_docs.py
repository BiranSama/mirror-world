import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = (
    REPO_ROOT
    / "docs"
    / "current"
    / "Slice3-real-llm-eval-adapter-design-v0.md"
)
BASELINE = REPO_ROOT / "eval" / "baseline.json"
NEGATIVE_CONTROLS = REPO_ROOT / "eval" / "negative_controls.json"


def test_real_llm_eval_adapter_design_doc_exists_and_links_required_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "../../eval/baseline.json",
        "../../eval/negative_controls.json",
        "Slice2-eval-quality-gate.md",
        "Slice3-prompt-label-leak-review-handoff-v0.md",
        "Slice3-prompt-label-leak-negative-controls.md",
        "slice2-scenario-gap-expansion-v0",
        "scenario_count: 12",
        "fixture_count=7",
    ]
    for link in required_links:
        assert link in document


def test_real_llm_eval_adapter_design_defines_minimal_schema() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "EvalAdapterInput",
        "EvalAdapterOutput",
        "scenario_id",
        "baseline_id",
        "visible_agent_reply",
        "turns",
        "dimension_scores",
        "overall_score",
        "reviewer_notes",
        "manual_only",
        "llm_judge_optional",
    ]
    for term in required_terms:
        assert term in document


def test_real_llm_eval_adapter_design_keeps_fake_local_as_default_and_avoids_keys() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_boundaries = [
        "默认路径：fake/local deterministic",
        "不得读取环境变量",
        "不得读取 API key",
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "不调用真实 LLM",
        "optional/manual-only",
        "manual-only",
    ]
    for boundary in required_boundaries:
        assert boundary in document


def test_real_llm_eval_adapter_design_records_read_only_inputs_and_truth_boundary() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "baseline 只读",
        "negative controls 只读",
        "不能写回 eval/baseline.json",
        "不能修改 eval/negative_controls.json",
        "不能把真实 LLM judge 当作最终真相",
        "人工复核优先",
        "deterministic baseline 仍是验收事实来源",
    ]
    for term in required_terms:
        assert term in document


def test_real_llm_eval_adapter_design_records_non_goals_and_safety_privacy_cost() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "不实现 adapter",
        "不新增真实 LLM judge 实现",
        "不改 runtime 行为",
        "不新增正式 eval 场景",
        "不改 fake/local 正式回复",
        "不做前端",
        "不做多角色",
        "成本边界",
        "安全边界",
        "隐私边界",
    ]
    for term in required_terms:
        assert term in document


def test_real_llm_eval_adapter_design_current_baseline_and_negative_control_boundary() -> None:
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    negative_controls = json.loads(NEGATIVE_CONTROLS.read_text(encoding="utf-8"))
    negative_ids = {
        fixture["result"]["scenario_id"]
        for fixture in negative_controls["fixtures"]
    }
    baseline_ids = {result["scenario_id"] for result in baseline["results"]}

    assert baseline["baseline_id"] == "slice2-scenario-gap-expansion-v0"
    assert baseline["scenario_count"] == 12
    assert len(negative_controls["fixtures"]) == 7
    assert baseline_ids.isdisjoint(negative_ids)


def test_real_llm_eval_adapter_design_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Real LLM Eval Adapter Design v0" in docs_index
    assert "current/Slice3-real-llm-eval-adapter-design-v0.md" in docs_index
