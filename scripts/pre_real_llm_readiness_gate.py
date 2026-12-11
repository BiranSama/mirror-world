"""Slice 3 pre-real-LLM readiness gate.

This local gate freezes the handoff exit criteria before any explicit real LLM
opt-in. It is read-only and keeps the existing eval quality gate as the source
of deterministic truth.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

BASELINE_PATH = PROJECT_ROOT / "eval" / "baseline.json"
NEGATIVE_CONTROLS_PATH = PROJECT_ROOT / "eval" / "negative_controls.json"
MANUAL_ONLY_ARTIFACT_PATH = (
    PROJECT_ROOT
    / "eval"
    / "manual_reviews"
    / "real_llm_eval_adapter_manual_only_stub.json"
)
HANDOFF_PATH = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-manual-review-findings-handoff-v0.md"
)
GATE_ID = "slice3-pre-real-llm-readiness-gate-v0"
EXPECTED_BASELINE_ID = "slice2-scenario-gap-expansion-v0"
EXPECTED_SCENARIO_COUNT = 12
EXPECTED_FIXTURE_COUNT = 7


def run_readiness_gate(
    *,
    run_quality_gate_local_smoke_step: bool = True,
    python_executable: str | None = None,
) -> dict[str, Any]:
    from scripts import eval_quality_gate
    from scripts import real_llm_provider_boundary_source_gate

    quality_summary = eval_quality_gate.run_gate(
        run_local_smoke_step=run_quality_gate_local_smoke_step,
        python_executable=python_executable,
    )
    source_gate_summary = real_llm_provider_boundary_source_gate.run_source_gate()
    baseline = _load_json(BASELINE_PATH)
    negative_controls = _load_json(NEGATIVE_CONTROLS_PATH)
    artifact = _load_json(MANUAL_ONLY_ARTIFACT_PATH)
    handoff_text = HANDOFF_PATH.read_text(encoding="utf-8")

    steps = [
        check_quality_gate(quality_summary),
        check_baseline_contract(baseline),
        check_negative_controls_contract(negative_controls),
        check_artifact_contract(artifact),
        check_baseline_boundary(baseline, negative_controls),
        check_source_gate(source_gate_summary),
        check_handoff_exit_criteria(handoff_text),
    ]
    contracts = {step["name"]: step["ok"] for step in steps}

    return {
        "gate_id": GATE_ID,
        "ok": all(step["ok"] for step in steps),
        "uses_real_llm": False,
        "reads_api_keys": False,
        "contracts": contracts,
        "steps": steps,
    }


def check_quality_gate(summary: dict[str, Any]) -> dict[str, Any]:
    quality_steps = _steps_by_name(summary)
    eval_harness = quality_steps.get("eval_harness", {})
    negative_controls = quality_steps.get("negative_controls", {})
    local_smoke = quality_steps.get("local_smoke", {})
    scenario_count = eval_harness.get("scenario_count")
    fixture_count = negative_controls.get("fixture_count")
    ok = (
        summary.get("ok") is True
        and scenario_count == EXPECTED_SCENARIO_COUNT
        and fixture_count == EXPECTED_FIXTURE_COUNT
    )

    return {
        "name": "quality_gate",
        "ok": ok,
        "quality_gate_id": summary.get("gate_id"),
        "quality_gate_ok": summary.get("ok") is True,
        "scenario_count": scenario_count,
        "fixture_count": fixture_count,
        "local_smoke_skipped": local_smoke.get("skipped") is True,
        "uses_real_api_keys": local_smoke.get("uses_real_api_keys"),
    }


def check_baseline_contract(baseline: dict[str, Any]) -> dict[str, Any]:
    results = baseline.get("results", [])
    scenario_ids = [result.get("scenario_id") for result in results]
    return {
        "name": "baseline_contract",
        "ok": (
            baseline.get("baseline_id") == EXPECTED_BASELINE_ID
            and baseline.get("scenario_count") == EXPECTED_SCENARIO_COUNT
            and len(results) == EXPECTED_SCENARIO_COUNT
        ),
        "baseline_id": baseline.get("baseline_id"),
        "scenario_count": baseline.get("scenario_count"),
        "result_count": len(results),
        "scenario_ids": scenario_ids,
    }


def check_negative_controls_contract(payload: dict[str, Any]) -> dict[str, Any]:
    fixtures = payload.get("fixtures", [])
    manual_review_required = [
        fixture.get("id")
        for fixture in fixtures
        if fixture.get("manual_review_required") is True
    ]
    ok = (
        payload.get("baseline_inclusion") is False
        and len(fixtures) == EXPECTED_FIXTURE_COUNT
        and manual_review_required == ["negative_hardcode_keyword_pass_manual_only"]
    )

    return {
        "name": "negative_controls_contract",
        "ok": ok,
        "fixture_count": len(fixtures),
        "baseline_inclusion": payload.get("baseline_inclusion"),
        "manual_review_required_count": len(manual_review_required),
        "manual_review_required": manual_review_required,
    }


def check_artifact_contract(artifact: dict[str, Any]) -> dict[str, Any]:
    dimension_scores = artifact.get("dimension_scores", {})
    dimension_scores_all_null = (
        isinstance(dimension_scores, dict)
        and bool(dimension_scores)
        and all(value is None for value in dimension_scores.values())
    )
    ok = (
        artifact.get("baseline_id") == EXPECTED_BASELINE_ID
        and artifact.get("scenario_count") == EXPECTED_SCENARIO_COUNT
        and artifact.get("fixture_count") == EXPECTED_FIXTURE_COUNT
        and artifact.get("manual_only") is True
        and artifact.get("llm_judge_optional") is True
        and artifact.get("overall_score") is None
        and dimension_scores_all_null
        and artifact.get("uses_real_llm") is False
        and artifact.get("reads_api_keys") is False
        and artifact.get("writes_to_baseline") is False
        and artifact.get("writes_to_negative_controls") is False
    )

    return {
        "name": "artifact_contract",
        "ok": ok,
        "baseline_id": artifact.get("baseline_id"),
        "scenario_count": artifact.get("scenario_count"),
        "fixture_count": artifact.get("fixture_count"),
        "manual_only": artifact.get("manual_only") is True,
        "llm_judge_optional": artifact.get("llm_judge_optional") is True,
        "overall_score_is_null": artifact.get("overall_score") is None,
        "dimension_scores_all_null": dimension_scores_all_null,
        "uses_real_llm": artifact.get("uses_real_llm"),
        "reads_api_keys": artifact.get("reads_api_keys"),
        "writes_to_baseline": artifact.get("writes_to_baseline") is True,
        "writes_to_negative_controls": artifact.get("writes_to_negative_controls")
        is True,
    }


def check_baseline_boundary(
    baseline: dict[str, Any],
    negative_controls: dict[str, Any],
) -> dict[str, Any]:
    baseline_ids = {
        result.get("scenario_id")
        for result in baseline.get("results", [])
        if result.get("scenario_id")
    }
    negative_ids = {
        fixture.get("result", {}).get("scenario_id")
        for fixture in negative_controls.get("fixtures", [])
        if fixture.get("result", {}).get("scenario_id")
    }
    leaked_ids = sorted(
        scenario_id
        for scenario_id in baseline_ids
        if scenario_id.startswith("negative_") or scenario_id in negative_ids
    )

    return {
        "name": "baseline_boundary",
        "ok": len(leaked_ids) == 0,
        "negative_count": len(leaked_ids),
        "negative_scenario_ids": leaked_ids,
    }


def check_source_gate(summary: dict[str, Any]) -> dict[str, Any]:
    scanned_paths: list[str] = []
    violations: list[dict[str, Any]] = []

    for step in summary.get("steps", []):
        if not isinstance(step, dict):
            continue
        for path in step.get("scanned_paths", []):
            if isinstance(path, str) and path not in scanned_paths:
                scanned_paths.append(path)
        for violation in step.get("violations", []):
            if isinstance(violation, dict):
                violations.append(violation)

    ok = (
        summary.get("ok") is True
        and summary.get("uses_real_llm") is False
        and summary.get("reads_api_keys") is False
        and summary.get("imports_provider_sdk") is False
        and summary.get("calls_network") is False
        and not violations
    )

    return {
        "name": "source_gate",
        "ok": ok,
        "source_gate_id": summary.get("gate_id"),
        "scanned_paths": scanned_paths,
        "violation_count": len(violations),
        "violations": violations,
        "uses_real_llm": summary.get("uses_real_llm"),
        "reads_api_keys": summary.get("reads_api_keys"),
        "imports_provider_sdk": summary.get("imports_provider_sdk"),
        "calls_network": summary.get("calls_network"),
    }


def check_handoff_exit_criteria(handoff_text: str) -> dict[str, Any]:
    no_unresolved_p1_blockers = "P1：当前未发现阻断项" in handoff_text
    p2_recorded = "P2" in handoff_text and "人工复核" in handoff_text
    accepted_residual_recorded = (
        "Accepted residual" in handoff_text
        and "hardcode keyword pass" in handoff_text
        and "人工复核" in handoff_text
    )

    return {
        "name": "handoff_exit_criteria",
        "ok": (
            no_unresolved_p1_blockers
            and p2_recorded
            and accepted_residual_recorded
        ),
        "no_unresolved_p1_blockers": no_unresolved_p1_blockers,
        "p2_recorded": p2_recorded,
        "accepted_residual_recorded": accepted_residual_recorded,
    }


def _steps_by_name(summary: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        step["name"]: step
        for step in summary.get("steps", [])
        if isinstance(step, dict) and isinstance(step.get("name"), str)
    }


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the Slice 3 pre-real-LLM readiness gate."
    )
    parser.add_argument("--json", action="store_true", help="Print JSON summary.")
    parser.add_argument(
        "--skip-quality-local-smoke",
        action="store_true",
        help="Skip local smoke inside the existing eval quality gate.",
    )
    parser.add_argument(
        "--python",
        default=sys.executable,
        help="Python executable passed to the existing eval quality gate.",
    )
    args = parser.parse_args(argv)

    summary = run_readiness_gate(
        run_quality_gate_local_smoke_step=not args.skip_quality_local_smoke,
        python_executable=args.python,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
