from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOC = REPO_ROOT / "docs" / "current" / "Slice3-retrieval-guardrail-manual-review-pack.md"


def test_slice3_guardrail_manual_review_pack_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "Slice 3 Retrieval Guardrail Manual Review Pack v0",
        "../../eval/baseline.json",
        "Slice3-eval-runtime-bridge.md",
        "Slice3-recent-history-retrieval-runtime-design.md",
        "guardrail_diagnostics",
        "slice2-scenario-gap-expansion-v0",
        "scenario_count: 12",
    ]
    for term in required_terms:
        assert term in document


def test_slice3_guardrail_manual_review_pack_covers_all_memory_setup_scenarios() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_scenarios = [
        "past_memory",
        "delayed_memory_recall",
        "long_memory_multi_turn",
        "similar_memory_interference",
    ]
    for scenario_id in required_scenarios:
        assert scenario_id in document
        assert f"../../eval/scenarios/{scenario_id}.json" in document


def test_slice3_guardrail_manual_review_pack_records_turn_level_guardrails() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_turn_rows = [
        "`past_memory` turn 0",
        "`delayed_memory_recall` turn 0",
        "`delayed_memory_recall` turn 1",
        "`long_memory_multi_turn` turn 0",
        "`long_memory_multi_turn` turn 1",
        "`long_memory_multi_turn` turn 2",
        "`similar_memory_interference` turn 0",
        "`similar_memory_interference` turn 1",
    ]
    for row in required_turn_rows:
        assert row in document

    required_guardrail_values = [
        "`used_recent_history=true`",
        "`used_recent_history=false`",
        "`topic_shift_fallback=true`",
        "`topic_shift_fallback=false`",
        "`retrieval_query_source=current_message_only`",
        "`retrieval_query_source=current_message_plus_recent_history`",
    ]
    for value in required_guardrail_values:
        assert value in document


def test_slice3_guardrail_manual_review_pack_prioritizes_fix_paths() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_guidance = [
        "真实检索风险",
        "合理 fallback",
        "不能通过改 fake/local 回复掩盖",
        "优先修正",
        "不要新增场景数量",
        "不接真实 LLM",
        "不改运行时行为",
    ]
    for term in required_guidance:
        assert term in document


def test_slice3_guardrail_manual_review_pack_is_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Retrieval Guardrail Manual Review Pack" in docs_index
    assert "current/Slice3-retrieval-guardrail-manual-review-pack.md" in docs_index
