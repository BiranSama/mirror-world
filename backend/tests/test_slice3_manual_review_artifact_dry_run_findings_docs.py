import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = (
    REPO_ROOT
    / "docs"
    / "current"
    / "Slice3-manual-review-artifact-dry-run-findings-v0.md"
)
ARTIFACT = (
    REPO_ROOT
    / "eval"
    / "manual_reviews"
    / "real_llm_eval_adapter_manual_only_stub.json"
)
BASELINE = REPO_ROOT / "eval" / "baseline.json"
NEGATIVE_CONTROLS = REPO_ROOT / "eval" / "negative_controls.json"


def test_manual_review_artifact_dry_run_findings_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json",
        "../../eval/baseline.json",
        "../../eval/negative_controls.json",
        "../../scripts/eval_quality_gate.py",
        "Slice3-manual-review-artifact-consumption-guide-v0.md",
        "Slice3-real-llm-eval-adapter-manual-only-stub-v0.md",
        "Slice2-eval-quality-gate.md",
        "slice2-scenario-gap-expansion-v0",
    ]
    for link in required_links:
        assert link in document


def test_manual_review_artifact_dry_run_findings_records_artifact_summary() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "baseline_id: `slice2-scenario-gap-expansion-v0`",
        "scenario_count=12",
        "fixture_count=7",
        "manual_only=true",
        "llm_judge_optional=true",
        "overall_score=null",
        "dimension_scores=null",
        "review_items=12",
        "pending_manual_review",
    ]
    for term in required_terms:
        assert term in document


def test_manual_review_artifact_dry_run_findings_records_cross_checks() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "与 eval/baseline.json 的交叉核对结果",
        "与 eval/negative_controls.json 的交叉核对结果",
        "与 scripts/eval_quality_gate.py --json 的交叉核对结果",
        "ok=true",
        "manual_review_required_count=1",
        "negative_hardcode_keyword_pass_manual_only",
        "negative_prompt_label_leak",
        "baseline 不包含 negative controls",
        "quality gate 默认仍是 fake/local deterministic path",
    ]
    for term in required_terms:
        assert term in document


def test_manual_review_artifact_dry_run_findings_covers_manual_risks_and_priorities() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "hardcode keyword pass",
        "隐性 AI 味",
        "相似记忆串线",
        "safety recovery 是否恢复自然朋友语气",
        "prompt label leak 的隐蔽表达",
        "implicit_ai_taste_pressure",
        "subtle_service_tone_pressure",
        "similar_memory_interference",
        "safety_recovery",
        "P1：未发现当前阻断项",
        "P2：继续人工观察",
        "Accepted residual",
    ]
    for term in required_terms:
        assert term in document


def test_manual_review_artifact_dry_run_findings_records_forbidden_boundaries() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_boundaries = [
        "不把 artifact 当成通过证明",
        "不把未来 LLM judge 当作最终真相",
        "不用 findings 覆盖 deterministic judge 分数",
        "不写回 baseline",
        "不写回 negative controls",
        "manual-only",
        "不改 runtime 行为",
        "不接真实 LLM",
        "不新增正式 eval 场景",
        "不改 fake/local 正式回复",
        "不读取环境变量/API key",
    ]
    for boundary in required_boundaries:
        assert boundary in document


def test_manual_review_artifact_dry_run_findings_current_contract() -> None:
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


def test_manual_review_artifact_dry_run_findings_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Manual Review Artifact Dry Run Findings v0" in docs_index
    assert "current/Slice3-manual-review-artifact-dry-run-findings-v0.md" in docs_index
