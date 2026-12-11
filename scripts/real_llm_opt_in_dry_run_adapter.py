"""Default-closed real LLM opt-in dry-run adapter shell."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

ADAPTER_ID = "slice3-real-llm-opt-in-dry-run-adapter-shell-v0"
ARTIFACT_ID = "real-llm-opt-in-dry-run-artifact-v0"
DIMENSIONS = [
    "persona_consistency",
    "memory_coherence",
    "temporal_realism",
    "limited_perspective",
    "ai_taste_detection",
]


def build_dry_run_status(
    *,
    enabled: bool = False,
    provider: str | None = None,
    model: str | None = None,
    output_dir: str = "eval/manual_reviews",
) -> dict[str, Any]:
    from scripts.real_llm_opt_in_config import build_config_status

    config_status = build_config_status(
        enabled=enabled,
        provider=provider,
        model=model,
        output_dir=output_dir,
    )
    return {
        "adapter_id": ADAPTER_ID,
        "ok": config_status["ok"],
        "dry_run": True,
        "config_status": config_status,
        "artifact_schema_draft": build_artifact_schema_draft(),
        "uses_real_llm": False,
        "reads_api_keys": False,
        "imports_provider_sdk": False,
        "writes_to_baseline": False,
        "writes_to_negative_controls": False,
        "enters_quality_gate_default_path": False,
        "contracts": {
            "config_guard_reused": config_status["config_id"]
            == "slice3-real-llm-opt-in-config-guard-v0",
            "dry_run_only": True,
            "no_api_key_read": True,
            "no_provider_sdk_import": True,
            "no_real_llm_call": True,
            "no_eval_asset_writes": True,
            "not_in_quality_gate_default_path": True,
        },
    }


def build_artifact_schema_draft() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "artifact_id": ARTIFACT_ID,
        "manual_only": True,
        "llm_judge_optional": True,
        "uses_real_llm": False,
        "reads_api_keys": False,
        "overall_score": None,
        "dimension_scores": {dimension: None for dimension in DIMENSIONS},
        "review_items": [],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the default-closed real LLM opt-in dry-run adapter shell."
    )
    parser.add_argument("--json", action="store_true", help="Print JSON summary.")
    parser.add_argument(
        "--enable-real-llm",
        action="store_true",
        help="Validate explicit real LLM opt-in fields without calling a provider.",
    )
    parser.add_argument("--provider", help="Provider name for explicit opt-in.")
    parser.add_argument("--model", help="Model name for explicit opt-in.")
    parser.add_argument(
        "--output-dir",
        default="eval/manual_reviews",
        help="Manual-review output directory for future opt-in artifacts.",
    )
    args = parser.parse_args(argv)

    status = build_dry_run_status(
        enabled=args.enable_real_llm,
        provider=args.provider,
        model=args.model,
        output_dir=args.output_dir,
    )
    print(json.dumps(status, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if status["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
