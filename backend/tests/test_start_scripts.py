from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
START_SH = REPO_ROOT / "start.sh"
START_BAT = REPO_ROOT / "start.bat"


def test_start_sh_invokes_shared_startup_validator() -> None:
    script = START_SH.read_text(encoding="utf-8")

    assert "python scripts/validate_startup_env.py --env-file backend/.env" in script
    assert "grep -q \"MINIMAX_API_KEY=\" backend/.env" not in script
    assert "grep -q \"KIMI_API_KEY=sk-\" backend/.env" not in script


def test_start_bat_invokes_shared_startup_validator() -> None:
    script = START_BAT.read_text(encoding="utf-8")
    raw = START_BAT.read_bytes()

    assert "python scripts\\validate_startup_env.py --env-file backend\\.env" in script
    assert "MINIMAX_API_KEY=" not in script
    assert "KIMI_API_KEY=sk-" not in script
    assert b"\r\n" in raw
