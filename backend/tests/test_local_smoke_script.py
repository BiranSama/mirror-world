import importlib.util
import json
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
SMOKE_SCRIPT = REPO_ROOT / "scripts" / "local_smoke.py"


def _load_smoke_module():
    spec = importlib.util.spec_from_file_location("local_smoke", SMOKE_SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["local_smoke"] = module
    spec.loader.exec_module(module)
    return module


def test_local_smoke_dry_run_reports_deterministic_fake_local_contracts() -> None:
    result = subprocess.run(
        [sys.executable, str(SMOKE_SCRIPT), "--dry-run", "--json"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    summary = json.loads(result.stdout)

    assert summary["smoke_id"] == "slice1-local-smoke-v0"
    assert summary["deterministic"] is True
    assert summary["provider"] == "local"
    assert summary["uses_real_api_keys"] is False
    assert summary["ok"] is True
    assert summary["contracts"] == {
        "rest_smoke": True,
        "websocket_event_smoke": True,
        "fake_provider_path": True,
        "eval_baseline": True,
    }
    assert [step["name"] for step in summary["steps"]] == [
        "pytest_contracts",
        "eval_baseline",
    ]
    assert "test_messages_api_smoke.py" in " ".join(summary["steps"][0]["command"])
    assert "test_websocket_events.py" in " ".join(summary["steps"][0]["command"])
    assert "test_agent_service_provider_injection.py" in " ".join(summary["steps"][0]["command"])
    assert "eval\\baseline.json" in " ".join(summary["steps"][1]["command"])


def test_local_smoke_run_summary_reflects_command_results() -> None:
    smoke = _load_smoke_module()
    calls = []

    def fake_runner(command, *, cwd, env):
        calls.append({"command": command, "cwd": cwd, "env": env})
        return smoke.CommandResult(
            returncode=0,
            stdout="command ok",
            stderr="",
        )

    summary = smoke.run_smoke(
        repo_root=REPO_ROOT,
        python_executable=sys.executable,
        runner=fake_runner,
    )

    assert summary["ok"] is True
    assert [step["ok"] for step in summary["steps"]] == [True, True]
    assert summary["contracts"]["rest_smoke"] is True
    assert summary["contracts"]["websocket_event_smoke"] is True
    assert summary["contracts"]["fake_provider_path"] is True
    assert summary["contracts"]["eval_baseline"] is True
    assert all(call["env"]["DEFAULT_LLM_PROVIDER"] == "local" for call in calls)
    assert all(call["env"]["KIMI_API_KEY"] == "" for call in calls)
    assert all(call["env"]["MINIMAX_API_KEY"] == "" for call in calls)


def test_local_smoke_run_summary_marks_failed_step_and_contracts() -> None:
    smoke = _load_smoke_module()

    def fake_runner(command, *, cwd, env):
        if "pytest" in command:
            return smoke.CommandResult(returncode=1, stdout="", stderr="failed")
        return smoke.CommandResult(returncode=0, stdout="command ok", stderr="")

    summary = smoke.run_smoke(
        repo_root=REPO_ROOT,
        python_executable=sys.executable,
        runner=fake_runner,
    )

    assert summary["ok"] is False
    assert summary["steps"][0]["ok"] is False
    assert summary["steps"][1]["ok"] is True
    assert summary["contracts"]["rest_smoke"] is False
    assert summary["contracts"]["websocket_event_smoke"] is False
    assert summary["contracts"]["fake_provider_path"] is False
    assert summary["contracts"]["eval_baseline"] is True


def test_quickstart_documents_copyable_local_smoke_command() -> None:
    quickstart = (REPO_ROOT / "backend" / "QUICKSTART.md").read_text(encoding="utf-8")

    assert ".\\backend\\venv\\Scripts\\python.exe scripts\\local_smoke.py --json" in quickstart
    assert "无需 API Key" in quickstart
    assert "DEFAULT_LLM_PROVIDER=local" in quickstart
