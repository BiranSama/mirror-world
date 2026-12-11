from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
HANDOFF = REPO_ROOT / "docs" / "current" / "Slice2-final-eval-handoff.md"


def test_slice2_final_eval_handoff_records_baseline_and_gate() -> None:
    handoff = HANDOFF.read_text(encoding="utf-8")

    expected_terms = [
        "slice2-scenario-gap-expansion-v0",
        "scenario_count=12",
        ".\\backend\\venv\\Scripts\\python.exe scripts/eval_quality_gate.py --json",
        "slice2-eval-quality-gate-v0",
        "fake-local-v0",
    ]
    for term in expected_terms:
        assert term in handoff


def test_slice2_final_eval_handoff_links_eval_package_assets() -> None:
    handoff = HANDOFF.read_text(encoding="utf-8")

    expected_links = [
        "../../eval/baseline.json",
        "../../eval/scenarios/",
        "../../eval/negative_controls.json",
        "../../scripts/eval_quality_gate.py",
        "Slice2-regression-report.md",
        "Slice2-manual-review-pack.md",
        "Slice2-manual-review-findings-v0.md",
        "Slice2-negative-controls.md",
        "Slice2-eval-quality-gate.md",
    ]
    for link in expected_links:
        assert link in handoff


def test_slice2_final_eval_handoff_covers_capabilities_boundaries_and_risks() -> None:
    handoff = HANDOFF.read_text(encoding="utf-8")

    expected_phrases = [
        "当前 eval 能力",
        "场景 taxonomy",
        "manual review",
        "negative controls 不进入 baseline",
        "gap expansion",
        "已覆盖",
        "残余风险",
        "eval 体系不等于真实产品评审",
        "不替代人工复核",
    ]
    for phrase in expected_phrases:
        assert phrase in handoff


def test_slice2_final_eval_handoff_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 2 Final Eval Handoff" in docs_index
    assert "current/Slice2-final-eval-handoff.md" in docs_index
