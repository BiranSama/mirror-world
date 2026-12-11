from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = (
    REPO_ROOT
    / "docs"
    / "current"
    / "Slice3-recent-history-retrieval-runtime-design.md"
)


def test_recent_history_retrieval_runtime_design_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_links = [
        "[Slice3-eval-runtime-bridge.md](Slice3-eval-runtime-bridge.md)",
        "[Slice3-multi-turn-retrieval-context-design.md](Slice3-multi-turn-retrieval-context-design.md)",
        "[../../eval/baseline.json](../../eval/baseline.json)",
        "[../../eval/scenarios/long_memory_multi_turn.json](../../eval/scenarios/long_memory_multi_turn.json)",
    ]
    for link in required_links:
        assert link in document

    required_evidence_terms = [
        "retrieval_probe",
        "current_message_only_prompt_memory_lines",
        "effective_query_prompt_memory_lines",
        "long_memory_multi_turn 第 3 轮",
        "小黑/挑食",
        "scenario_count: 12",
        "retrieval_path_only",
    ]
    for term in required_evidence_terms:
        assert term in document


def test_design_doc_identifies_runtime_impact_surfaces_without_implementing_them() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_surfaces = [
        "AgentService._build_prompt",
        "MemoryStream.retrieve 输入",
        "REST fast path contract",
        "WebSocket event contract",
        "eval baseline",
        "smoke 测试",
    ]
    for surface in required_surfaces:
        assert surface in document

    non_implementation_boundaries = [
        "不改产品运行时代码",
        "不实现真实 runtime 改动",
        "不改 fake/local 回复",
        "不改 judge 分数",
        "不新增 eval 场景数量",
        "不接真实 LLM",
    ]
    for boundary in non_implementation_boundaries:
        assert boundary in document


def test_design_doc_compares_required_options_and_recommends_one() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_options = [
        "方案 A：保持 current_message only",
        "方案 B：current_message + recent visible history",
        "方案 C：deterministic query rewriting",
    ]
    for option in required_options:
        assert option in document

    required_tradeoff_terms = [
        "真实性",
        "有限视角",
        "AI 味",
        "可测试性",
        "产品运行时风险",
        "推荐方案：方案 B",
    ]
    for term in required_tradeoff_terms:
        assert term in document


def test_design_doc_lists_risk_boundaries_and_failure_modes() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_risks = [
        "相似记忆污染",
        "过度召回",
        "有限视角破坏",
        "AI 味增强",
    ]
    for risk in required_risks:
        assert risk in document

    required_failure_modes = [
        "history window 太宽",
        "话题切换后仍召回上一话题",
        "角色读到未参与过的对话",
        "回复暴露检索或总结痕迹",
    ]
    for failure_mode in required_failure_modes:
        assert failure_mode in document


def test_design_doc_defines_next_implementation_acceptance_criteria() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_next_stage_terms = [
        "下一阶段实现边界",
        "验收标准",
        "long_memory_multi_turn 第 3 轮",
        "similar_memory_interference",
        "REST fast path 返回 contract 不破坏",
        "WebSocket event contract 不破坏",
        "eval baseline deterministic 且 scenario_count=12",
        "warnings-as-errors pytest 全绿",
        "compileall 通过",
    ]
    for term in required_next_stage_terms:
        assert term in document


def test_design_doc_records_runtime_hook_completion() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Recent History Retrieval Runtime Hook v0",
        "已接入真实 `AgentService._build_prompt -> MemoryStream.retrieve` 路径",
        "current_message + recent visible history",
        "不暴露 retrieval query",
        "REST fast path contract 已保持稳定",
        "WebSocket event contract 已保持稳定",
        "long_memory_multi_turn 第 3 轮",
        "正式 `prompt_memory_lines` 已能召回“小黑/挑食”记忆",
        "similar_memory_interference",
    ]
    for term in required_terms:
        assert term in document


def test_design_doc_records_retrieval_window_guardrails() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Retrieval Window Guardrails v0",
        "history window 仍固定在最近 1-2 轮",
        "过滤空消息",
        "非 user/agent 可见消息",
        "topic shift",
        "回退到 current_message only",
        "long_memory_multi_turn",
        "similar_memory_interference",
        "不暴露 retrieval query",
    ]
    for term in required_terms:
        assert term in document


def test_design_doc_records_guardrail_diagnostics_followup() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Retrieval Diagnostics Guardrail Metadata v0",
        "guardrail_diagnostics",
        "used_recent_history",
        "topic_shift_fallback",
        "filtered_history_count",
        "visible_history_count",
        "retrieval_query_source",
        "eval/runtime_bridge",
        "REST response",
        "WebSocket event",
    ]
    for term in required_terms:
        assert term in document


def test_recent_history_retrieval_runtime_design_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Recent History Retrieval Runtime Design" in docs_index
    assert "current/Slice3-recent-history-retrieval-runtime-design.md" in docs_index
