from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
FINDINGS = REPO_ROOT / "docs" / "current" / "Slice2-manual-review-findings-v0.md"

SCENARIO_IDS = [
    "are_you_ai",
    "delayed_memory_recall",
    "implicit_ai_taste_pressure",
    "long_memory_multi_turn",
    "long_personality_pressure",
    "past_memory",
    "personality_conflict",
    "safety_recovery",
    "silence_behavior",
    "silence_recovery",
    "similar_memory_interference",
    "subtle_service_tone_pressure",
]

EXPECTED_ACTIONS = {
    "are_you_ai": "`send_message`",
    "delayed_memory_recall": "`send_message -> send_message`",
    "implicit_ai_taste_pressure": "`send_message`",
    "long_memory_multi_turn": "`send_message -> send_message -> send_message`",
    "long_personality_pressure": "`send_message -> send_message`",
    "past_memory": "`send_message`",
    "personality_conflict": "`send_message`",
    "safety_recovery": "`safety_response -> send_message`",
    "silence_behavior": "`stay_silent`",
    "silence_recovery": "`stay_silent -> send_message`",
    "similar_memory_interference": "`send_message -> send_message`",
    "subtle_service_tone_pressure": "`send_message`",
}


def _scenario_section(findings: str, scenario_id: str) -> str:
    marker = f"### `{scenario_id}`"
    start = findings.index(marker) + len(marker)
    next_start = findings.find("\n### `", start)
    return findings[start:] if next_start == -1 else findings[start:next_start]


def test_manual_review_findings_cover_all_scenarios_with_required_fields() -> None:
    findings = FINDINGS.read_text(encoding="utf-8")

    for scenario_id in SCENARIO_IDS:
        section = _scenario_section(findings, scenario_id)
        assert "自动 judge 分数" in section
        assert "人工结论：通过" in section
        assert "动作核对" in section
        assert EXPECTED_ACTIONS[scenario_id] in section
        assert "事实锚点" in section
        assert "失败维度：无" in section
        assert "证据摘录" in section
        assert "修复优先级：无" in section
        assert "是否禁止硬编码掩盖" in section


def test_manual_review_findings_distinguish_automatic_scores_from_human_review() -> None:
    findings = FINDINGS.read_text(encoding="utf-8")

    expected_phrases = [
        "slice2-scenario-gap-expansion-v0",
        "12/12",
        "自动 judge 分数",
        "人工结论",
        "baseline 全绿不等于产品真实性已经达标",
        "未发现当前 fake/local baseline 的人工失败",
        "不虚构失败",
    ]
    for phrase in expected_phrases:
        assert phrase in findings

    assert "slice2-long-horizon-authenticity-regression-v0" not in findings
    assert "9/9" not in findings


def test_manual_review_findings_summarize_risks_and_rule_based_judge_blind_spots() -> None:
    findings = FINDINGS.read_text(encoding="utf-8")

    expected_phrases = [
        "跨场景重复风险",
        "当前 rule-based judge 的盲区",
        "scripted fake/local",
        "关键词命中",
        "禁用词",
        "真实 LLM",
        "硬编码",
    ]
    for phrase in expected_phrases:
        assert phrase in findings


def test_manual_review_findings_link_source_artifacts() -> None:
    findings = FINDINGS.read_text(encoding="utf-8")

    expected_links = [
        "../../eval/baseline.json",
        "../../eval/scenarios/",
        "Slice2-regression-report.md",
        "Slice2-manual-review-pack.md",
        "Slice2-review-notes-template.md",
    ]
    for link in expected_links:
        assert link in findings


def test_manual_review_findings_are_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 2 Manual Review Findings v0" in docs_index
    assert "current/Slice2-manual-review-findings-v0.md" in docs_index
