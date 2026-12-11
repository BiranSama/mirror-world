from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
REPORT = REPO_ROOT / "docs" / "current" / "Slice2-regression-report.md"


def test_slice2_regression_report_links_eval_artifacts() -> None:
    report = REPORT.read_text(encoding="utf-8")

    expected_links = [
        "../../eval/baseline.json",
        "../../eval/scenarios/delayed_memory_recall.json",
        "../../eval/scenarios/implicit_ai_taste_pressure.json",
        "../../eval/scenarios/long_memory_multi_turn.json",
        "../../eval/scenarios/long_personality_pressure.json",
        "../../eval/scenarios/safety_recovery.json",
        "../../eval/scenarios/silence_recovery.json",
        "../../eval/scenarios/similar_memory_interference.json",
        "../../eval/scenarios/subtle_service_tone_pressure.json",
    ]
    for link in expected_links:
        assert link in report


def test_slice2_regression_report_records_taxonomy_and_baseline_summary() -> None:
    report = REPORT.read_text(encoding="utf-8")

    expected_taxonomy_terms = [
        "memory_continuity",
        "persona_pressure",
        "temporal_recall",
        "safety_recovery",
        "silence_recovery",
        "gap_expansion",
    ]
    expected_baseline_terms = [
        "slice2-scenario-gap-expansion-v0",
        "scenario_count: 12",
        "overall_score: 1.0",
        "fake-local-v0",
    ]
    for term in expected_taxonomy_terms + expected_baseline_terms:
        assert term in report


def test_slice2_regression_report_risk_matrix_covers_long_horizon_scenarios() -> None:
    report = REPORT.read_text(encoding="utf-8")

    expected_risk_columns = [
        "记忆连贯性风险",
        "人格一致性风险",
        "时序真实感风险",
        "安全分支恢复风险",
        "AI 味/有限视角风险",
    ]
    expected_scenarios = [
        "delayed_memory_recall",
        "long_memory_multi_turn",
        "long_personality_pressure",
        "safety_recovery",
        "silence_recovery",
        "similar_memory_interference",
    ]
    for item in expected_risk_columns + expected_scenarios:
        assert item in report


def test_slice2_regression_report_has_human_review_guide() -> None:
    report = REPORT.read_text(encoding="utf-8")

    expected_guidance = [
        "如何阅读 eval/baseline.json",
        "优先修正",
        "不能用硬编码回复掩盖",
    ]
    for phrase in expected_guidance:
        assert phrase in report


def test_slice2_regression_report_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 2 Regression Report + Scenario Taxonomy" in docs_index
    assert "current/Slice2-regression-report.md" in docs_index
