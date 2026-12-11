from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
HANDOFF = REPO_ROOT / "docs" / "current" / "Slice1-final-handoff.md"


def test_slice1_final_handoff_covers_capabilities_validation_and_risks() -> None:
    handoff = HANDOFF.read_text(encoding="utf-8")

    expected_capabilities = [
        "Persona Loader",
        "REST/WebSocket",
        "RuntimeLoop",
        "stay_silent",
        "Memory V1",
        "Memory Reflection + Forgetting",
        "Timing + Delivery Rhythm",
        "Safety Policy Hook",
        "Eval Harness",
        "Provider Abstraction",
        "One-Command Smoke",
        "Packaging + Release Check",
    ]
    for capability in expected_capabilities:
        assert capability in handoff

    expected_validation = [
        ".\\backend\\venv\\Scripts\\python.exe scripts\\local_smoke.py --json",
        ".\\venv\\Scripts\\python.exe -m pytest -q",
        ".\\venv\\Scripts\\python.exe -W error -m pytest -q",
        ".\\backend\\venv\\Scripts\\python.exe -m compileall -q eval backend\\app backend\\engine scripts\\local_smoke.py",
        "79 passed",
        "ok=true",
    ]
    for item in expected_validation:
        assert item in handoff

    expected_risk_sections = [
        "已知风险",
        "技术债",
        "明确不包含",
    ]
    for section in expected_risk_sections:
        assert section in handoff


def test_slice1_final_handoff_covers_next_priorities_and_prompt() -> None:
    handoff = HANDOFF.read_text(encoding="utf-8")

    expected_next = [
        "下一阶段优先级建议",
        "Product Slice 2",
        "真实 LLM 接入预备",
        "长期一致性回归",
        "下一目标提示词",
        "完成上述验收后停止",
    ]
    for item in expected_next:
        assert item in handoff


def test_slice1_final_handoff_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 1 Final Audit + Handoff" in docs_index
    assert "current/Slice1-final-handoff.md" in docs_index
