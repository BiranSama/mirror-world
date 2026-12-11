import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-openai-compatible-provider-manual-smoke-v0.md"
)
TEMPLATE = (
    PROJECT_ROOT
    / "eval"
    / "manual_reviews"
    / "openai_compatible_manual_smoke_template.json"
)
DOCS_INDEX = PROJECT_ROOT / "docs" / "README.md"


def test_openai_compatible_manual_smoke_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice3-runtime-custom-openai-compatible-provider-v0.md",
        "../../scripts/validate_startup_env.py",
        "../../backend/.env.example",
        "../../eval/manual_reviews/openai_compatible_manual_smoke_template.json",
        "人工 smoke 的前置条件",
        "backend/.env 配置",
        "startup env",
        "REST smoke",
        "WebSocket smoke",
        "人工记录",
    ]
    for term in required_terms:
        assert term in document


def test_openai_compatible_manual_smoke_doc_preserves_manual_boundaries() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "不写 eval/baseline.json",
        "不写 eval/negative_controls.json",
        "不进入 eval_quality_gate 默认路径",
        "不作为自动真实性评分",
        "不接 LLM judge",
        "不把 API key 写入仓库",
        "不实际调用真实 LLM",
        "本文件只定义人工流程",
    ]
    for term in required_terms:
        assert term in document


def test_openai_compatible_manual_smoke_template_is_manual_only_and_secret_free() -> None:
    payload = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    raw = TEMPLATE.read_text(encoding="utf-8").lower()

    assert payload == {
        "schema_version": 1,
        "artifact_id": "openai-compatible-provider-manual-smoke-template-v0",
        "manual_only": True,
        "provider": "openai_compatible",
        "model": None,
        "smoke_timestamp": None,
        "manual_observation": None,
        "failure_reason": None,
        "rollback_required": None,
        "reviewer_notes": [],
    }
    forbidden_fragments = [
        "api_key",
        "authorization",
        "bearer",
        "sk-",
        "your_",
        "secret",
        "password",
        "token",
    ]
    for fragment in forbidden_fragments:
        assert fragment not in raw


def test_openai_compatible_manual_smoke_doc_is_discoverable_from_docs_index() -> None:
    docs_index = DOCS_INDEX.read_text(encoding="utf-8")

    assert "Slice 3 OpenAI-Compatible Provider Manual Smoke v0" in docs_index
    assert "current/Slice3-openai-compatible-provider-manual-smoke-v0.md" in docs_index
