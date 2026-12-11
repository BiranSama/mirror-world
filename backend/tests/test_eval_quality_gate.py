import json
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts import eval_quality_gate


DOC = PROJECT_ROOT / "docs" / "current" / "Slice2-eval-quality-gate.md"


def test_quality_gate_checks_baseline_boundary() -> None:
    step = eval_quality_gate.check_baseline_boundary()

    assert step["name"] == "baseline_boundary"
    assert step["ok"] is True
    assert step["scenario_count"] == 12
    assert step["negative_count"] == 0
    assert step["baseline_id"] == "slice2-scenario-gap-expansion-v0"


def test_quality_gate_checks_eval_harness_repeatability() -> None:
    step = eval_quality_gate.check_eval_harness()

    assert step["name"] == "eval_harness"
    assert step["ok"] is True
    assert step["repeatable"] is True
    assert step["matches_baseline_file"] is True


def test_quality_gate_checks_negative_controls() -> None:
    step = eval_quality_gate.check_negative_controls()

    assert step["name"] == "negative_controls"
    assert step["ok"] is True
    assert step["fixture_count"] >= 6
    assert step["manual_review_required_count"] == 1
    assert "negative_hardcode_keyword_pass_manual_only" in step["manual_review_required"]


def test_quality_gate_cli_outputs_json_summary_without_local_smoke() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            str(PROJECT_ROOT / "scripts" / "eval_quality_gate.py"),
            "--json",
            "--skip-local-smoke",
        ],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    summary = json.loads(completed.stdout)

    assert summary["gate_id"] == "slice2-eval-quality-gate-v0"
    assert summary["ok"] is True
    assert summary["contracts"]["local_smoke"] == "skipped"
    assert summary["contracts"]["eval_harness"] is True
    assert summary["contracts"]["baseline_boundary"] is True
    assert summary["contracts"]["negative_controls"] is True
    assert {step["name"] for step in summary["steps"]} == {
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
    }


def test_quality_gate_doc_explains_command_output_and_boundaries() -> None:
    doc = DOC.read_text(encoding="utf-8")

    expected_phrases = [
        "scripts/eval_quality_gate.py --json",
        "gate_id",
        "contracts",
        "steps",
        "ok",
        "baseline_boundary",
        "negative_controls",
        "不是真实产品评审",
        "不替代人工复核",
        "失败处理顺序",
    ]
    for phrase in expected_phrases:
        assert phrase in doc


def test_quality_gate_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 2 Eval Quality Gate" in docs_index
    assert "current/Slice2-eval-quality-gate.md" in docs_index
