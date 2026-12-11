"""Manual review artifact writer for the provider preflight dry-run path."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

WRITER_ID = "slice3-real-llm-provider-manual-review-artifact-writer-v0"
ARTIFACT_ID = "slice3-real-llm-provider-manual-review-artifact-v0"
ARTIFACT_FILENAME = "real_llm_provider_manual_review_artifact.json"
DEFAULT_OUTPUT_DIR = "eval/manual_reviews"


def run_artifact_writer(
    *,
    enabled: bool = False,
    provider: str | None = None,
    model: str | None = None,
    output_dir: str = DEFAULT_OUTPUT_DIR,
    write_artifact: bool = False,
    preflight_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if preflight_summary is None:
        from scripts.real_llm_provider_preflight import run_preflight

        preflight_summary = run_preflight(
            enabled=enabled,
            provider=provider,
            model=model,
            output_dir=output_dir,
        )

    artifact = build_artifact_payload(preflight_summary)
    errors = list(preflight_summary.get("errors", []))
    artifact_path: Path | None = None
    artifact_written = False

    if write_artifact and artifact is not None:
        artifact_path = write_artifact_file(artifact, output_dir=output_dir)
        artifact_written = True

    return {
        "writer_id": WRITER_ID,
        "ok": preflight_summary.get("ok") is True and artifact is not None,
        "status": preflight_summary.get("status"),
        "dry_run": not write_artifact,
        "write_artifact": write_artifact,
        "artifact_written": artifact_written,
        "artifact_path": str(artifact_path) if artifact_path is not None else None,
        "artifact": artifact,
        "errors": errors,
        "uses_real_llm": False,
        "reads_api_keys": False,
        "imports_provider_sdk": False,
        "calls_network": False,
        "writes_to_baseline": False,
        "writes_to_negative_controls": False,
        "enters_runtime": False,
        "enters_quality_gate_default_path": False,
    }


def build_artifact_payload(
    preflight_summary: dict[str, Any],
) -> dict[str, Any] | None:
    if preflight_summary.get("ok") is not True:
        return None
    if preflight_summary.get("status") != "not_implemented":
        return None
    if preflight_summary.get("provider") != "fake_provider_stub":
        return None

    return {
        "schema_version": 1,
        "artifact_id": ARTIFACT_ID,
        "manual_only": True,
        "llm_judge_optional": True,
        "preflight_id": preflight_summary.get("preflight_id"),
        "provider": preflight_summary.get("provider"),
        "model": preflight_summary.get("model"),
        "status": preflight_summary.get("status"),
        "dry_run": preflight_summary.get("dry_run"),
        "not_implemented": preflight_summary.get("not_implemented"),
        "provider_branch_enabled": preflight_summary.get(
            "provider_branch_enabled"
        ),
        "source_gate_summary": preflight_summary.get("source_gate_summary"),
        "provider_branch_status": preflight_summary.get("provider_branch_status"),
        "manual_review_status": "pending_manual_review",
        "reviewer_notes": [
            "Manual-only provider preflight artifact.",
            "Not a real provider result and not an automatic score.",
        ],
        "uses_real_llm": False,
        "reads_api_keys": False,
        "imports_provider_sdk": False,
        "calls_network": False,
        "writes_to_baseline": False,
        "writes_to_negative_controls": False,
        "enters_runtime": False,
        "enters_quality_gate_default_path": False,
    }


def write_artifact_file(
    artifact: dict[str, Any],
    *,
    output_dir: str = DEFAULT_OUTPUT_DIR,
) -> Path:
    output_path = Path(output_dir)
    if not output_path.is_absolute():
        output_path = PROJECT_ROOT / output_path
    output_path.mkdir(parents=True, exist_ok=True)
    artifact_path = output_path / ARTIFACT_FILENAME
    artifact_path.write_text(
        json.dumps(artifact, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return artifact_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a manual review artifact from provider preflight output."
    )
    parser.add_argument("--json", action="store_true", help="Print JSON summary.")
    parser.add_argument(
        "--enable-real-llm",
        action="store_true",
        help="Validate explicit provider opt-in without model calls.",
    )
    parser.add_argument("--provider", help="Provider name for explicit opt-in.")
    parser.add_argument("--model", help="Model name for explicit opt-in.")
    parser.add_argument(
        "--output-dir",
        default=DEFAULT_OUTPUT_DIR,
        help="Manual-review output directory.",
    )
    parser.add_argument(
        "--write-artifact",
        action="store_true",
        help="Write the manual review artifact JSON file.",
    )
    args = parser.parse_args(argv)

    summary = run_artifact_writer(
        enabled=args.enable_real_llm,
        provider=args.provider,
        model=args.model,
        output_dir=args.output_dir,
        write_artifact=args.write_artifact,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
