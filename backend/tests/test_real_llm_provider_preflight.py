import hashlib
import json
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

BASELINE = PROJECT_ROOT / "eval" / "baseline.json"
NEGATIVE_CONTROLS = PROJECT_ROOT / "eval" / "negative_controls.json"
PREFLIGHT_SCRIPT = PROJECT_ROOT / "scripts" / "real_llm_provider_preflight.py"
DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-real-llm-provider-preflight-v0.md"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_provider_preflight_default_closed_aggregates_existing_gates() -> None:
    from scripts.real_llm_provider_preflight import run_preflight

    summary = run_preflight()
    steps = {step["name"]: step for step in summary["steps"]}

    assert summary["preflight_id"] == "slice3-real-llm-provider-preflight-v0"
    assert summary["ok"] is True
    assert summary["enabled"] is False
    assert summary["status"] == "disabled"
    assert summary["dry_run"] is True
    assert summary["provider_branch_enabled"] is False
    assert summary["uses_real_llm"] is False
    assert summary["reads_api_keys"] is False
    assert summary["imports_provider_sdk"] is False
    assert summary["calls_network"] is False
    assert summary["writes_to_baseline"] is False
    assert summary["writes_to_negative_controls"] is False
    assert summary["enters_runtime"] is False
    assert summary["enters_quality_gate_default_path"] is False
    assert summary["errors"] == []
    assert list(steps) == ["config_guard", "source_gate", "provider_branch_stub"]
    assert summary["contracts"] == {
        "config_guard": True,
        "source_gate": True,
        "provider_branch_stub": True,
        "default_disabled": True,
        "fake_provider_stub_only": True,
        "dry_run_only": True,
        "no_api_key_read": True,
        "no_provider_sdk_import": True,
        "no_real_llm_call": True,
        "no_network_call": True,
        "no_eval_asset_writes": True,
        "not_in_runtime_default_path": True,
        "not_in_quality_gate_default_path": True,
    }
    assert steps["config_guard"]["config_id"] == (
        "slice3-real-llm-opt-in-config-guard-v0"
    )
    assert steps["source_gate"]["source_gate_id"] == (
        "slice3-real-llm-provider-boundary-source-gate-v0"
    )
    assert "scripts/real_llm_provider_preflight.py" in steps["source_gate"][
        "scanned_paths"
    ]
    assert steps["source_gate"]["violation_count"] == 0
    assert steps["provider_branch_stub"]["branch_id"] == (
        "slice3-real-llm-provider-branch-stub-v0"
    )
    assert steps["provider_branch_stub"]["status"] == "disabled"


def test_provider_preflight_explicit_opt_in_missing_fields_fails_closed() -> None:
    from scripts.real_llm_provider_preflight import run_preflight

    summary = run_preflight(enabled=True)

    assert summary["ok"] is False
    assert summary["enabled"] is True
    assert summary["status"] == "config_invalid"
    assert summary["provider_branch_enabled"] is False
    assert summary["uses_real_llm"] is False
    assert summary["reads_api_keys"] is False
    assert summary["imports_provider_sdk"] is False
    assert summary["calls_network"] is False
    assert {error["code"] for error in summary["errors"]} == {
        "missing_provider",
        "missing_model",
    }


def test_provider_preflight_fake_provider_stub_returns_not_implemented_dry_run() -> None:
    from scripts.real_llm_provider_preflight import run_preflight

    summary = run_preflight(
        enabled=True,
        provider="fake_provider_stub",
        model="stub-model-v0",
    )

    assert summary["ok"] is True
    assert summary["enabled"] is True
    assert summary["status"] == "not_implemented"
    assert summary["provider_branch_enabled"] is True
    assert summary["dry_run"] is True
    assert summary["not_implemented"] is True
    assert summary["uses_real_llm"] is False
    assert summary["reads_api_keys"] is False
    assert summary["imports_provider_sdk"] is False
    assert summary["calls_network"] is False
    assert summary["provider_branch_status"]["provider_stub"]["status"] == (
        "not_implemented"
    )
    assert summary["provider_branch_status"]["provider_stub"]["dry_run"] is True


def test_provider_preflight_cli_outputs_json_for_default_and_missing_fields() -> None:
    default_completed = subprocess.run(
        [sys.executable, str(PREFLIGHT_SCRIPT), "--json"],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    default_summary = json.loads(default_completed.stdout)

    missing_completed = subprocess.run(
        [
            sys.executable,
            str(PREFLIGHT_SCRIPT),
            "--json",
            "--enable-real-llm",
        ],
        cwd=PROJECT_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    missing_summary = json.loads(missing_completed.stdout)

    assert default_summary["ok"] is True
    assert default_summary["status"] == "disabled"
    assert missing_completed.returncode == 1
    assert missing_summary["ok"] is False
    assert missing_summary["status"] == "config_invalid"


def test_provider_preflight_does_not_modify_eval_assets() -> None:
    from scripts.real_llm_provider_preflight import run_preflight

    before = {
        "baseline": _sha256(BASELINE),
        "negative_controls": _sha256(NEGATIVE_CONTROLS),
    }

    summary = run_preflight(
        enabled=True,
        provider="fake_provider_stub",
        model="stub-model-v0",
    )

    assert summary["ok"] is True
    assert _sha256(BASELINE) == before["baseline"]
    assert _sha256(NEGATIVE_CONTROLS) == before["negative_controls"]


def test_provider_preflight_is_not_in_eval_quality_gate_default_path() -> None:
    from scripts import eval_quality_gate

    summary = eval_quality_gate.run_gate(run_local_smoke_step=False)
    step_names = {step["name"] for step in summary["steps"]}

    assert step_names == {
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
    }
    assert "real_llm_provider_preflight" not in step_names
    assert "provider_preflight" not in step_names


def test_provider_preflight_is_inside_provider_source_gate_scope() -> None:
    from scripts.real_llm_provider_boundary_source_gate import run_source_gate

    summary = run_source_gate()
    scanned_paths = {
        path
        for step in summary["steps"]
        for path in step.get("scanned_paths", [])
    }
    violations = [
        violation
        for step in summary["steps"]
        for violation in step.get("violations", [])
    ]

    assert summary["ok"] is True
    assert "scripts/real_llm_provider_preflight.py" in scanned_paths
    assert violations == []


def test_provider_preflight_source_has_no_env_key_provider_or_network_access() -> None:
    source = PREFLIGHT_SCRIPT.read_text(encoding="utf-8")

    forbidden_terms = [
        "os.environ",
        "getenv",
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "KIMI_API_KEY",
        "MINIMAX_API_KEY",
        "import openai",
        "import anthropic",
        "from openai",
        "from anthropic",
        "requests",
        "httpx",
        "aiohttp",
    ]
    for term in forbidden_terms:
        assert term not in source


def test_provider_preflight_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "../../scripts/real_llm_provider_preflight.py",
        "../../scripts/real_llm_opt_in_config.py",
        "../../scripts/real_llm_provider_boundary_source_gate.py",
        "../../scripts/real_llm_provider_branch_stub.py",
        "../../scripts/real_llm_provider_adapter_contract.py",
        "../../scripts/eval_quality_gate.py",
        "Slice3-real-llm-readiness-final-evidence-handoff-v0.md",
        "preflight purpose",
        "readiness gate",
        "source_gate",
        "provider branch stub",
        "default disabled",
        "explicit opt-in",
        "failure fallback",
        "fake_provider_stub",
        "not_implemented/dry-run",
        "uses_real_llm=false",
        "reads_api_keys=false",
        "imports_provider_sdk=false",
        "calls_network=false",
        "must not enter eval_quality_gate default path",
    ]
    for term in required_terms:
        assert term in document


def test_provider_preflight_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Real LLM Provider Preflight CLI v0" in docs_index
    assert "current/Slice3-real-llm-provider-preflight-v0.md" in docs_index
