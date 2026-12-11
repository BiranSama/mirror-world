from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = REPO_ROOT / "docs" / "current" / "Slice3-eval-runtime-bridge.md"


def test_slice3_eval_runtime_bridge_doc_explains_metadata_fields() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_fields = [
        "runtime_bridge",
        "agent_service_memory_prompt_v0",
        "used",
        "scope",
        "agent_id",
        "user_id",
        "memory_setup_count",
        "prompt_memory_lines",
        "manual_review",
        "diagnostics",
        "query_context",
        "retrieval_probe",
        "guardrail_diagnostics",
        "used_recent_history",
        "topic_shift_fallback",
        "filtered_history_count",
        "visible_history_count",
        "retrieval_query_source",
        "recent_history_messages",
        "effective_query",
        "included_terms",
        "exclusion_reason",
        "current_message_only_prompt_memory_lines",
        "effective_query_prompt_memory_lines",
        "probe_scope",
        "matched_memory_count",
        "configured_memory_count",
        "unmatched_memory_lines",
    ]
    for field in required_fields:
        assert field in document


def test_slice3_eval_runtime_bridge_doc_lists_expanded_memory_setup_coverage() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_scenarios = [
        "past_memory",
        "delayed_memory_recall",
        "long_memory_multi_turn",
        "similar_memory_interference",
    ]
    for scenario_id in required_scenarios:
        assert scenario_id in document

    assert "所有带 `memory_setup` 的正式场景" in document
    assert "逐轮读取 `turns[*].runtime_bridge.prompt_memory_lines`" in document


def test_slice3_eval_runtime_bridge_doc_states_retrieval_only_boundary() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_boundary_terms = [
        "retrieval_path_only",
        "MemoryStore -> AgentService._build_prompt -> MemoryStream.retrieve",
        "不等价于真实 LLM 生成质量",
        "不等价于真实产品评审",
        "不评估真实模型回复质量",
    ]
    for term in required_boundary_terms:
        assert term in document


def test_slice3_eval_runtime_bridge_doc_updates_manual_review_guidance() -> None:
    document = DOC.read_text(encoding="utf-8")

    guidance_terms = [
        "如何阅读 prompt_memory_lines",
        "如何阅读 manual_review",
        "如何阅读 diagnostics",
        "needs_review",
        "relevant memories are missing",
        "unrelated memories dominate",
        "失败诊断",
    ]
    for term in guidance_terms:
        assert term in document


def test_slice3_eval_runtime_bridge_doc_records_diagnostics_tuning() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Memory Retrieval Diagnostics Tuning",
        "query_anchor_too_weak",
        "long_memory_multi_turn 第 3 轮",
        "current_message",
        "preceding turn context",
        "明确保留 `needs_review`",
    ]
    for term in required_terms:
        assert term in document


def test_slice3_eval_runtime_bridge_doc_records_query_context_metadata() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Eval Query Context Metadata",
        "query_context.strategy",
        "current_message_plus_recent_history_eval_metadata_v0",
        "query_context.current_message",
        "query_context.recent_history_messages",
        "query_context.effective_query",
        "query_context.included_terms",
        "query_context.exclusion_reason",
        "eval-only metadata",
        "不改产品运行时行为",
        "不等价于真实 LLM 生成质量",
    ]
    for term in required_terms:
        assert term in document


def test_slice3_eval_runtime_bridge_doc_records_retrieval_probe_metadata() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Eval Query Context Retrieval Probe v0",
        "retrieval_probe",
        "current_message_only_prompt_memory_lines",
        "effective_query_prompt_memory_lines",
        "changed",
        "eval_only_retrieval_probe",
        "eval-only retrieval probe",
        "long_memory_multi_turn 第 3 轮",
        "正式 `runtime_bridge.prompt_memory_lines`",
        "不改 judge 分数",
        "不迁入产品运行时",
        "eval_only_metadata_not_real_llm_generation_quality",
    ]
    for term in required_terms:
        assert term in document


def test_slice3_eval_runtime_bridge_doc_records_recent_history_runtime_hook() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Recent History Retrieval Runtime Hook v0",
        "真实 `AgentService._build_prompt -> MemoryStream.retrieve` 路径",
        "current_message + recent visible history",
        "long_memory_multi_turn 第 3 轮",
        "正式 `runtime_bridge.prompt_memory_lines` 已能召回“小黑/挑食”记忆",
        "不暴露 retrieval query",
        "REST response",
        "WebSocket event",
    ]
    for term in required_terms:
        assert term in document

    obsolete_terms = [
        "真实 bridge 检索仍只使用 current message",
        "正式 `runtime_bridge.prompt_memory_lines` 仍为空",
    ]
    for term in obsolete_terms:
        assert term not in document


def test_slice3_eval_runtime_bridge_doc_records_retrieval_window_guardrails() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Retrieval Window Guardrails v0",
        "history window",
        "最近 1-2 轮",
        "过滤空消息",
        "非 user/agent 可见消息",
        "topic shift",
        "current_message only",
        "long_memory_multi_turn",
        "similar_memory_interference",
    ]
    for term in required_terms:
        assert term in document


def test_slice3_eval_runtime_bridge_doc_records_guardrail_diagnostics_metadata() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Retrieval Diagnostics Guardrail Metadata v0",
        "runtime_bridge.guardrail_diagnostics.used_recent_history",
        "runtime_bridge.guardrail_diagnostics.topic_shift_fallback",
        "runtime_bridge.guardrail_diagnostics.filtered_history_count",
        "runtime_bridge.guardrail_diagnostics.visible_history_count",
        "runtime_bridge.guardrail_diagnostics.retrieval_query_source",
        "eval/runtime_bridge",
        "不暴露给 REST response",
        "不暴露给 WebSocket event",
    ]
    for term in required_terms:
        assert term in document


def test_slice3_eval_runtime_bridge_doc_preserves_eval_boundaries() -> None:
    document = DOC.read_text(encoding="utf-8")

    preserved_boundaries = [
        "slice2-scenario-gap-expansion-v0",
        "scenario_count: 12",
        "fake-local-v0",
        "不接真实 LLM",
        "不新增场景数量",
        "不暴露 retrieval query",
        "scripts/eval_quality_gate.py --json",
    ]
    for boundary in preserved_boundaries:
        assert boundary in document


def test_slice3_eval_runtime_bridge_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Eval Runtime Bridge" in docs_index
    assert "current/Slice3-eval-runtime-bridge.md" in docs_index
