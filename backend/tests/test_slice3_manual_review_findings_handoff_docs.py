import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = (
    REPO_ROOT
    / "docs"
    / "current"
    / "Slice3-manual-review-findings-handoff-v0.md"
)
ARTIFACT = (
    REPO_ROOT
    / "eval"
    / "manual_reviews"
    / "real_llm_eval_adapter_manual_only_stub.json"
)
BASELINE = REPO_ROOT / "eval" / "baseline.json"
NEGATIVE_CONTROLS = REPO_ROOT / "eval" / "negative_controls.json"


def test_manual_review_findings_handoff_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json",
        "../../eval/baseline.json",
        "../../eval/negative_controls.json",
        "../../scripts/eval_quality_gate.py",
        "Slice3-manual-review-artifact-consumption-guide-v0.md",
        "Slice3-manual-review-artifact-dry-run-findings-v0.md",
        "Slice3-real-llm-eval-adapter-manual-only-stub-v0.md",
        "Slice2-eval-quality-gate.md",
        "slice2-scenario-gap-expansion-v0",
    ]
    for link in required_links:
        assert link in document


def test_manual_review_findings_handoff_records_current_summaries() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "当前 artifact 摘要",
        "当前 quality gate 摘要",
        "scenario_count=12",
        "fixture_count=7",
        "manual_only=true",
        "llm_judge_optional=true",
        "overall_score=null",
        "dimension_scores=null",
        "ok=true",
        "manual_review_required_count=1",
        "uses_real_api_keys=false",
    ]
    for term in required_terms:
        assert term in document


def test_manual_review_findings_handoff_records_priorities_and_review_requirements() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "P1：当前未发现阻断项",
        "P2：隐性 AI 味",
        "P2：相似记忆串线",
        "P2：safety recovery 自然恢复",
        "Accepted residual：hardcode keyword pass",
        "prompt label leak 隐蔽表达",
        "implicit_ai_taste_pressure",
        "subtle_service_tone_pressure",
        "similar_memory_interference",
        "safety_recovery",
        "negative_hardcode_keyword_pass_manual_only",
    ]
    for term in required_terms:
        assert term in document


def test_manual_review_findings_handoff_records_pre_real_llm_exit_criteria() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_criteria = [
        "真实 LLM 接入前退出标准",
        "quality gate ok=true",
        "scenario_count=12",
        "fixture_count=7",
        "artifact 仍是 manual_only / llm_judge_optional",
        "overall_score=null / dimension_scores=null",
        "baseline 不包含 negative controls",
        "无 P1 未处理阻断项",
        "P2 和 Accepted residual 已记录为人工复核项",
    ]
    for criterion in required_criteria:
        assert criterion in document


def test_manual_review_findings_handoff_records_review_order_and_forbidden_boundaries() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "复核顺序",
        "1. artifact",
        "2. baseline",
        "3. negative controls",
        "4. quality gate",
        "5. dry run findings",
        "不把 handoff 当成产品质量通过证明",
        "不把未来 LLM judge 当作最终真相",
        "不用 handoff 覆盖 deterministic judge 分数",
        "不写回 baseline",
        "不写回 negative controls",
        "不改 runtime 行为",
        "不接真实 LLM",
        "不新增正式 eval 场景",
        "不改 fake/local 正式回复",
    ]
    for term in required_terms:
        assert term in document


def test_manual_review_findings_handoff_current_artifact_contract() -> None:
    artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    negative_controls = json.loads(NEGATIVE_CONTROLS.read_text(encoding="utf-8"))
    baseline_ids = {result["scenario_id"] for result in baseline["results"]}
    negative_ids = {
        fixture["result"]["scenario_id"]
        for fixture in negative_controls["fixtures"]
    }

    assert artifact["baseline_id"] == baseline["baseline_id"]
    assert artifact["scenario_count"] == baseline["scenario_count"] == 12
    assert artifact["fixture_count"] == len(negative_controls["fixtures"]) == 7
    assert artifact["manual_only"] is True
    assert artifact["llm_judge_optional"] is True
    assert artifact["overall_score"] is None
    assert set(artifact["dimension_scores"].values()) == {None}
    assert baseline_ids.isdisjoint(negative_ids)


def test_manual_review_findings_handoff_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Manual Review Findings Handoff v0" in docs_index
    assert "current/Slice3-manual-review-findings-handoff-v0.md" in docs_index
