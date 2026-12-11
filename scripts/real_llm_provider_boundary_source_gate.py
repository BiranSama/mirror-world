"""Read-only source gate for the real LLM provider boundary."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Iterable


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

GATE_ID = "slice3-real-llm-provider-boundary-source-gate-v0"
DEFAULT_SCAN_TARGETS = (
    PROJECT_ROOT / "scripts" / "real_llm_opt_in_config.py",
    PROJECT_ROOT / "scripts" / "real_llm_opt_in_dry_run_adapter.py",
    PROJECT_ROOT / "scripts" / "real_llm_provider_branch_stub.py",
    PROJECT_ROOT / "scripts" / "real_llm_provider_adapter_contract.py",
    PROJECT_ROOT / "scripts" / "real_llm_provider_preflight.py",
    PROJECT_ROOT / "scripts" / "real_llm_provider_artifact_writer.py",
    PROJECT_ROOT / "scripts" / "eval_quality_gate.py",
)


def run_source_gate(
    *,
    scan_targets: Iterable[Path] | None = None,
) -> dict[str, Any]:
    targets = tuple(scan_targets or DEFAULT_SCAN_TARGETS)
    steps = [
        scan_for_terms(
            name="api_key_env_read_boundary",
            targets=targets,
            terms=_api_key_read_terms(),
        ),
        scan_for_terms(
            name="provider_sdk_import_boundary",
            targets=targets,
            terms=_provider_sdk_import_terms(),
        ),
        scan_for_terms(
            name="real_llm_network_call_boundary",
            targets=targets,
            terms=_network_call_terms(),
        ),
        check_eval_quality_gate_default_path_isolation(),
    ]
    contracts = {step["name"]: step["ok"] for step in steps}

    return {
        "gate_id": GATE_ID,
        "ok": all(step["ok"] for step in steps),
        "uses_real_llm": False,
        "reads_api_keys": False,
        "imports_provider_sdk": False,
        "calls_network": False,
        "contracts": contracts,
        "steps": steps,
    }


def scan_for_terms(
    *,
    name: str,
    targets: Iterable[Path],
    terms: Iterable[str],
) -> dict[str, Any]:
    target_paths = tuple(Path(target) for target in targets)
    term_values = tuple(terms)
    violations: list[dict[str, Any]] = []

    for target in target_paths:
        text = target.read_text(encoding="utf-8")
        for line_number, line in enumerate(text.splitlines(), start=1):
            for term in term_values:
                if term in line:
                    violations.append(
                        {
                            "path": _display_path(target),
                            "line": line_number,
                            "term": term,
                        }
                    )

    return {
        "name": name,
        "ok": not violations,
        "scanned_paths": [_display_path(path) for path in target_paths],
        "forbidden_terms": list(term_values),
        "violation_count": len(violations),
        "violations": violations,
    }


def check_eval_quality_gate_default_path_isolation() -> dict[str, Any]:
    from scripts import eval_quality_gate

    summary = eval_quality_gate.run_gate(run_local_smoke_step=False)
    step_names = [
        step["name"]
        for step in summary.get("steps", [])
        if isinstance(step, dict) and isinstance(step.get("name"), str)
    ]
    forbidden_steps = [
        step_name
        for step_name in step_names
        if "real_llm_provider_boundary_source_gate" in step_name
        or "provider_boundary_source_gate" in step_name
        or "real_llm_provider_branch_stub" in step_name
        or "real_llm_provider_adapter_contract" in step_name
        or "real_llm_provider_preflight" in step_name
        or "real_llm_provider_artifact_writer" in step_name
    ]

    return {
        "name": "eval_quality_gate_default_path_isolation",
        "ok": step_names
        == [
            "local_smoke",
            "eval_harness",
            "baseline_boundary",
            "negative_controls",
        ]
        and not forbidden_steps,
        "quality_gate_id": summary.get("gate_id"),
        "default_step_names": step_names,
        "forbidden_steps": forbidden_steps,
    }


def _api_key_read_terms() -> tuple[str, ...]:
    return (
        "os." + "environ",
        "get" + "env",
        "OPENAI_" + "API_KEY",
        "ANTHROPIC_" + "API_KEY",
        "KIMI_" + "API_KEY",
        "MINIMAX_" + "API_KEY",
    )


def _provider_sdk_import_terms() -> tuple[str, ...]:
    return (
        "import " + "openai",
        "from " + "openai",
        "import " + "anthropic",
        "from " + "anthropic",
    )


def _network_call_terms() -> tuple[str, ...]:
    return (
        "http" + "x",
        "request" + "s",
        "aio" + "http",
        "AsyncClient",
    )


def _display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return str(resolved)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the Slice 3 real LLM provider boundary source gate."
    )
    parser.add_argument("--json", action="store_true", help="Print JSON summary.")
    args = parser.parse_args(argv)

    summary = run_source_gate()
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
