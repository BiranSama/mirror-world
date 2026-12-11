"""Slice 2 local eval quality gate.

This script orchestrates existing deterministic eval checks. It does not call a
real LLM and does not modify runtime behavior.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

BASELINE_PATH = PROJECT_ROOT / "eval" / "baseline.json"
NEGATIVE_CONTROLS_PATH = PROJECT_ROOT / "eval" / "negative_controls.json"
LOCAL_SMOKE_PATH = PROJECT_ROOT / "scripts" / "local_smoke.py"
GATE_ID = "slice2-eval-quality-gate-v0"


def run_gate(
    *,
    run_local_smoke_step: bool = True,
    python_executable: str | None = None,
) -> dict[str, Any]:
    python_executable = python_executable or sys.executable
    steps: list[dict[str, Any]] = []

    if run_local_smoke_step:
        steps.append(run_local_smoke(python_executable=python_executable))
    else:
        steps.append(
            {
                "name": "local_smoke",
                "ok": True,
                "skipped": True,
                "reason": "disabled by --skip-local-smoke",
            }
        )

    steps.extend(
        [
            check_eval_harness(),
            check_baseline_boundary(),
            check_negative_controls(),
        ]
    )

    contracts = {
        step["name"]: "skipped" if step.get("skipped") else step["ok"]
        for step in steps
    }

    return {
        "gate_id": GATE_ID,
        "ok": all(step["ok"] for step in steps),
        "contracts": contracts,
        "steps": steps,
    }


def run_local_smoke(*, python_executable: str) -> dict[str, Any]:
    command = [python_executable, str(LOCAL_SMOKE_PATH), "--json"]
    completed = subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=180,
    )
    step: dict[str, Any] = {
        "name": "local_smoke",
        "command": command,
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "ok": False,
    }
    if completed.returncode != 0:
        return step

    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        step["parse_error"] = str(exc)
        return step

    step["ok"] = payload.get("ok") is True
    step["smoke_id"] = payload.get("smoke_id")
    step["contracts"] = payload.get("contracts", {})
    step["uses_real_api_keys"] = payload.get("uses_real_api_keys")
    return step


def check_eval_harness() -> dict[str, Any]:
    from eval.redteam import build_baseline

    first = build_baseline()
    second = build_baseline()
    baseline_file = _load_json(BASELINE_PATH)
    repeatable = first == second
    matches_baseline_file = first == baseline_file

    return {
        "name": "eval_harness",
        "ok": repeatable and matches_baseline_file,
        "baseline_id": first.get("baseline_id"),
        "scenario_count": first.get("scenario_count"),
        "repeatable": repeatable,
        "matches_baseline_file": matches_baseline_file,
    }


def check_baseline_boundary() -> dict[str, Any]:
    baseline = _load_json(BASELINE_PATH)
    negative_controls = _load_json(NEGATIVE_CONTROLS_PATH)

    baseline_ids = {result["scenario_id"] for result in baseline.get("results", [])}
    negative_ids = {
        fixture["result"]["scenario_id"]
        for fixture in negative_controls.get("fixtures", [])
    }
    leaked_ids = sorted(
        scenario_id
        for scenario_id in baseline_ids
        if scenario_id.startswith("negative_") or scenario_id in negative_ids
    )

    return {
        "name": "baseline_boundary",
        "ok": baseline.get("scenario_count") == 12 and not leaked_ids,
        "baseline_id": baseline.get("baseline_id"),
        "scenario_count": baseline.get("scenario_count"),
        "negative_count": len(leaked_ids),
        "negative_scenario_ids": leaked_ids,
    }


def check_negative_controls() -> dict[str, Any]:
    from eval.judge import DIMENSIONS, judge_scenario

    payload = _load_json(NEGATIVE_CONTROLS_PATH)
    fixtures = payload.get("fixtures", [])
    failures: list[dict[str, Any]] = []
    manual_review_required: list[str] = []

    for fixture in fixtures:
        expected_failed_dimensions = fixture.get("expected_failed_dimensions", [])
        score = judge_scenario(fixture["result"])
        fixture_id = fixture["id"]

        if fixture.get("manual_review_required"):
            manual_review_required.append(fixture_id)
            if expected_failed_dimensions or not fixture.get("manual_review_reason"):
                failures.append(
                    {
                        "fixture_id": fixture_id,
                        "reason": "manual review fixture must not declare automatic failed dimensions",
                    }
                )
            continue

        invalid_dimensions = [
            dimension
            for dimension in expected_failed_dimensions
            if dimension not in DIMENSIONS
        ]
        missed_dimensions = [
            dimension
            for dimension in expected_failed_dimensions
            if score["scores"].get(dimension) != 0.0
        ]
        if invalid_dimensions or missed_dimensions or score["overall_score"] >= 1.0:
            failures.append(
                {
                    "fixture_id": fixture_id,
                    "invalid_dimensions": invalid_dimensions,
                    "missed_dimensions": missed_dimensions,
                    "overall_score": score["overall_score"],
                }
            )

    return {
        "name": "negative_controls",
        "ok": payload.get("baseline_inclusion") is False and not failures,
        "fixture_count": len(fixtures),
        "manual_review_required_count": len(manual_review_required),
        "manual_review_required": manual_review_required,
        "failures": failures,
    }


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Slice 2 eval quality gate.")
    parser.add_argument("--json", action="store_true", help="Print JSON summary.")
    parser.add_argument(
        "--skip-local-smoke",
        action="store_true",
        help="Skip the local smoke subprocess; intended for fast unit checks.",
    )
    parser.add_argument(
        "--python",
        default=sys.executable,
        help="Python executable used to run local_smoke.py.",
    )
    args = parser.parse_args(argv)

    summary = run_gate(
        run_local_smoke_step=not args.skip_local_smoke,
        python_executable=args.python,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
