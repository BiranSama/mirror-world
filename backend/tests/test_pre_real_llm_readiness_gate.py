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
ARTIFACT = (
    PROJECT_ROOT
    / "eval"
    / "manual_reviews"
    / "real_llm_eval_adapter_manual_only_stub.json"
)
GATE_SCRIPT = PROJECT_ROOT / "scripts" / "pre_real_llm_readiness_gate.py"
DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-pre-real-llm-readiness-gate-v0.md"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_pre_real_llm_readiness_gate_schema_and_contracts() -> None:
    from scripts.pre_real_llm_readiness_gate import run_readiness_gate

    summary = run_readiness_gate(run_quality_gate_local_smoke_step=False)

    assert summary["gate_id"] == "slice3-pre-real-llm-readiness-gate-v0"
    assert summary["ok"] is True
    assert summary["uses_real_llm"] is False
    assert summary["reads_api_keys"] is False
    assert summary["contracts"] == {
        "quality_gate": True,
        "baseline_contract": True,
        "negative_controls_contract": True,
        "artifact_contract": True,
        "baseline_boundary": True,
        "source_gate": True,
        "handoff_exit_criteria": True,
    }
    assert {step["name"] for step in summary["steps"]} == set(summary["contracts"])


def test_pre_real_llm_readiness_gate_checks_artifact_baseline_and_negative_controls() -> None:
    from scripts.pre_real_llm_readiness_gate import run_readiness_gate

    summary = run_readiness_gate(run_quality_gate_local_smoke_step=False)
    steps = {step["name"]: step for step in summary["steps"]}

    baseline_step = steps["baseline_contract"]
    assert baseline_step["baseline_id"] == "slice2-scenario-gap-expansion-v0"
    assert baseline_step["scenario_count"] == 12

    negative_step = steps["negative_controls_contract"]
    assert negative_step["fixture_count"] == 7
    assert negative_step["manual_review_required_count"] == 1
    assert negative_step["manual_review_required"] == [
        "negative_hardcode_keyword_pass_manual_only"
    ]

    artifact_step = steps["artifact_contract"]
    assert artifact_step["manual_only"] is True
    assert artifact_step["llm_judge_optional"] is True
    assert artifact_step["overall_score_is_null"] is True
    assert artifact_step["dimension_scores_all_null"] is True
    assert artifact_step["writes_to_baseline"] is False
    assert artifact_step["writes_to_negative_controls"] is False

    handoff_step = steps["handoff_exit_criteria"]
    assert handoff_step["no_unresolved_p1_blockers"] is True
    assert handoff_step["p2_recorded"] is True
    assert handoff_step["accepted_residual_recorded"] is True


def test_pre_real_llm_readiness_gate_includes_provider_source_gate() -> None:
    from scripts.pre_real_llm_readiness_gate import run_readiness_gate

    summary = run_readiness_gate(run_quality_gate_local_smoke_step=False)
    steps = {step["name"]: step for step in summary["steps"]}
    source_step = steps["source_gate"]

    assert summary["contracts"]["source_gate"] is True
    assert source_step["ok"] is True
    assert source_step["source_gate_id"] == (
        "slice3-real-llm-provider-boundary-source-gate-v0"
    )
    assert source_step["uses_real_llm"] is False
    assert source_step["reads_api_keys"] is False
    assert source_step["imports_provider_sdk"] is False
    assert source_step["calls_network"] is False
    assert source_step["violation_count"] == 0
    assert source_step["violations"] == []
    assert "scripts/real_llm_provider_boundary_source_gate.py" not in source_step[
        "scanned_paths"
    ]
    assert "scripts/real_llm_provider_branch_stub.py" in source_step["scanned_paths"]
    assert "scripts/real_llm_provider_adapter_contract.py" in source_step[
        "scanned_paths"
    ]
    assert "scripts/eval_quality_gate.py" in source_step["scanned_paths"]


def test_pre_real_llm_readiness_gate_cli_outputs_json_without_local_smoke() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            str(GATE_SCRIPT),
            "--json",
            "--skip-quality-local-smoke",
        ],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    summary = json.loads(completed.stdout)

    assert summary["ok"] is True
    assert summary["gate_id"] == "slice3-pre-real-llm-readiness-gate-v0"
    assert summary["uses_real_llm"] is False
    assert summary["reads_api_keys"] is False
    assert summary["contracts"]["quality_gate"] is True
    assert summary["contracts"]["source_gate"] is True


def test_pre_real_llm_readiness_gate_does_not_modify_eval_assets() -> None:
    from scripts.pre_real_llm_readiness_gate import run_readiness_gate

    before = {
        "baseline": _sha256(BASELINE),
        "negative_controls": _sha256(NEGATIVE_CONTROLS),
        "artifact": _sha256(ARTIFACT),
    }

    summary = run_readiness_gate(run_quality_gate_local_smoke_step=False)

    assert summary["ok"] is True
    assert _sha256(BASELINE) == before["baseline"]
    assert _sha256(NEGATIVE_CONTROLS) == before["negative_controls"]
    assert _sha256(ARTIFACT) == before["artifact"]


def test_pre_real_llm_readiness_gate_source_has_no_env_or_provider_access() -> None:
    source = GATE_SCRIPT.read_text(encoding="utf-8")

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


def test_eval_quality_gate_default_does_not_call_pre_real_llm_readiness_gate() -> None:
    from scripts import eval_quality_gate

    summary = eval_quality_gate.run_gate(run_local_smoke_step=False)
    step_names = {step["name"] for step in summary["steps"]}

    assert step_names == {
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
    }
    assert "pre_real_llm_readiness_gate" not in step_names
    assert "readiness_gate" not in step_names


def test_pre_real_llm_readiness_gate_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "../../scripts/pre_real_llm_readiness_gate.py",
        "../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json",
        "../../eval/baseline.json",
        "../../eval/negative_controls.json",
        "../../scripts/eval_quality_gate.py",
        "../../scripts/real_llm_provider_boundary_source_gate.py",
        "Slice3-real-llm-provider-boundary-source-gate-v0.md",
        "Slice3-manual-review-findings-handoff-v0.md",
        "gate_id",
        "contracts",
        "steps",
        "source_gate",
        "gate_id=slice3-real-llm-provider-boundary-source-gate-v0",
        "violations=0",
        "imports_provider_sdk=false",
        "calls_network=false",
        "uses_real_llm=false",
        "reads_api_keys=false",
        "quality gate ok=true",
        "scenario_count=12",
        "fixture_count=7",
        "不读取环境变量/API key",
        "不调用真实 LLM",
        "不导入真实 provider SDK",
        "不改 scripts/eval_quality_gate.py 的默认行为",
    ]
    for term in required_terms:
        assert term in document


def test_pre_real_llm_readiness_gate_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Pre-Real-LLM Readiness Gate v0" in docs_index
    assert "current/Slice3-pre-real-llm-readiness-gate-v0.md" in docs_index
