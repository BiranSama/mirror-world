"""Default-closed real LLM provider branch stub.

This script is an explicit opt-in shell for the future provider branch. It only
accepts a fake provider stub and never calls a real model.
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

BRANCH_ID = "slice3-real-llm-provider-branch-stub-v0"
FAKE_PROVIDER_STUB = "fake_provider_stub"


def build_provider_branch_status(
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
    base_status: dict[str, Any] = {
        "branch_id": BRANCH_ID,
        "enabled": enabled,
        "dry_run": True,
        "not_implemented": True,
        "config_status": config_status,
        "provider_stub": None,
        "uses_real_llm": False,
        "reads_api_keys": False,
        "imports_provider_sdk": False,
        "writes_to_baseline": False,
        "writes_to_negative_controls": False,
        "enters_quality_gate_default_path": False,
        "contracts": {
            "default_closed": enabled is False,
            "config_guard_reused": config_status["config_id"]
            == "slice3-real-llm-opt-in-config-guard-v0",
            "fake_provider_stub_only": True,
            "dry_run_only": True,
            "no_api_key_read": True,
            "no_provider_sdk_import": True,
            "no_real_llm_call": True,
            "no_eval_asset_writes": True,
            "not_in_quality_gate_default_path": True,
        },
    }

    if not enabled:
        return {
            **base_status,
            "ok": True,
            "status": "disabled",
            "errors": [],
        }

    if not config_status["ok"]:
        return {
            **base_status,
            "ok": False,
            "status": "config_invalid",
            "errors": config_status["errors"],
        }

    if config_status["provider"] != FAKE_PROVIDER_STUB:
        return {
            **base_status,
            "ok": False,
            "status": "unsupported_provider_stub",
            "errors": [
                {
                    "code": "unsupported_provider_stub",
                    "message": "provider branch stub only accepts fake_provider_stub",
                }
            ],
        }

    from scripts.real_llm_provider_adapter_contract import (
        FakeProviderStubAdapter,
        ProviderAdapterRequest,
    )

    adapter_result = FakeProviderStubAdapter().generate(
        ProviderAdapterRequest(
            provider=config_status["provider"],
            model=config_status["model"],
        )
    )

    return {
        **base_status,
        "ok": adapter_result.ok,
        "status": adapter_result.status,
        "errors": [dict(error) for error in adapter_result.errors],
        "provider_stub": adapter_result.as_dict(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the default-closed real LLM provider branch stub."
    )
    parser.add_argument("--json", action="store_true", help="Print JSON summary.")
    parser.add_argument(
        "--enable-real-llm",
        action="store_true",
        help="Validate explicit provider-branch opt-in without model calls.",
    )
    parser.add_argument("--provider", help="Provider name for explicit opt-in.")
    parser.add_argument("--model", help="Model name for explicit opt-in.")
    parser.add_argument(
        "--output-dir",
        default="eval/manual_reviews",
        help="Manual-review output directory reserved for future artifacts.",
    )
    args = parser.parse_args(argv)

    status = build_provider_branch_status(
        enabled=args.enable_real_llm,
        provider=args.provider,
        model=args.model,
        output_dir=args.output_dir,
    )
    print(json.dumps(status, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if status["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
