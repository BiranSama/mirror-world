"""Default-closed real LLM opt-in configuration guard."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_ID = "slice3-real-llm-opt-in-config-guard-v0"
DEFAULT_OUTPUT_DIR = "eval/manual_reviews"
DETERMINISTIC_DEFAULT_PATH = "fake-local-v0"


def build_config_status(
    *,
    enabled: bool = False,
    provider: str | None = None,
    model: str | None = None,
    output_dir: str = DEFAULT_OUTPUT_DIR,
) -> dict[str, Any]:
    provider_value = _normalize_optional(provider)
    model_value = _normalize_optional(model)
    output_dir_value = output_dir.strip() if output_dir else DEFAULT_OUTPUT_DIR
    errors = _validate_explicit_opt_in(
        enabled=enabled,
        provider=provider_value,
        model=model_value,
    )
    explicit_requirements_ok = not errors

    contracts = {
        "default_closed": enabled is False,
        "no_api_key_read": True,
        "no_env_read": True,
        "no_provider_sdk_import": True,
        "no_real_llm_call": True,
        "not_in_quality_gate_default_path": True,
        "explicit_opt_in_requirements": explicit_requirements_ok,
    }

    return {
        "config_id": CONFIG_ID,
        "ok": explicit_requirements_ok,
        "enabled": enabled,
        "provider": provider_value,
        "model": model_value,
        "output_dir": output_dir_value,
        "deterministic_default_path": DETERMINISTIC_DEFAULT_PATH,
        "uses_real_llm": False,
        "reads_api_keys": False,
        "reads_env": False,
        "imports_provider_sdk": False,
        "enters_quality_gate_default_path": False,
        "contracts": contracts,
        "errors": errors,
    }


def _validate_explicit_opt_in(
    *,
    enabled: bool,
    provider: str | None,
    model: str | None,
) -> list[dict[str, str]]:
    if not enabled:
        return []

    errors: list[dict[str, str]] = []
    if provider is None:
        errors.append(
            {
                "code": "missing_provider",
                "message": "explicit opt-in requires a provider name",
            }
        )
    if model is None:
        errors.append(
            {
                "code": "missing_model",
                "message": "explicit opt-in requires a model name",
            }
        )
    return errors


def _normalize_optional(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    return normalized or None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Resolve the default-closed real LLM opt-in config guard."
    )
    parser.add_argument("--json", action="store_true", help="Print JSON summary.")
    parser.add_argument(
        "--enable-real-llm",
        action="store_true",
        help="Request explicit real LLM opt-in config validation.",
    )
    parser.add_argument("--provider", help="Provider name for explicit opt-in.")
    parser.add_argument("--model", help="Model name for explicit opt-in.")
    parser.add_argument(
        "--output-dir",
        default=DEFAULT_OUTPUT_DIR,
        help="Manual-review output directory for future opt-in artifacts.",
    )
    args = parser.parse_args(argv)

    status = build_config_status(
        enabled=args.enable_real_llm,
        provider=args.provider,
        model=args.model,
        output_dir=args.output_dir,
    )
    print(json.dumps(status, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if status["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
