from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = REPO_ROOT / "docs" / "current" / "Slice3-prompt-memory-labeling-runtime-patch.md"


def test_prompt_memory_labeling_runtime_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "Slice3-retrieval-disambiguation-design.md",
        "Slice3-eval-runtime-bridge.md",
        "../../eval/baseline.json",
        "../../eval/scenarios/long_memory_multi_turn.json",
        "../../eval/scenarios/similar_memory_interference.json",
        "slice2-scenario-gap-expansion-v0",
        "scenario_count: 12",
    ]
    for link in required_links:
        assert link in document


def test_prompt_memory_labeling_runtime_doc_records_minimal_patch_shape() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "AgentService._build_system_prompt",
        "# 相关记忆",
        "记忆 1（独立事实）：",
        "记忆 2（独立事实）：",
        "保留原始 memory 内容",
        "不合并",
        "不改写事实",
    ]
    for term in required_terms:
        assert term in document


def test_prompt_memory_labeling_runtime_doc_preserves_retrieval_and_eval_boundaries() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_boundaries = [
        "不改变 MemoryStream.retrieve 排序",
        "不改变 retrieval query 构造",
        "不改变 relevance 阈值",
        "不新增 eval 场景数量",
        "不改 fake/local 回复",
        "不接真实 LLM",
        "不新增真实 LLM judge",
    ]
    for boundary in required_boundaries:
        assert boundary in document


def test_prompt_memory_labeling_runtime_doc_records_contract_non_leakage() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "REST response 不暴露",
        "WebSocket event 不暴露",
        "prompt_memory_lines",
        "runtime_bridge",
        "retrieval metadata",
        "内部 label",
        "用户端 contract",
    ]
    for term in required_terms:
        assert term in document


def test_prompt_memory_labeling_runtime_doc_records_eval_regression_points() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "long_memory_multi_turn",
        "小黑/挑食",
        "similar_memory_interference",
        "两条独立 memory lines",
        "杯子/画桌",
        "小黑/猫粮",
        "baseline deterministic",
    ]
    for term in required_terms:
        assert term in document


def test_prompt_memory_labeling_runtime_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Prompt Memory Labeling Runtime Patch" in docs_index
    assert "current/Slice3-prompt-memory-labeling-runtime-patch.md" in docs_index
