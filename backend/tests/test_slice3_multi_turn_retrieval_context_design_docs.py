from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = REPO_ROOT / "docs" / "current" / "Slice3-multi-turn-retrieval-context-design.md"


def test_multi_turn_retrieval_context_design_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "[Slice3-eval-runtime-bridge.md](Slice3-eval-runtime-bridge.md)",
        "[../../eval/baseline.json](../../eval/baseline.json)",
        "[../../eval/scenarios/long_memory_multi_turn.json](../../eval/scenarios/long_memory_multi_turn.json)",
    ]
    for link in required_links:
        assert link in document


def test_design_doc_names_the_query_anchor_gap_context() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "long_memory_multi_turn 第 3 轮",
        "你觉得我是不是太紧张它了？",
        "用户之前说自己的猫叫小黑，而且最近有点挑食。",
        "query_anchor_too_weak",
        "anchor_overlap",
        "overlap_terms: []",
        "needs_review",
    ]
    for term in required_terms:
        assert term in document


def test_design_doc_compares_all_required_options_and_impact_dimensions() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_options = [
        "只用 current_message",
        "current_message + recent conversation history",
        "deterministic query rewriting",
        "调整 memory_setup wording",
    ]
    required_dimensions = [
        "真实性",
        "有限视角",
        "AI 味",
        "可测试性",
        "产品运行时风险",
    ]
    for option in required_options:
        assert option in document
    for dimension in required_dimensions:
        assert dimension in document


def test_design_doc_gives_recommendation_and_rejections() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "推荐方案",
        "不推荐方案",
        "推荐：current_message + recent conversation history",
        "不推荐：只用 current_message",
        "不推荐：直接调整 memory_setup wording",
        "暂不推荐：deterministic query rewriting",
    ]
    for term in required_terms:
        assert term in document


def test_design_doc_preserves_non_implementation_boundaries() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_boundaries = [
        "不改产品运行时行为",
        "不实现真实检索改动",
        "不接真实 LLM",
        "不新增真实 LLM judge",
        "不做前端",
        "不做多角色",
        "不新增场景数量",
        "deterministic eval",
    ]
    for boundary in required_boundaries:
        assert boundary in document


def test_design_doc_tracks_eval_query_context_metadata_followup() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Eval Query Context Metadata v0",
        "query_context",
        "current_message_plus_recent_history_eval_metadata_v0",
        "recent_history_messages",
        "effective_query",
        "included_terms",
        "eval-only metadata",
        "不迁入产品运行时",
        "不代表真实 LLM 生成质量",
    ]
    for term in required_terms:
        assert term in document


def test_design_doc_tracks_eval_query_context_retrieval_probe_followup() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Eval Query Context Retrieval Probe v0",
        "retrieval_probe",
        "current_message_only_prompt_memory_lines",
        "effective_query_prompt_memory_lines",
        "eval_only_retrieval_probe",
        "long_memory_multi_turn 第 3 轮",
        "正式 `prompt_memory_lines` 不变",
        "不改 judge 分数",
        "不迁入产品运行时",
        "不修改 fake/local 回复",
    ]
    for term in required_terms:
        assert term in document


def test_design_doc_tracks_recent_history_runtime_hook_followup() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Recent History Retrieval Runtime Hook v0",
        "current_message + recent visible history",
        "真实 retrieval path",
        "long_memory_multi_turn 第 3 轮",
        "正式 `prompt_memory_lines` 已能召回“小黑/挑食”记忆",
        "similar_memory_interference",
        "不暴露 retrieval query",
        "REST/WebSocket contract",
    ]
    for term in required_terms:
        assert term in document


def test_design_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Multi-Turn Retrieval Context Design" in docs_index
    assert "current/Slice3-multi-turn-retrieval-context-design.md" in docs_index
