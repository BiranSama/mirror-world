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
WRITER_SCRIPT = PROJECT_ROOT / "scripts" / "real_llm_provider_artifact_writer.py"
PREFLIGHT_SCRIPT = PROJECT_ROOT / "scripts" / "real_llm_provider_preflight.py"
DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-real-llm-provider-manual-review-artifact-writer-v0.md"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_artifact_writer_default_dry_run_returns_payload_without_writing(
    tmp_path: Path,
) -> None:
    from scripts.real_llm_provider_artifact_writer import run_artifact_writer

    summary = run_artifact_writer(
        enabled=True,
        provider="fake_provider_stub",
        model="stub-model-v0",
        output_dir=str(tmp_path),
    )

    artifact = summary["artifact"]

    assert summary["writer_id"] == (
        "slice3-real-llm-provider-manual-review-artifact-writer-v0"
    )
    assert summary["ok"] is True
    assert summary["dry_run"] is True
    assert summary["write_artifact"] is False
    assert summary["artifact_written"] is False
    assert summary["artifact_path"] is None
    assert list(tmp_path.iterdir()) == []
    assert artifact["schema_version"] == 1
    assert artifact["artifact_id"] == (
        "slice3-real-llm-provider-manual-review-artifact-v0"
    )
    assert artifact["manual_only"] is True
    assert artifact["preflight_id"] == "slice3-real-llm-provider-preflight-v0"
    assert artifact["provider"] == "fake_provider_stub"
    assert artifact["model"] == "stub-model-v0"
    assert artifact["status"] == "not_implemented"
    assert artifact["source_gate_summary"]["gate_id"] == (
        "slice3-real-llm-provider-boundary-source-gate-v0"
    )
    assert artifact["source_gate_summary"]["ok"] is True
    assert artifact["uses_real_llm"] is False
    assert artifact["reads_api_keys"] is False
    assert artifact["imports_provider_sdk"] is False
    assert artifact["calls_network"] is False
    assert artifact["writes_to_baseline"] is False
    assert artifact["writes_to_negative_controls"] is False


def test_artifact_writer_explicit_write_creates_deterministic_artifact(
    tmp_path: Path,
) -> None:
    from scripts.real_llm_provider_artifact_writer import (
        ARTIFACT_FILENAME,
        run_artifact_writer,
    )

    first = run_artifact_writer(
        enabled=True,
        provider="fake_provider_stub",
        model="stub-model-v0",
        output_dir=str(tmp_path),
        write_artifact=True,
    )
    artifact_path = tmp_path / ARTIFACT_FILENAME
    first_bytes = artifact_path.read_bytes()

    second = run_artifact_writer(
        enabled=True,
        provider="fake_provider_stub",
        model="stub-model-v0",
        output_dir=str(tmp_path),
        write_artifact=True,
    )

    assert first["ok"] is True
    assert first["dry_run"] is False
    assert first["artifact_written"] is True
    assert first["artifact_path"] == str(artifact_path)
    assert second["ok"] is True
    assert second["artifact_written"] is True
    assert artifact_path.read_bytes() == first_bytes
    assert json.loads(first_bytes) == first["artifact"] == second["artifact"]


def test_artifact_writer_missing_fields_fails_without_artifact(
    tmp_path: Path,
) -> None:
    from scripts.real_llm_provider_artifact_writer import run_artifact_writer

    summary = run_artifact_writer(
        enabled=True,
        output_dir=str(tmp_path),
        write_artifact=True,
    )

    assert summary["ok"] is False
    assert summary["status"] == "config_invalid"
    assert summary["artifact"] is None
    assert summary["artifact_written"] is False
    assert summary["artifact_path"] is None
    assert {error["code"] for error in summary["errors"]} == {
        "missing_provider",
        "missing_model",
    }
    assert list(tmp_path.iterdir()) == []


def test_artifact_writer_cli_default_and_explicit_write(tmp_path: Path) -> None:
    default_completed = subprocess.run(
        [
            sys.executable,
            str(WRITER_SCRIPT),
            "--json",
            "--enable-real-llm",
            "--provider",
            "fake_provider_stub",
            "--model",
            "stub-model-v0",
            "--output-dir",
            str(tmp_path),
        ],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    default_summary = json.loads(default_completed.stdout)

    write_completed = subprocess.run(
        [
            sys.executable,
            str(WRITER_SCRIPT),
            "--json",
            "--enable-real-llm",
            "--provider",
            "fake_provider_stub",
            "--model",
            "stub-model-v0",
            "--output-dir",
            str(tmp_path),
            "--write-artifact",
        ],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    write_summary = json.loads(write_completed.stdout)

    assert default_summary["artifact_written"] is False
    assert write_summary["artifact_written"] is True
    assert Path(write_summary["artifact_path"]).read_text(encoding="utf-8")


def test_preflight_write_artifact_flag_writes_only_when_explicit(tmp_path: Path) -> None:
    default_completed = subprocess.run(
        [
            sys.executable,
            str(PREFLIGHT_SCRIPT),
            "--json",
            "--enable-real-llm",
            "--provider",
            "fake_provider_stub",
            "--model",
            "stub-model-v0",
            "--output-dir",
            str(tmp_path),
        ],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    default_summary = json.loads(default_completed.stdout)
    assert default_summary.get("manual_review_artifact") is None
    assert list(tmp_path.iterdir()) == []

    write_completed = subprocess.run(
        [
            sys.executable,
            str(PREFLIGHT_SCRIPT),
            "--json",
            "--enable-real-llm",
            "--provider",
            "fake_provider_stub",
            "--model",
            "stub-model-v0",
            "--output-dir",
            str(tmp_path),
            "--write-artifact",
        ],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    write_summary = json.loads(write_completed.stdout)

    assert write_summary["ok"] is True
    assert write_summary["manual_review_artifact"]["artifact_written"] is True
    assert Path(write_summary["manual_review_artifact"]["artifact_path"]).is_file()


def test_preflight_missing_fields_with_write_flag_does_not_write(tmp_path: Path) -> None:
    completed = subprocess.run(
        [
            sys.executable,
            str(PREFLIGHT_SCRIPT),
            "--json",
            "--enable-real-llm",
            "--output-dir",
            str(tmp_path),
            "--write-artifact",
        ],
        cwd=PROJECT_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    summary = json.loads(completed.stdout)

    assert completed.returncode == 1
    assert summary["ok"] is False
    assert summary["manual_review_artifact"]["artifact_written"] is False
    assert summary["manual_review_artifact"]["artifact"] is None
    assert list(tmp_path.iterdir()) == []


def test_artifact_writer_does_not_modify_eval_assets(tmp_path: Path) -> None:
    from scripts.real_llm_provider_artifact_writer import run_artifact_writer

    before = {
        "baseline": _sha256(BASELINE),
        "negative_controls": _sha256(NEGATIVE_CONTROLS),
    }

    summary = run_artifact_writer(
        enabled=True,
        provider="fake_provider_stub",
        model="stub-model-v0",
        output_dir=str(tmp_path),
        write_artifact=True,
    )

    assert summary["ok"] is True
    assert _sha256(BASELINE) == before["baseline"]
    assert _sha256(NEGATIVE_CONTROLS) == before["negative_controls"]


def test_artifact_writer_is_not_in_eval_quality_gate_default_path() -> None:
    from scripts import eval_quality_gate

    summary = eval_quality_gate.run_gate(run_local_smoke_step=False)
    step_names = {step["name"] for step in summary["steps"]}

    assert step_names == {
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
    }
    assert "real_llm_provider_artifact_writer" not in step_names
    assert "manual_review_artifact_writer" not in step_names


def test_artifact_writer_is_inside_provider_source_gate_scope() -> None:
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
    assert "scripts/real_llm_provider_artifact_writer.py" in scanned_paths
    assert violations == []


def test_artifact_writer_source_has_no_env_key_provider_or_network_access() -> None:
    source = WRITER_SCRIPT.read_text(encoding="utf-8")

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


def test_artifact_writer_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "../../scripts/real_llm_provider_artifact_writer.py",
        "../../scripts/real_llm_provider_preflight.py",
        "../../scripts/real_llm_provider_boundary_source_gate.py",
        "../../scripts/eval_quality_gate.py",
        "Slice3-real-llm-provider-preflight-v0.md",
        "manual review artifact writer",
        "default dry-run",
        "--write-artifact",
        "eval/manual_reviews",
        "manual_only=true",
        "preflight_id",
        "source_gate summary",
        "fake_provider_stub",
        "not_implemented",
        "does not write baseline or negative controls",
        "does not enter eval_quality_gate default path",
        "uses_real_llm=false",
        "reads_api_keys=false",
        "imports_provider_sdk=false",
        "calls_network=false",
    ]
    for term in required_terms:
        assert term in document


def test_artifact_writer_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Real LLM Provider Manual Review Artifact Writer v0" in docs_index
    assert (
        "current/Slice3-real-llm-provider-manual-review-artifact-writer-v0.md"
        in docs_index
    )
