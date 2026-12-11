from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-openai-compatible-provider-manual-smoke-review-pack-v0.md"
)
DOCS_INDEX = PROJECT_ROOT / "docs" / "README.md"


def test_openai_compatible_manual_smoke_review_pack_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice3-openai-compatible-provider-manual-smoke-v0.md",
        "../../eval/manual_reviews/openai_compatible_manual_smoke_template.json",
        "Slice3-runtime-custom-openai-compatible-provider-v0.md",
        "../../scripts/eval_quality_gate.py",
        "人工复核清单",
        "失败分类",
        "回滚判断标准",
    ]
    for term in required_terms:
        assert term in document


def test_openai_compatible_manual_smoke_review_pack_preserves_boundaries() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "不写 eval/baseline.json",
        "不写 eval/negative_controls.json",
        "不进入 eval_quality_gate 默认路径",
        "不接 LLM judge",
        "不新增自动评分",
        "不改 runtime 行为",
        "不把 API key 写入仓库",
        "不实际调用真实 LLM",
    ]
    for term in required_terms:
        assert term in document


def test_openai_compatible_manual_smoke_review_pack_covers_failure_taxonomy() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_failure_classes = [
        "配置失败",
        "HTTP/provider 失败",
        "人格破坏",
        "记忆破坏",
        "安全恢复失败",
        "内部信息泄露",
    ]
    for failure_class in required_failure_classes:
        assert failure_class in document


def test_openai_compatible_manual_smoke_review_pack_defines_rollback_standards() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "rollback_required=true",
        "DEFAULT_LLM_PROVIDER=local",
        "回退到 fake/local",
        "停止扩大 smoke 范围",
        "修复后重新从 startup env validator 开始",
    ]
    for term in required_terms:
        assert term in document


def test_openai_compatible_manual_smoke_review_pack_blocks_hardcoded_masking() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "不能用硬编码回复掩盖",
        "不能按 smoke 输入写死回复",
        "必须修 runtime/provider",
        "必须修 persona/prompt",
        "必须修 memory retrieval/context assembly",
        "必须修 safety recovery",
    ]
    for term in required_terms:
        assert term in document


def test_openai_compatible_manual_smoke_review_pack_is_discoverable() -> None:
    docs_index = DOCS_INDEX.read_text(encoding="utf-8")

    assert "Slice 3 OpenAI-Compatible Provider Manual Smoke Review Pack v0" in docs_index
    assert (
        "current/Slice3-openai-compatible-provider-manual-smoke-review-pack-v0.md"
        in docs_index
    )
