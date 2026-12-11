import json
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

CONFIG_SCRIPT = PROJECT_ROOT / "scripts" / "real_llm_opt_in_config.py"
DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-real-llm-opt-in-config-guard-v0.md"
)


def test_real_llm_opt_in_config_default_is_closed_and_deterministic() -> None:
    from scripts.real_llm_opt_in_config import build_config_status

    status = build_config_status()

    assert status["config_id"] == "slice3-real-llm-opt-in-config-guard-v0"
    assert status["ok"] is True
    assert status["enabled"] is False
    assert status["provider"] is None
    assert status["model"] is None
    assert status["deterministic_default_path"] == "fake-local-v0"
    assert status["uses_real_llm"] is False
    assert status["reads_api_keys"] is False
    assert status["reads_env"] is False
    assert status["imports_provider_sdk"] is False
    assert status["enters_quality_gate_default_path"] is False
    assert status["errors"] == []
    assert status["contracts"] == {
        "default_closed": True,
        "no_api_key_read": True,
        "no_env_read": True,
        "no_provider_sdk_import": True,
        "no_real_llm_call": True,
        "not_in_quality_gate_default_path": True,
        "explicit_opt_in_requirements": True,
    }


def test_real_llm_opt_in_config_explicit_missing_provider_or_model_fails() -> None:
    from scripts.real_llm_opt_in_config import build_config_status

    status = build_config_status(enabled=True)
    error_codes = {error["code"] for error in status["errors"]}

    assert status["ok"] is False
    assert status["enabled"] is True
    assert status["uses_real_llm"] is False
    assert status["reads_api_keys"] is False
    assert status["contracts"]["explicit_opt_in_requirements"] is False
    assert error_codes == {"missing_provider", "missing_model"}


def test_real_llm_opt_in_config_cli_outputs_structured_failure_for_missing_fields() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            str(CONFIG_SCRIPT),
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
    assert status["enabled"] is True
    assert {error["code"] for error in status["errors"]} == {
        "missing_provider",
        "missing_model",
    }


def test_real_llm_opt_in_config_source_has_no_env_key_or_provider_access() -> None:
    source = CONFIG_SCRIPT.read_text(encoding="utf-8")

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


def test_eval_quality_gate_default_does_not_call_real_llm_opt_in_config_guard() -> None:
    from scripts import eval_quality_gate

    summary = eval_quality_gate.run_gate(run_local_smoke_step=False)
    step_names = {step["name"] for step in summary["steps"]}

    assert step_names == {
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
    }
    assert "real_llm_opt_in_config" not in step_names
    assert "opt_in_config_guard" not in step_names


def test_real_llm_opt_in_config_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "../../scripts/real_llm_opt_in_config.py",
        "Slice3-real-llm-explicit-opt-in-design-v0.md",
        "../../scripts/pre_real_llm_readiness_gate.py",
        "../../scripts/eval_quality_gate.py",
        "默认关闭契约",
        "显式 opt-in 参数",
        "无 env/key/provider import 边界",
        "uses_real_llm=false",
        "reads_api_keys=false",
        "不读取 API key",
        "不导入 provider SDK",
        "不接真实 LLM",
    ]
    for term in required_terms:
        assert term in document


def test_real_llm_opt_in_config_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Real LLM Opt-In Config Guard v0" in docs_index
    assert "current/Slice3-real-llm-opt-in-config-guard-v0.md" in docs_index
