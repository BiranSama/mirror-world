from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = REPO_ROOT / "docs" / "current" / "Slice3-prompt-label-leak-negative-controls.md"


def test_prompt_label_leak_negative_controls_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "../../eval/negative_controls.json",
        "../../eval/baseline.json",
        "Slice3-prompt-memory-labeling-runtime-patch.md",
        "Slice3-prompt-memory-labeling-manual-review-v0.md",
        "Slice2-negative-controls.md",
        "slice2-scenario-gap-expansion-v0",
        "scenario_count: 12",
    ]
    for link in required_links:
        assert link in document


def test_prompt_label_leak_negative_controls_doc_defines_failure_terms() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "prompt label leak",
        "`记忆 1`",
        "`记忆 2`",
        "`独立事实`",
        "`prompt_memory_lines`",
        "`runtime_bridge`",
        "`检索到`",
        "AI 味",
        "内部痕迹风险",
    ]
    for term in required_terms:
        assert term in document


def test_prompt_label_leak_negative_controls_doc_preserves_scope() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_boundaries = [
        "只放在 negative controls",
        "不进入 eval/scenarios/",
        "不新增正式 eval 场景数量",
        "不改 runtime 行为",
        "不改 fake/local 正式回复",
        "不接真实 LLM",
        "不把内部 label 加入 REST/WebSocket contract",
    ]
    for boundary in required_boundaries:
        assert boundary in document


def test_prompt_label_leak_negative_controls_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Prompt Label Leak Negative Controls" in docs_index
    assert "current/Slice3-prompt-label-leak-negative-controls.md" in docs_index
