from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
RELEASE_CHECKLIST = REPO_ROOT / "docs" / "current" / "Slice1-release-checklist.md"
MINIMUM_VERSION = REPO_ROOT / "docs" / "current" / "Slice1-minimum-version.md"


def test_slice1_release_checklist_contains_copyable_gate_commands() -> None:
    checklist = RELEASE_CHECKLIST.read_text(encoding="utf-8")

    assert ".\\backend\\venv\\Scripts\\python.exe scripts\\local_smoke.py --json" in checklist
    assert ".\\venv\\Scripts\\python.exe -m pytest -q" in checklist
    assert ".\\venv\\Scripts\\python.exe -W error -m pytest -q" in checklist
    assert (
        ".\\backend\\venv\\Scripts\\python.exe -m compileall -q eval backend\\app "
        "backend\\engine scripts\\local_smoke.py"
    ) in checklist
    assert ".\\backend\\venv\\Scripts\\python.exe eval\\redteam.py --output eval\\baseline.json" in checklist


def test_slice1_release_checklist_indexes_command_entry_points() -> None:
    checklist = RELEASE_CHECKLIST.read_text(encoding="utf-8")

    expected_entries = [
        "scripts/local_smoke.py",
        "eval/redteam.py",
        "eval/judge.py",
        "backend/app/services/llm_provider.py",
        "backend/tests/test_llm_provider.py",
        "backend/engine/safety/policy.py",
        "backend/tests/test_safety_policy.py",
        "backend/engine/delivery/timing.py",
        "backend/tests/test_delivery_timing.py",
    ]
    for entry in expected_entries:
        assert entry in checklist


def test_slice1_minimum_version_records_scope_and_non_goals() -> None:
    note = MINIMUM_VERSION.read_text(encoding="utf-8")

    included = [
        "单角色",
        "REST/WebSocket",
        "RuntimeLoop",
        "stay_silent",
        "Memory V1",
        "Timing + Delivery Rhythm",
        "Safety Policy Hook",
        "Eval Harness",
        "Provider Abstraction",
        "One-Command Smoke",
    ]
    excluded = [
        "不包含前端",
        "不包含多角色",
        "不包含朋友圈",
        "不包含真实 LLM judge",
        "不包含 dashboard",
        "不包含复杂调度系统",
    ]
    for phrase in included + excluded:
        assert phrase in note


def test_slice1_packaging_docs_are_discoverable_from_indexes() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")
    quickstart = (REPO_ROOT / "backend" / "QUICKSTART.md").read_text(encoding="utf-8")

    assert "Slice 1 发布前检查清单" in docs_index
    assert "current/Slice1-release-checklist.md" in docs_index
    assert "Slice 1 最小版本说明" in docs_index
    assert "current/Slice1-minimum-version.md" in docs_index
    assert "Slice 1 发布前检查清单" in quickstart
    assert "../docs/current/Slice1-release-checklist.md" in quickstart
