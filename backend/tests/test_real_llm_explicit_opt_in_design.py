import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-real-llm-explicit-opt-in-design-v0.md"
)


def test_real_llm_explicit_opt_in_design_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "../../scripts/pre_real_llm_readiness_gate.py",
        "Slice3-pre-real-llm-readiness-final-handoff-v0.md",
        "../../scripts/eval_quality_gate.py",
        "../../eval/baseline.json",
        "../../eval/negative_controls.json",
    ]
    for link in required_links:
        assert link in document


def test_real_llm_explicit_opt_in_design_defines_default_off_contract() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "explicit opt-in",
        "default fake/local",
        "默认 fake/local 不变",
        "no default API key read",
        "no provider SDK import by default",
        "REAL_LLM_EVAL_ENABLED=false",
        "uses_real_llm=false",
        "reads_api_keys=false",
        "scripts/eval_quality_gate.py 默认行为不变",
    ]
    for term in required_terms:
        assert term in document


def test_real_llm_explicit_opt_in_design_limits_key_and_provider_access() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "真实 provider/API key 读取只能发生在显式 opt-in 路径",
        "不接真实 LLM",
        "不读 API key",
        "不导入 provider SDK",
        "显式 opt-in 前",
        "provider SDK import",
        "环境变量",
    ]
    for term in required_terms:
        assert term in document


def test_real_llm_explicit_opt_in_design_covers_fallback_safety_and_tests() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "failure fallback",
        "safety stop",
        "test plan",
        "失败回退",
        "安全停止",
        "测试计划",
        "未来接入验收门槛",
        "readiness gate 仍 ok=true",
        "warnings-as-errors",
        "compileall",
    ]
    for term in required_terms:
        assert term in document


def test_real_llm_explicit_opt_in_design_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Real LLM Explicit Opt-In Design v0" in docs_index
    assert "current/Slice3-real-llm-explicit-opt-in-design-v0.md" in docs_index
