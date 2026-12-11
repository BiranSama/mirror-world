"""Explicit real LLM provider preflight CLI.

The preflight is a local dry-run aggregator for future provider work. It keeps
provider execution outside runtime and outside the default eval quality gate.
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

PREFLIGHT_ID = "slice3-real-llm-provider-preflight-v0"
DEFAULT_OUTPUT_DIR = "eval/manual_reviews"


def run_preflight(
    *,
    enabled: bool = False,
    provider: str | None = None,
    model: str | None = None,
    output_dir: str = DEFAULT_OUTPUT_DIR,
    write_artifact: bool = False,
) -> dict[str, Any]:
    from scripts.real_llm_opt_in_config import build_config_status
    from scripts.real_llm_provider_boundary_source_gate import run_source_gate
    from scripts.real_llm_provider_branch_stub import (
        FAKE_PROVIDER_STUB,
        build_provider_branch_status,
    )

    config_status = build_config_status(
        enabled=enabled,
        provider=provider,
        model=model,
        output_dir=output_dir,
    )
    source_gate_summary = run_source_gate()
    provider_branch_status = build_provider_branch_status(
        enabled=enabled,
        provider=provider,
        model=model,
        output_dir=output_dir,
    )

    config_step = _build_config_step(config_status)
    source_step = _build_source_gate_step(source_gate_summary)
    provider_step = _build_provider_branch_step(provider_branch_status)
    steps = [config_step, source_step, provider_step]

    status = _preflight_status(
        source_step=source_step,
        provider_branch_status=provider_branch_status,
    )
    errors = _collect_errors(
        config_status=config_status,
        source_step=source_step,
        provider_branch_status=provider_branch_status,
    )
    ok = (
        config_step["ok"] is True
        and source_step["ok"] is True
        and provider_step["ok"] is True
    )

    summary: dict[str, Any] = {
        "preflight_id": PREFLIGHT_ID,
        "ok": ok,
        "enabled": enabled,
        "status": status,
        "dry_run": True,
        "not_implemented": provider_branch_status.get("not_implemented") is True,
        "provider_branch_enabled": provider_branch_status.get("provider_stub")
        is not None,
        "provider": config_status.get("provider"),
        "model": config_status.get("model"),
        "output_dir": config_status.get("output_dir"),
        "uses_real_llm": False,
        "reads_api_keys": False,
        "imports_provider_sdk": False,
        "calls_network": False,
        "writes_to_baseline": False,
        "writes_to_negative_controls": False,
        "enters_runtime": False,
        "enters_quality_gate_default_path": False,
        "contracts": {
            "config_guard": config_step["ok"],
            "source_gate": source_step["ok"],
            "provider_branch_stub": provider_step["ok"],
            "default_disabled": enabled is False,
            "fake_provider_stub_only": (
                provider_branch_status.get("provider_stub") is None
                or config_status.get("provider") == FAKE_PROVIDER_STUB
            ),
            "dry_run_only": True,
            "no_api_key_read": True,
            "no_provider_sdk_import": True,
            "no_real_llm_call": True,
            "no_network_call": True,
            "no_eval_asset_writes": True,
            "not_in_runtime_default_path": True,
            "not_in_quality_gate_default_path": True,
        },
        "errors": errors,
        "steps": steps,
        "config_status": config_status,
        "source_gate_summary": source_gate_summary,
        "provider_branch_status": provider_branch_status,
    }
    if write_artifact:
        from scripts.real_llm_provider_artifact_writer import run_artifact_writer

        artifact_status = run_artifact_writer(
            output_dir=output_dir,
            write_artifact=True,
            preflight_summary=summary,
        )
        summary["manual_review_artifact"] = artifact_status
        summary["ok"] = summary["ok"] is True and artifact_status["ok"] is True
        summary["contracts"]["manual_review_artifact_writer"] = artifact_status[
            "ok"
        ]
    return summary


def _build_config_step(config_status: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": "config_guard",
        "ok": config_status.get("ok") is True,
        "config_id": config_status.get("config_id"),
        "enabled": config_status.get("enabled"),
        "provider": config_status.get("provider"),
        "model": config_status.get("model"),
        "errors": config_status.get("errors", []),
    }


def _build_source_gate_step(summary: dict[str, Any]) -> dict[str, Any]:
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

    return {
        "name": "source_gate",
        "ok": summary.get("ok") is True and not violations,
        "source_gate_id": summary.get("gate_id"),
        "scanned_paths": scanned_paths,
        "violation_count": len(violations),
        "violations": violations,
        "uses_real_llm": summary.get("uses_real_llm"),
        "reads_api_keys": summary.get("reads_api_keys"),
        "imports_provider_sdk": summary.get("imports_provider_sdk"),
        "calls_network": summary.get("calls_network"),
    }


def _build_provider_branch_step(status: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": "provider_branch_stub",
        "ok": status.get("ok") is True,
        "branch_id": status.get("branch_id"),
        "enabled": status.get("enabled"),
        "status": status.get("status"),
        "provider_stub": status.get("provider_stub"),
        "errors": status.get("errors", []),
    }


def _preflight_status(
    *,
    source_step: dict[str, Any],
    provider_branch_status: dict[str, Any],
) -> str:
    if source_step["ok"] is not True:
        return "source_gate_violation"
    provider_status = provider_branch_status.get("status")
    if isinstance(provider_status, str):
        return provider_status
    return "unknown"


def _collect_errors(
    *,
    config_status: dict[str, Any],
    source_step: dict[str, Any],
    provider_branch_status: dict[str, Any],
) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if config_status.get("ok") is not True:
        errors.extend(config_status.get("errors", []))
    elif provider_branch_status.get("ok") is not True:
        errors.extend(provider_branch_status.get("errors", []))
    if source_step["ok"] is not True:
        errors.append(
            {
                "code": "source_gate_violation",
                "message": "provider boundary source gate failed",
                "violations": source_step["violations"],
            }
        )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the Slice 3 real LLM provider preflight."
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
        help="Manual-review output directory reserved for future artifacts.",
    )
    parser.add_argument(
        "--write-artifact",
        action="store_true",
        help="Write the explicit manual review artifact JSON file.",
    )
    args = parser.parse_args(argv)

    summary = run_preflight(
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
