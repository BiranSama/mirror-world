import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-real-llm-readiness-final-evidence-handoff-v0.md"
)


def test_final_evidence_handoff_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "Slice3-pre-real-llm-readiness-gate-v0.md",
        "Slice3-real-llm-provider-boundary-source-gate-v0.md",
        "../../scripts/pre_real_llm_readiness_gate.py",
        "../../scripts/real_llm_provider_boundary_source_gate.py",
        "../../scripts/eval_quality_gate.py",
        "../../scripts/real_llm_provider_branch_stub.py",
        "../../scripts/real_llm_provider_adapter_contract.py",
    ]
    for link in required_links:
        assert link in document


def test_final_evidence_handoff_records_readiness_source_gate_evidence() -> None:
    from scripts.pre_real_llm_readiness_gate import run_readiness_gate

    summary = run_readiness_gate(run_quality_gate_local_smoke_step=False)
    document = DOC.read_text(encoding="utf-8")

    assert summary["ok"] is True
    assert summary["contracts"]["source_gate"] is True

    required_terms = [
        "readiness gate",
        "ok=true",
        "source_gate",
        "gate_id=slice3-real-llm-provider-boundary-source-gate-v0",
        "scanned_paths",
        "violations=0",
        "violation_count=0",
        "uses_real_llm=false",
        "reads_api_keys=false",
        "imports_provider_sdk=false",
        "calls_network=false",
    ]
    for term in required_terms:
        assert term in document


def test_final_evidence_handoff_records_eval_quality_gate_default_isolation() -> None:
    from scripts import eval_quality_gate

    summary = eval_quality_gate.run_gate(run_local_smoke_step=False)
    step_names = [step["name"] for step in summary["steps"]]
    document = DOC.read_text(encoding="utf-8")

    assert step_names == [
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
    ]

    required_terms = [
        "eval_quality_gate default steps unchanged",
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
        "does not include source_gate",
        "does not include provider branch stub",
        "does not include provider adapter contract",
    ]
    for term in required_terms:
        assert term in document


def test_final_evidence_handoff_records_next_stage_provider_prerequisites() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "next-stage real provider prerequisites",
        "default disabled",
        "explicit opt-in",
        "delayed import",
        "API key read only inside complete opt-in branch",
        "failure fallback",
        "manual review artifact",
        "must not write baseline or negative controls",
        "must not enter runtime by default",
        "must not enter eval_quality_gate default path",
    ]
    for term in required_terms:
        assert term in document


def test_final_evidence_handoff_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Real LLM Readiness Final Evidence Handoff v0" in docs_index
    assert (
        "current/Slice3-real-llm-readiness-final-evidence-handoff-v0.md"
        in docs_index
    )
