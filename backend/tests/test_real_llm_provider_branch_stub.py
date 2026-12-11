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
STUB_SCRIPT = PROJECT_ROOT / "scripts" / "real_llm_provider_branch_stub.py"
DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-real-llm-provider-branch-stub-v0.md"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_provider_branch_stub_default_is_closed() -> None:
    from scripts.real_llm_provider_branch_stub import build_provider_branch_status

    status = build_provider_branch_status()

    assert status["branch_id"] == "slice3-real-llm-provider-branch-stub-v0"
    assert status["ok"] is True
    assert status["enabled"] is False
    assert status["status"] == "disabled"
    assert status["dry_run"] is True
    assert status["not_implemented"] is True
    assert status["uses_real_llm"] is False
    assert status["reads_api_keys"] is False
    assert status["imports_provider_sdk"] is False
    assert status["writes_to_baseline"] is False
    assert status["writes_to_negative_controls"] is False
    assert status["enters_quality_gate_default_path"] is False
    assert status["provider_stub"] is None
    assert status["config_status"]["enabled"] is False
    assert status["contracts"] == {
        "default_closed": True,
        "config_guard_reused": True,
        "fake_provider_stub_only": True,
        "dry_run_only": True,
        "no_api_key_read": True,
        "no_provider_sdk_import": True,
        "no_real_llm_call": True,
        "no_eval_asset_writes": True,
        "not_in_quality_gate_default_path": True,
    }


def test_provider_branch_stub_explicit_missing_fields_fails_closed() -> None:
    from scripts.real_llm_provider_branch_stub import build_provider_branch_status

    status = build_provider_branch_status(enabled=True)

    assert status["ok"] is False
    assert status["enabled"] is True
    assert status["status"] == "config_invalid"
    assert status["uses_real_llm"] is False
    assert status["reads_api_keys"] is False
    assert status["imports_provider_sdk"] is False
    assert {error["code"] for error in status["errors"]} == {
        "missing_provider",
        "missing_model",
    }
    assert status["provider_stub"] is None


def test_provider_branch_stub_rejects_non_fake_provider_without_access() -> None:
    from scripts.real_llm_provider_branch_stub import build_provider_branch_status

    status = build_provider_branch_status(
        enabled=True,
        provider="anthropic",
        model="claude-placeholder",
    )

    assert status["ok"] is False
    assert status["status"] == "unsupported_provider_stub"
    assert status["uses_real_llm"] is False
    assert status["reads_api_keys"] is False
    assert status["imports_provider_sdk"] is False
    assert status["errors"] == [
        {
            "code": "unsupported_provider_stub",
            "message": "provider branch stub only accepts fake_provider_stub",
        }
    ]
    assert status["provider_stub"] is None


def test_provider_branch_stub_fake_provider_returns_not_implemented_dry_run() -> None:
    from scripts.real_llm_provider_branch_stub import build_provider_branch_status

    status = build_provider_branch_status(
        enabled=True,
        provider="fake_provider_stub",
        model="stub-model-v0",
    )

    assert status["ok"] is True
    assert status["enabled"] is True
    assert status["status"] == "not_implemented"
    assert status["dry_run"] is True
    assert status["not_implemented"] is True
    assert status["uses_real_llm"] is False
    assert status["reads_api_keys"] is False
    assert status["imports_provider_sdk"] is False
    assert status["config_status"]["ok"] is True
    assert status["config_status"]["provider"] == "fake_provider_stub"
    assert status["provider_stub"] == {
        "schema_version": 1,
        "contract_id": "slice3-real-llm-provider-adapter-contract-stub-v0",
        "ok": True,
        "provider": "fake_provider_stub",
        "model": "stub-model-v0",
        "status": "not_implemented",
        "dry_run": True,
        "not_implemented": True,
        "content": None,
        "finish_reason": "not_implemented",
        "usage": None,
        "errors": [],
        "uses_real_llm": False,
        "reads_api_keys": False,
        "imports_provider_sdk": False,
    }


def test_provider_branch_stub_cli_outputs_structured_failure_for_missing_fields() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            str(STUB_SCRIPT),
            "--json",
            "--enable-real-llm",
        ],
        cwd=PROJECT_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    status = json.loads(completed.stdout)

    assert completed.returncode == 1
    assert status["ok"] is False
    assert status["status"] == "config_invalid"
    assert status["uses_real_llm"] is False
    assert status["reads_api_keys"] is False


def test_provider_branch_stub_does_not_modify_eval_assets() -> None:
    from scripts.real_llm_provider_branch_stub import build_provider_branch_status

    before = {
        "baseline": _sha256(BASELINE),
        "negative_controls": _sha256(NEGATIVE_CONTROLS),
    }

    status = build_provider_branch_status(
        enabled=True,
        provider="fake_provider_stub",
        model="stub-model-v0",
    )

    assert status["ok"] is True
    assert _sha256(BASELINE) == before["baseline"]
    assert _sha256(NEGATIVE_CONTROLS) == before["negative_controls"]


def test_provider_branch_stub_source_has_no_env_key_or_provider_access() -> None:
    source = STUB_SCRIPT.read_text(encoding="utf-8")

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


def test_eval_quality_gate_default_does_not_call_provider_branch_stub() -> None:
    from scripts import eval_quality_gate

    summary = eval_quality_gate.run_gate(run_local_smoke_step=False)
    step_names = {step["name"] for step in summary["steps"]}

    assert step_names == {
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
    }
    assert "real_llm_provider_branch_stub" not in step_names
    assert "provider_branch_stub" not in step_names


def test_provider_branch_stub_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "../../scripts/real_llm_provider_branch_stub.py",
        "../../scripts/real_llm_opt_in_config.py",
        "Slice3-real-llm-opt-in-config-guard-v0.md",
        "Slice3-real-llm-opt-in-dry-run-adapter-shell-v0.md",
        "Slice3-real-llm-opt-in-implementation-handoff-v0.md",
        "../../scripts/eval_quality_gate.py",
        "默认不启用",
        "fake_provider_stub",
        "not_implemented/dry-run",
        "failure fallback",
        "uses_real_llm=false",
        "reads_api_keys=false",
        "imports_provider_sdk=false",
        "不读取真实 API key",
        "不导入真实 provider SDK",
        "不调用真实 LLM",
        "不写 baseline/negative controls",
        "不进入 eval_quality_gate 默认路径",
    ]
    for term in required_terms:
        assert term in document


def test_provider_branch_stub_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Real LLM Provider Branch Stub v0" in docs_index
    assert "current/Slice3-real-llm-provider-branch-stub-v0.md" in docs_index
