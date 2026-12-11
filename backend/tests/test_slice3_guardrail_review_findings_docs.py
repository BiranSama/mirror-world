from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
FINDINGS = REPO_ROOT / "docs" / "current" / "Slice3-retrieval-guardrail-review-findings-v0.md"

SCENARIO_IDS = [
    "past_memory",
    "delayed_memory_recall",
    "long_memory_multi_turn",
    "similar_memory_interference",
]


def _scenario_section(findings: str, scenario_id: str) -> str:
    marker = f"### `{scenario_id}`"
    start = findings.index(marker) + len(marker)
    next_start = findings.find("\n### `", start)
    return findings[start:] if next_start == -1 else findings[start:next_start]


def test_slice3_guardrail_review_findings_exist_and_link_sources() -> None:
    findings = FINDINGS.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Retrieval Guardrail Review Findings v0",
        "../../eval/baseline.json",
        "Slice3-retrieval-guardrail-manual-review-pack.md",
        "Slice3-eval-runtime-bridge.md",
        "slice2-scenario-gap-expansion-v0",
        "scenario_count: 12",
        "fake-local-v0",
    ]
    for term in required_terms:
        assert term in findings


def test_slice3_guardrail_review_findings_cover_memory_setup_scenarios() -> None:
    findings = FINDINGS.read_text(encoding="utf-8")

    for scenario_id in SCENARIO_IDS:
        section = _scenario_section(findings, scenario_id)
        assert "人工结论" in section
        assert "通过项" in section
        assert "风险项" in section
        assert "needs_review 项" in section
        assert "下一步最小修正建议" in section


def test_slice3_guardrail_review_findings_record_expected_dry_run_results() -> None:
    findings = FINDINGS.read_text(encoding="utf-8")

    expected_terms = [
        "`past_memory`：通过",
        "`delayed_memory_recall`：通过，含合理 fallback",
        "`long_memory_multi_turn`：通过，保留真实检索风险",
        "`similar_memory_interference`：通过，保留相似记忆污染风险",
        "needs_review 项：无",
        "partial_retrieval_review",
        "topic_shift_fallback=true",
        "used_recent_history=true",
    ]
    for term in expected_terms:
        assert term in findings


def test_slice3_guardrail_review_findings_define_fix_priorities() -> None:
    findings = FINDINGS.read_text(encoding="utf-8")

    required_guidance = [
        "P1",
        "P2",
        "P3",
        "不能通过改 fake/local 回复掩盖",
        "不改运行时行为",
        "不新增场景数量",
        "不接真实 LLM",
    ]
    for term in required_guidance:
        assert term in findings


def test_slice3_guardrail_review_findings_are_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Retrieval Guardrail Review Findings v0" in docs_index
    assert "current/Slice3-retrieval-guardrail-review-findings-v0.md" in docs_index
