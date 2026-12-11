from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-openai-compatible-provider-manual-smoke-evidence-handoff-v0.md"
)
DOCS_INDEX = PROJECT_ROOT / "docs" / "README.md"


def test_openai_compatible_manual_smoke_evidence_handoff_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice3-runtime-custom-openai-compatible-provider-v0.md",
        "Slice3-openai-compatible-provider-manual-smoke-v0.md",
        "Slice3-openai-compatible-provider-manual-smoke-review-pack-v0.md",
        "../../eval/manual_reviews/openai_compatible_manual_smoke_template.json",
        "../../scripts/real_llm_provider_boundary_source_gate.py",
        "../../scripts/pre_real_llm_readiness_gate.py",
        "../../scripts/eval_quality_gate.py",
    ]
    for term in required_terms:
        assert term in document


def test_openai_compatible_manual_smoke_evidence_handoff_summarizes_gate_evidence() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "source gate",
        "slice3-real-llm-provider-boundary-source-gate-v0",
        "readiness gate",
        "slice3-pre-real-llm-readiness-gate-v0",
        "eval quality gate",
        "slice2-eval-quality-gate-v0",
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
    ]
    for term in required_terms:
        assert term in document


def test_openai_compatible_manual_smoke_evidence_handoff_preserves_boundaries() -> None:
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


def test_openai_compatible_manual_smoke_evidence_handoff_states_real_smoke_not_run() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "真实 smoke 尚未执行",
        "当前仍未实际调用真实 LLM",
        "manual smoke 只是一套人工流程",
        "不是自动质量证明",
        "不是产品真实性通过证明",
    ]
    for term in required_terms:
        assert term in document


def test_openai_compatible_manual_smoke_evidence_handoff_next_stage_checklist() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "下一阶段是否可以人工执行真实 smoke 的前置清单",
        "本地 backend/.env 已配置",
        "startup env validator 通过",
        "review pack 已阅读",
        "manual smoke 记录模板已复制",
        "回滚路径已准备",
        "source/readiness/eval gate 已重新通过",
    ]
    for term in required_terms:
        assert term in document


def test_openai_compatible_manual_smoke_evidence_handoff_is_discoverable() -> None:
    docs_index = DOCS_INDEX.read_text(encoding="utf-8")

    assert "Slice 3 OpenAI-Compatible Provider Manual Smoke Evidence Handoff v0" in docs_index
    assert (
        "current/Slice3-openai-compatible-provider-manual-smoke-evidence-handoff-v0.md"
        in docs_index
    )
