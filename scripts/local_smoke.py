"""Deterministic local smoke runner for Slice 1.

Runs a small fake/local-provider contract suite plus the local eval baseline.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


SMOKE_ID = "slice1-local-smoke-v0"


@dataclass(frozen=True)
class CommandResult:
    returncode: int
    stdout: str
    stderr: str


Runner = Callable[[list[str], Path, dict[str, str]], CommandResult]


def run_command(command: list[str], *, cwd: Path, env: dict[str, str]) -> CommandResult:
    completed = subprocess.run(
        command,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
    )
    return CommandResult(
        returncode=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )


def local_env() -> dict[str, str]:
    env = os.environ.copy()
    env["DEFAULT_LLM_PROVIDER"] = "local"
    env["KIMI_API_KEY"] = ""
    env["MINIMAX_API_KEY"] = ""
    env["MINIMAX_GROUP_ID"] = ""
    env["ANTHROPIC_API_KEY"] = ""
    return env


def smoke_steps(repo_root: Path, python_executable: str) -> list[dict]:
    backend_dir = repo_root / "backend"
    baseline_path = Path("eval") / "baseline.json"
    return [
        {
            "name": "pytest_contracts",
            "cwd": str(backend_dir),
            "command": [
                python_executable,
                "-m",
                "pytest",
                "-q",
                "tests/test_messages_api_smoke.py",
                "tests/test_websocket_events.py",
                "tests/test_agent_service_provider_injection.py",
            ],
        },
        {
            "name": "eval_baseline",
            "cwd": str(repo_root),
            "command": [
                python_executable,
                str(Path("eval") / "redteam.py"),
                "--output",
                str(baseline_path),
            ],
        },
    ]


def contract_summary(pytest_ok: bool, eval_ok: bool) -> dict[str, bool]:
    return {
        "rest_smoke": pytest_ok,
        "websocket_event_smoke": pytest_ok,
        "fake_provider_path": pytest_ok,
        "eval_baseline": eval_ok,
    }


def build_summary(steps: list[dict]) -> dict:
    step_ok = {step["name"]: step["ok"] for step in steps}
    pytest_ok = step_ok.get("pytest_contracts", False)
    eval_ok = step_ok.get("eval_baseline", False)
    contracts = contract_summary(pytest_ok=pytest_ok, eval_ok=eval_ok)
    return {
        "smoke_id": SMOKE_ID,
        "deterministic": True,
        "provider": "local",
        "uses_real_api_keys": False,
        "ok": all(step["ok"] for step in steps) and all(contracts.values()),
        "contracts": contracts,
        "steps": steps,
    }


def run_smoke(
    *,
    repo_root: Path,
    python_executable: str,
    runner: Runner = run_command,
) -> dict:
    env = local_env()
    completed_steps = []
    for step in smoke_steps(repo_root=repo_root, python_executable=python_executable):
        result = runner(
            step["command"],
            cwd=Path(step["cwd"]),
            env=env,
        )
        completed_steps.append(
            {
                **step,
                "ok": result.returncode == 0,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
            }
        )

    return build_summary(completed_steps)


def dry_run_summary(*, repo_root: Path, python_executable: str) -> dict:
    planned_steps = [
        {
            **step,
            "ok": True,
            "returncode": 0,
            "stdout": "",
            "stderr": "",
            "status": "planned",
        }
        for step in smoke_steps(repo_root=repo_root, python_executable=python_executable)
    ]
    return build_summary(planned_steps)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Slice 1 deterministic local smoke.")
    parser.add_argument("--dry-run", action="store_true", help="Print the planned smoke without running commands.")
    parser.add_argument("--json", action="store_true", help="Emit JSON only.")
    parser.add_argument(
        "--python",
        default=sys.executable,
        help="Python executable used for pytest and eval subprocesses.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo_root = Path(__file__).resolve().parents[1]
    summary = (
        dry_run_summary(repo_root=repo_root, python_executable=args.python)
        if args.dry_run
        else run_smoke(repo_root=repo_root, python_executable=args.python)
    )

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))

    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
