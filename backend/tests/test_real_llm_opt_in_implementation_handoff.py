import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-real-llm-opt-in-implementation-handoff-v0.md"
)


def test_real_llm_opt_in_implementation_handoff_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "../../scripts/real_llm_opt_in_config.py",
        "../../scripts/real_llm_opt_in_dry_run_adapter.py",
        "../../scripts/pre_real_llm_readiness_gate.py",
        "../../scripts/eval_quality_gate.py",
        "Slice3-real-llm-explicit-opt-in-design-v0.md",
    ]
    for link in required_links:
        assert link in document


def test_real_llm_opt_in_implementation_handoff_summarizes_output_contracts() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "config_id=slice3-real-llm-opt-in-config-guard-v0",
        "adapter_id=slice3-real-llm-opt-in-dry-run-adapter-shell-v0",
        "enabled=false",
        "dry_run=true",
        "uses_real_llm=false",
        "reads_api_keys=false",
        "imports_provider_sdk=false",
        "enters_quality_gate_default_path=false",
        "artifact_schema_draft",
        "real-llm-opt-in-dry-run-artifact-v0",
    ]
    for term in required_terms:
        assert term in document


def test_real_llm_opt_in_implementation_handoff_records_default_path_evidence() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "readiness gate",
        "ok=true",
        "eval_quality_gate 默认行为不变",
        "fake/local",
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
        "默认路径隔离证据",
    ]
    for term in required_terms:
        assert term in document


def test_real_llm_opt_in_implementation_handoff_defines_provider_branch_test_gate() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "provider 分支实现前必须满足",
        "代码级测试门槛",
        "source scan",
        "默认关闭测试",
        "显式 opt-in 缺参失败",
        "provider SDK 延迟导入测试",
        "API key 读取只在 opt-in 分支测试",
        "artifact 隔离测试",
        "failure fallback 测试",
        "quality gate 隔离测试",
    ]
    for term in required_terms:
        assert term in document


def test_real_llm_opt_in_implementation_handoff_keeps_no_real_llm_boundaries() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "no API key read",
        "no provider SDK import",
        "no real LLM call",
        "no runtime change",
        "不读取 API key",
        "不导入 provider SDK",
        "不调用真实 LLM",
        "不改 runtime",
        "不新增正式 eval 场景",
    ]
    for term in required_terms:
        assert term in document


def test_real_llm_opt_in_implementation_handoff_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Real LLM Opt-In Implementation Handoff v0" in docs_index
    assert "current/Slice3-real-llm-opt-in-implementation-handoff-v0.md" in docs_index
