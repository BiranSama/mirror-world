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
DRY_RUN_SCRIPT = PROJECT_ROOT / "scripts" / "real_llm_opt_in_dry_run_adapter.py"
DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-real-llm-opt-in-dry-run-adapter-shell-v0.md"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_real_llm_opt_in_dry_run_default_status_and_schema_draft() -> None:
    from scripts.real_llm_opt_in_dry_run_adapter import build_dry_run_status

    status = build_dry_run_status()

    assert status["adapter_id"] == "slice3-real-llm-opt-in-dry-run-adapter-shell-v0"
    assert status["ok"] is True
    assert status["dry_run"] is True
    assert status["uses_real_llm"] is False
    assert status["reads_api_keys"] is False
    assert status["imports_provider_sdk"] is False
    assert status["writes_to_baseline"] is False
    assert status["writes_to_negative_controls"] is False
    assert status["enters_quality_gate_default_path"] is False
    assert status["config_status"]["config_id"] == "slice3-real-llm-opt-in-config-guard-v0"
    assert status["config_status"]["enabled"] is False
    assert status["artifact_schema_draft"] == {
        "schema_version": 1,
        "artifact_id": "real-llm-opt-in-dry-run-artifact-v0",
        "manual_only": True,
        "llm_judge_optional": True,
        "uses_real_llm": False,
        "reads_api_keys": False,
        "overall_score": None,
        "dimension_scores": {
            "persona_consistency": None,
            "memory_coherence": None,
            "temporal_realism": None,
            "limited_perspective": None,
            "ai_taste_detection": None,
        },
        "review_items": [],
    }


def test_real_llm_opt_in_dry_run_explicit_missing_fields_propagates_config_failure() -> None:
    from scripts.real_llm_opt_in_dry_run_adapter import build_dry_run_status

    status = build_dry_run_status(enabled=True)

    assert status["ok"] is False
    assert status["dry_run"] is True
    assert status["uses_real_llm"] is False
    assert status["reads_api_keys"] is False
    assert status["config_status"]["ok"] is False
    assert {error["code"] for error in status["config_status"]["errors"]} == {
        "missing_provider",
        "missing_model",
    }


def test_real_llm_opt_in_dry_run_cli_outputs_structured_failure_for_missing_fields() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            str(DRY_RUN_SCRIPT),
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
    assert status["config_status"]["ok"] is False
    assert status["uses_real_llm"] is False
    assert status["reads_api_keys"] is False


def test_real_llm_opt_in_dry_run_does_not_modify_eval_assets() -> None:
    from scripts.real_llm_opt_in_dry_run_adapter import build_dry_run_status

    before = {
        "baseline": _sha256(BASELINE),
        "negative_controls": _sha256(NEGATIVE_CONTROLS),
    }

    status = build_dry_run_status()

    assert status["ok"] is True
    assert _sha256(BASELINE) == before["baseline"]
    assert _sha256(NEGATIVE_CONTROLS) == before["negative_controls"]


def test_real_llm_opt_in_dry_run_source_has_no_env_key_or_provider_access() -> None:
    source = DRY_RUN_SCRIPT.read_text(encoding="utf-8")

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


def test_eval_quality_gate_default_does_not_call_real_llm_opt_in_dry_run_adapter() -> None:
    from scripts import eval_quality_gate

    summary = eval_quality_gate.run_gate(run_local_smoke_step=False)
    step_names = {step["name"] for step in summary["steps"]}

    assert step_names == {
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
    }
    assert "real_llm_opt_in_dry_run_adapter" not in step_names
    assert "dry_run_adapter" not in step_names


def test_real_llm_opt_in_dry_run_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "../../scripts/real_llm_opt_in_dry_run_adapter.py",
        "../../scripts/real_llm_opt_in_config.py",
        "Slice3-real-llm-opt-in-config-guard-v0.md",
        "../../scripts/eval_quality_gate.py",
        "dry-run shell 目的",
        "config guard 复用方式",
        "artifact schema 草案",
        "默认关闭",
        "无 key/provider 边界",
        "uses_real_llm=false",
        "reads_api_keys=false",
        "不写 baseline/negative controls",
    ]
    for term in required_terms:
        assert term in document


def test_real_llm_opt_in_dry_run_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Real LLM Opt-In Dry-Run Adapter Shell v0" in docs_index
    assert "current/Slice3-real-llm-opt-in-dry-run-adapter-shell-v0.md" in docs_index
