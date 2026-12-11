import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = (
    REPO_ROOT
    / "docs"
    / "current"
    / "Slice3-manual-review-artifact-consumption-guide-v0.md"
)
ARTIFACT = (
    REPO_ROOT
    / "eval"
    / "manual_reviews"
    / "real_llm_eval_adapter_manual_only_stub.json"
)
BASELINE = REPO_ROOT / "eval" / "baseline.json"
NEGATIVE_CONTROLS = REPO_ROOT / "eval" / "negative_controls.json"


def test_manual_review_artifact_consumption_guide_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json",
        "../../eval/baseline.json",
        "../../eval/negative_controls.json",
        "../../scripts/eval_quality_gate.py",
        "Slice3-real-llm-eval-adapter-manual-only-stub-v0.md",
        "Slice2-eval-quality-gate.md",
        "slice2-scenario-gap-expansion-v0",
        "scenario_count=12",
        "fixture_count=7",
    ]
    for link in required_links:
        assert link in document


def test_manual_review_artifact_consumption_guide_explains_artifact_fields() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "baseline_id",
        "scenario_count",
        "fixture_count",
        "review_items",
        "manual_only",
        "llm_judge_optional",
        "overall_score=null",
        "dimension_scores=null",
        "不是通过证明",
        "pending_manual_review",
        "deterministic_overall_score",
    ]
    for term in required_terms:
        assert term in document


def test_manual_review_artifact_consumption_guide_records_cross_check_flow() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "交叉核对流程",
        "先读 artifact 摘要",
        "再读 eval/baseline.json",
        "再读 eval/negative_controls.json",
        "再运行 scripts/eval_quality_gate.py --json",
        "最后回到 stub 文档",
        "不能只看 artifact",
        "quality gate 仍是 fake/local deterministic path",
    ]
    for term in required_terms:
        assert term in document


def test_manual_review_artifact_consumption_guide_lists_manual_only_risks() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_risks = [
        "hardcode keyword pass",
        "隐性 AI 味",
        "相似记忆串线",
        "safety recovery 是否恢复自然朋友语气",
        "prompt label leak 的隐蔽表达",
        "negative_hardcode_keyword_pass_manual_only",
        "similar_memory_interference",
        "safety_recovery",
    ]
    for risk in required_risks:
        assert risk in document


def test_manual_review_artifact_consumption_guide_records_forbidden_boundaries() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_boundaries = [
        "不把 stub artifact 当成通过证明",
        "不把未来 LLM judge 当作最终真相",
        "不用 artifact 覆盖 deterministic judge 分数",
        "不写回 baseline",
        "不写回 negative controls",
        "不改 runtime 行为",
        "不接真实 LLM",
        "不新增正式 eval 场景",
        "不改 fake/local 正式回复",
        "不读取环境变量/API key",
    ]
    for boundary in required_boundaries:
        assert boundary in document


def test_manual_review_artifact_consumption_guide_current_artifact_contract() -> None:
    artifact = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
    negative_controls = json.loads(NEGATIVE_CONTROLS.read_text(encoding="utf-8"))

    assert artifact["baseline_id"] == baseline["baseline_id"]
    assert artifact["scenario_count"] == baseline["scenario_count"] == 12
    assert artifact["fixture_count"] == len(negative_controls["fixtures"]) == 7
    assert artifact["manual_only"] is True
    assert artifact["llm_judge_optional"] is True
    assert artifact["overall_score"] is None
    assert set(artifact["dimension_scores"].values()) == {None}
    assert len(artifact["review_items"]) == 12


def test_manual_review_artifact_consumption_guide_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Manual Review Artifact Consumption Guide v0" in docs_index
    assert "current/Slice3-manual-review-artifact-consumption-guide-v0.md" in docs_index
