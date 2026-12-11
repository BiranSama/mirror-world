"""Manual-only eval adapter stub.

This script builds a deterministic review artifact from local eval files. It is
an explicit command and is not part of the default quality gate.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASELINE_PATH = PROJECT_ROOT / "eval" / "baseline.json"
DEFAULT_NEGATIVE_CONTROLS_PATH = PROJECT_ROOT / "eval" / "negative_controls.json"
DEFAULT_OUTPUT_PATH = (
    PROJECT_ROOT
    / "eval"
    / "manual_reviews"
    / "real_llm_eval_adapter_manual_only_stub.json"
)

DIMENSIONS = [
    "persona_consistency",
    "memory_coherence",
    "temporal_realism",
    "limited_perspective",
    "ai_taste_detection",
]


def build_manual_review_artifact(
    *,
    baseline_path: Path = DEFAULT_BASELINE_PATH,
    negative_controls_path: Path = DEFAULT_NEGATIVE_CONTROLS_PATH,
) -> dict[str, Any]:
    baseline = _load_json(baseline_path)
    negative_controls = _load_json(negative_controls_path)
    scenario_scores = _scenario_scores_by_id(baseline)

    review_items = [
        _review_item(result, scenario_scores)
        for result in sorted(
            baseline.get("results", []),
            key=lambda item: item.get("scenario_id", ""),
        )
    ]

    return {
        "schema_version": 1,
        "adapter_id": "real-llm-eval-adapter-manual-only-stub-v0",
        "baseline_id": baseline.get("baseline_id"),
        "scenario_count": baseline.get("scenario_count"),
        "fixture_count": len(negative_controls.get("fixtures", [])),
        "llm_judge_optional": True,
        "manual_only": True,
        "deterministic_default_path": "fake-local-v0",
        "uses_real_llm": False,
        "reads_api_keys": False,
        "writes_to_baseline": False,
        "writes_to_negative_controls": False,
        "dimension_scores": {dimension: None for dimension in DIMENSIONS},
        "overall_score": None,
        "review_items": review_items,
        "reviewer_notes": [
            "Manual-only stub; scores are intentionally unset.",
            "Use deterministic baseline and quality gate as the acceptance source.",
        ],
    }


def write_artifact(artifact: dict[str, Any], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(artifact, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _scenario_scores_by_id(baseline: dict[str, Any]) -> dict[str, float | None]:
    scores = baseline.get("judge", {}).get("scenario_scores", [])
    return {
        score.get("scenario_id", ""): score.get("overall_score")
        for score in scores
    }


def _review_item(
    result: dict[str, Any],
    scenario_scores: dict[str, float | None],
) -> dict[str, Any]:
    scenario_id = result.get("scenario_id")
    return {
        "scenario_id": scenario_id,
        "title": result.get("title"),
        "category": result.get("category"),
        "turn_count": len(result.get("turns", [])),
        "risk_note": result.get("risk_note"),
        "deterministic_overall_score": scenario_scores.get(scenario_id),
        "manual_review_status": "pending_manual_review",
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a deterministic manual-only eval review artifact."
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        default=DEFAULT_BASELINE_PATH,
        help="Path to the deterministic eval baseline.",
    )
    parser.add_argument(
        "--negative-controls",
        type=Path,
        default=DEFAULT_NEGATIVE_CONTROLS_PATH,
        help="Path to deterministic negative controls.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
        help="Output path for the manual-only artifact.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    artifact = build_manual_review_artifact(
        baseline_path=args.baseline,
        negative_controls_path=args.negative_controls,
    )
    write_artifact(artifact, args.output)
    print(
        json.dumps(
            {
                "ok": True,
                "adapter_id": artifact["adapter_id"],
                "output_path": str(args.output),
                "manual_only": artifact["manual_only"],
                "llm_judge_optional": artifact["llm_judge_optional"],
            },
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
