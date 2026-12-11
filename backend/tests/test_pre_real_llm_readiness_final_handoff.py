import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

FINAL_HANDOFF = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-pre-real-llm-readiness-final-handoff-v0.md"
)


def test_final_handoff_doc_exists_and_links_sources() -> None:
    document = FINAL_HANDOFF.read_text(encoding="utf-8")

    required_links = [
        "../../scripts/pre_real_llm_readiness_gate.py",
        "../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json",
        "Slice3-manual-review-findings-handoff-v0.md",
        "../../eval/baseline.json",
        "../../eval/negative_controls.json",
        "../../scripts/eval_quality_gate.py",
    ]
    for link in required_links:
        assert link in document


def test_final_handoff_summarizes_readiness_gate_contract() -> None:
    from scripts.pre_real_llm_readiness_gate import run_readiness_gate

    summary = run_readiness_gate(run_quality_gate_local_smoke_step=False)
    document = FINAL_HANDOFF.read_text(encoding="utf-8")

    assert summary["ok"] is True
    required_terms = [
        "gate_id=slice3-pre-real-llm-readiness-gate-v0",
        "ok=true",
        "contracts",
        "steps",
        "uses_real_llm=false",
        "reads_api_keys=false",
        "quality_gate",
        "baseline_contract",
        "negative_controls_contract",
        "artifact_contract",
        "baseline_boundary",
        "handoff_exit_criteria",
    ]
    for term in required_terms:
        assert term in document


def test_final_handoff_keeps_manual_only_and_no_real_llm_boundaries() -> None:
    document = FINAL_HANDOFF.read_text(encoding="utf-8")

    required_terms = [
        "manual_only=true",
        "llm_judge_optional=true",
        "overall_score=null",
        "dimension_scores=null",
        "显式 opt-in 前仍禁止默认接入",
        "不接真实 LLM",
        "不读 API key",
        "不改 runtime",
        "不新增正式场景",
        "不改 fake/local 正式回复",
    ]
    for term in required_terms:
        assert term in document


def test_final_handoff_records_p1_p2_and_accepted_residual_status() -> None:
    document = FINAL_HANDOFF.read_text(encoding="utf-8")

    required_terms = [
        "P1",
        "当前未发现阻断项",
        "P2",
        "隐性 AI 味",
        "相似记忆串线",
        "safety recovery",
        "Accepted residual",
        "hardcode keyword pass",
        "人工复核",
    ]
    for term in required_terms:
        assert term in document


def test_final_handoff_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Pre-Real-LLM Readiness Final Handoff v0" in docs_index
    assert "current/Slice3-pre-real-llm-readiness-final-handoff-v0.md" in docs_index
