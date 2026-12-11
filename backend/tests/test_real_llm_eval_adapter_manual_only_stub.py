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
STUB_SCRIPT = PROJECT_ROOT / "scripts" / "real_llm_eval_adapter_stub.py"
DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-real-llm-eval-adapter-manual-only-stub-v0.md"
)
DEFAULT_ARTIFACT = (
    PROJECT_ROOT
    / "eval"
    / "manual_reviews"
    / "real_llm_eval_adapter_manual_only_stub.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_manual_only_stub_builds_expected_schema_without_scores() -> None:
    from scripts.real_llm_eval_adapter_stub import build_manual_review_artifact

    artifact = build_manual_review_artifact(
        baseline_path=BASELINE,
        negative_controls_path=NEGATIVE_CONTROLS,
    )

    assert artifact["adapter_id"] == "real-llm-eval-adapter-manual-only-stub-v0"
    assert artifact["schema_version"] == 1
    assert artifact["baseline_id"] == "slice2-scenario-gap-expansion-v0"
    assert artifact["scenario_count"] == 12
    assert artifact["fixture_count"] == 7
    assert artifact["llm_judge_optional"] is True
    assert artifact["manual_only"] is True
    assert artifact["deterministic_default_path"] == "fake-local-v0"
    assert artifact["uses_real_llm"] is False
    assert artifact["reads_api_keys"] is False
    assert artifact["writes_to_baseline"] is False
    assert artifact["writes_to_negative_controls"] is False
    assert artifact["overall_score"] is None
    assert set(artifact["dimension_scores"].values()) == {None}
    assert len(artifact["review_items"]) == 12
    assert [item["scenario_id"] for item in artifact["review_items"]] == sorted(
        item["scenario_id"] for item in artifact["review_items"]
    )


def test_manual_only_stub_review_items_are_minimal_and_do_not_embed_replies() -> None:
    from scripts.real_llm_eval_adapter_stub import build_manual_review_artifact

    artifact = build_manual_review_artifact(
        baseline_path=BASELINE,
        negative_controls_path=NEGATIVE_CONTROLS,
    )

    for item in artifact["review_items"]:
        assert set(item) == {
            "scenario_id",
            "title",
            "category",
            "turn_count",
            "risk_note",
            "deterministic_overall_score",
            "manual_review_status",
        }
        assert item["manual_review_status"] == "pending_manual_review"
        assert isinstance(item["turn_count"], int)

    serialized = json.dumps(artifact, ensure_ascii=False)
    assert "visible_agent_reply" not in serialized
    assert "prompt_memory_lines" not in serialized
    assert "inner_monologue" not in serialized


def test_manual_only_stub_cli_writes_repeatable_isolated_artifact(tmp_path: Path) -> None:
    output = tmp_path / "manual_reviews" / "real_llm_eval_adapter_manual_only_stub.json"

    command = [
        sys.executable,
        str(STUB_SCRIPT),
        "--output",
        str(output),
    ]
    first = subprocess.run(command, cwd=PROJECT_ROOT, check=True, capture_output=True, text=True)
    first_bytes = output.read_bytes()
    second = subprocess.run(command, cwd=PROJECT_ROOT, check=True, capture_output=True, text=True)

    assert json.loads(first.stdout)["output_path"] == str(output)
    assert json.loads(second.stdout)["output_path"] == str(output)
    assert output.read_bytes() == first_bytes
    artifact = json.loads(output.read_text(encoding="utf-8"))
    assert artifact["manual_only"] is True
    assert artifact["llm_judge_optional"] is True
    assert output.parent.name == "manual_reviews"


def test_manual_only_stub_does_not_modify_baseline_or_negative_controls(tmp_path: Path) -> None:
    before_baseline = _sha256(BASELINE)
    before_negative_controls = _sha256(NEGATIVE_CONTROLS)

    completed = subprocess.run(
        [
            sys.executable,
            str(STUB_SCRIPT),
            "--output",
            str(tmp_path / "manual_reviews" / "artifact.json"),
        ],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    assert json.loads(completed.stdout)["ok"] is True
    assert _sha256(BASELINE) == before_baseline
    assert _sha256(NEGATIVE_CONTROLS) == before_negative_controls


def test_manual_only_stub_source_has_no_env_or_provider_access() -> None:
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


def test_quality_gate_default_steps_do_not_include_manual_only_stub() -> None:
    from scripts import eval_quality_gate

    summary = eval_quality_gate.run_gate(run_local_smoke_step=False)
    step_names = {step["name"] for step in summary["steps"]}

    assert step_names == {
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
    }
    assert "real_llm_eval_adapter" not in step_names
    assert "manual_only_stub" not in step_names


def test_manual_only_stub_default_artifact_exists_and_is_isolated() -> None:
    artifact = json.loads(DEFAULT_ARTIFACT.read_text(encoding="utf-8"))

    assert artifact["adapter_id"] == "real-llm-eval-adapter-manual-only-stub-v0"
    assert artifact["baseline_id"] == "slice2-scenario-gap-expansion-v0"
    assert artifact["scenario_count"] == 12
    assert artifact["fixture_count"] == 7
    assert artifact["manual_only"] is True
    assert artifact["llm_judge_optional"] is True
    assert artifact["overall_score"] is None
    assert artifact["writes_to_baseline"] is False
    assert artifact["writes_to_negative_controls"] is False


def test_manual_only_stub_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "../../scripts/real_llm_eval_adapter_stub.py",
        "../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json",
        "../../eval/baseline.json",
        "../../eval/negative_controls.json",
        "Slice3-real-llm-eval-adapter-design-v0.md",
        "Slice2-eval-quality-gate.md",
        "默认关闭",
        "只读 baseline/negative controls",
        "不读取环境变量",
        "不读取 API key",
        "不调用真实 LLM",
        "不导入真实 provider SDK",
        "quality gate 默认不调用",
        "scenario_count=12",
        "fixture_count=7",
    ]
    for term in required_terms:
        assert term in document


def test_manual_only_stub_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Real LLM Eval Adapter Manual-Only Stub v0" in docs_index
    assert "current/Slice3-real-llm-eval-adapter-manual-only-stub-v0.md" in docs_index
