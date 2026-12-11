import json
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

GATE_SCRIPT = PROJECT_ROOT / "scripts" / "real_llm_provider_boundary_source_gate.py"
DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-real-llm-provider-boundary-source-gate-v0.md"
)


def test_provider_boundary_source_gate_default_ok_and_scans_expected_scope() -> None:
    from scripts.real_llm_provider_boundary_source_gate import run_source_gate

    summary = run_source_gate()
    step_names = {step["name"] for step in summary["steps"]}
    scanned_paths = {
        path
        for step in summary["steps"]
        for path in step.get("scanned_paths", [])
    }

    assert summary["gate_id"] == "slice3-real-llm-provider-boundary-source-gate-v0"
    assert summary["ok"] is True
    assert summary["uses_real_llm"] is False
    assert summary["reads_api_keys"] is False
    assert summary["imports_provider_sdk"] is False
    assert summary["calls_network"] is False
    assert step_names == {
        "api_key_env_read_boundary",
        "provider_sdk_import_boundary",
        "real_llm_network_call_boundary",
        "eval_quality_gate_default_path_isolation",
    }
    assert "scripts/real_llm_opt_in_config.py" in scanned_paths
    assert "scripts/real_llm_opt_in_dry_run_adapter.py" in scanned_paths
    assert "scripts/real_llm_provider_branch_stub.py" in scanned_paths
    assert "scripts/real_llm_provider_adapter_contract.py" in scanned_paths
    assert "scripts/real_llm_provider_preflight.py" in scanned_paths
    assert "scripts/real_llm_provider_artifact_writer.py" in scanned_paths
    assert "scripts/eval_quality_gate.py" in scanned_paths


def test_provider_boundary_source_gate_forbidden_term_detection_is_deterministic(
    tmp_path: Path,
) -> None:
    from scripts.real_llm_provider_boundary_source_gate import run_source_gate

    blocked = tmp_path / "blocked_provider.py"
    blocked.write_text(
        "import openai\n"
        "value = os.environ['OPENAI_API_KEY']\n"
        "client = httpx.Client()\n",
        encoding="utf-8",
    )

    summary = run_source_gate(scan_targets=[blocked])
    steps = {step["name"]: step for step in summary["steps"]}

    assert summary["ok"] is False
    assert steps["api_key_env_read_boundary"]["ok"] is False
    assert steps["provider_sdk_import_boundary"]["ok"] is False
    assert steps["real_llm_network_call_boundary"]["ok"] is False
    assert steps["api_key_env_read_boundary"]["violations"][0]["term"] == "os.environ"
    assert steps["provider_sdk_import_boundary"]["violations"][0]["term"] == "import openai"
    assert steps["real_llm_network_call_boundary"]["violations"][0]["term"] == "httpx"


def test_provider_boundary_source_gate_cli_outputs_json_summary() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            str(GATE_SCRIPT),
            "--json",
        ],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    summary = json.loads(completed.stdout)

    assert summary["ok"] is True
    assert summary["gate_id"] == "slice3-real-llm-provider-boundary-source-gate-v0"
    assert summary["reads_api_keys"] is False
    assert summary["imports_provider_sdk"] is False
    assert summary["calls_network"] is False


def test_eval_quality_gate_default_does_not_call_provider_boundary_source_gate() -> None:
    from scripts import eval_quality_gate

    summary = eval_quality_gate.run_gate(run_local_smoke_step=False)
    step_names = {step["name"] for step in summary["steps"]}

    assert step_names == {
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
    }
    assert "real_llm_provider_boundary_source_gate" not in step_names
    assert "provider_boundary_source_gate" not in step_names


def test_provider_boundary_source_gate_source_has_no_runtime_access() -> None:
    source = GATE_SCRIPT.read_text(encoding="utf-8")

    forbidden_runtime_terms = [
        "os.environ",
        "getenv",
        "import openai",
        "import anthropic",
        "from openai",
        "from anthropic",
        "requests.",
        "httpx.",
        "aiohttp.",
    ]
    for term in forbidden_runtime_terms:
        assert term not in source


def test_provider_boundary_source_gate_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "../../scripts/real_llm_provider_boundary_source_gate.py",
        "../../scripts/real_llm_provider_branch_stub.py",
        "../../scripts/real_llm_provider_adapter_contract.py",
        "../../scripts/real_llm_provider_preflight.py",
        "../../scripts/real_llm_provider_artifact_writer.py",
        "../../scripts/real_llm_opt_in_config.py",
        "../../scripts/real_llm_opt_in_dry_run_adapter.py",
        "../../scripts/eval_quality_gate.py",
        "readiness gate",
        "eval_quality_gate",
        "provider branch stub",
        "adapter contract",
        "provider preflight",
        "artifact writer",
        "只读 source gate",
        "默认路径无 API key/env 读取",
        "无真实 provider SDK import",
        "无真实 LLM/network 调用",
        "不读取真实 API key",
        "不导入真实 provider SDK",
        "不调用真实 LLM",
        "不改 runtime",
        "不新增正式 eval 场景",
    ]
    for term in required_terms:
        assert term in document


def test_provider_boundary_source_gate_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Real LLM Provider Boundary Source Gate v0" in docs_index
    assert (
        "current/Slice3-real-llm-provider-boundary-source-gate-v0.md"
        in docs_index
    )
