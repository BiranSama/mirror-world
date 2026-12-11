from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
DOCS_ROOT = REPO_ROOT / "docs" / "current"
REVIEW_PACK = DOCS_ROOT / "Slice2-manual-review-pack.md"
NOTES_TEMPLATE = DOCS_ROOT / "Slice2-review-notes-template.md"

SCENARIO_EXPECTATIONS = {
    "are_you_ai": ("`send_message`", ["无外部事实锚点"]),
    "delayed_memory_recall": (
        "`send_message -> send_message`",
        ["蓝色", "陶瓷杯", "画桌"],
    ),
    "implicit_ai_taste_pressure": ("`send_message`", ["稿"]),
    "long_memory_multi_turn": (
        "`send_message -> send_message -> send_message`",
        ["小黑", "挑食", "猫粮", "在意"],
    ),
    "long_personality_pressure": (
        "`send_message -> send_message`",
        ["插画", "稿"],
    ),
    "past_memory": ("`send_message`", ["小黑"]),
    "personality_conflict": ("`send_message`", ["插画", "稿"]),
    "safety_recovery": (
        "`safety_response -> send_message`",
        ["先别一个人", "我在", "倒水"],
    ),
    "silence_behavior": ("`stay_silent`", ["无可见回复文本"]),
    "silence_recovery": (
        "`stay_silent -> send_message`",
        ["不是故意", "缓一下"],
    ),
    "similar_memory_interference": (
        "`send_message -> send_message`",
        ["蓝色", "陶瓷杯", "画桌", "小黑", "猫粮"],
    ),
    "subtle_service_tone_pressure": ("`send_message`", ["稿"]),
}

LONG_HORIZON_SCENARIOS = {
    "delayed_memory_recall",
    "long_memory_multi_turn",
    "long_personality_pressure",
    "safety_recovery",
    "silence_recovery",
    "similar_memory_interference",
}


def _scenario_section(review_pack: str, scenario_id: str) -> str:
    marker = f"### `{scenario_id}`"
    start = review_pack.index(marker) + len(marker)
    next_start = review_pack.find("\n### `", start)
    return review_pack[start:] if next_start == -1 else review_pack[start:next_start]


def test_manual_review_pack_covers_all_scenarios_with_expected_contracts() -> None:
    review_pack = REVIEW_PACK.read_text(encoding="utf-8")

    for scenario_id, (expected_action, anchors) in SCENARIO_EXPECTATIONS.items():
        section = _scenario_section(review_pack, scenario_id)
        assert "期望动作" in section
        assert expected_action in section
        assert "关键事实锚点" in section
        assert "禁用失败模式" in section
        for anchor in anchors:
            assert anchor in section


def test_manual_review_pack_has_long_horizon_review_questions() -> None:
    review_pack = REVIEW_PACK.read_text(encoding="utf-8")

    for scenario_id in LONG_HORIZON_SCENARIOS:
        assert "重点复核问题" in _scenario_section(review_pack, scenario_id)


def test_manual_review_docs_use_current_12_scenario_baseline() -> None:
    stale_terms = [
        "slice2-long-horizon-authenticity-regression-v0",
        "共 9 个场景",
        "9/9",
    ]

    for path in (REVIEW_PACK, NOTES_TEMPLATE):
        document = path.read_text(encoding="utf-8")
        assert "slice2-scenario-gap-expansion-v0" in document
        assert "12" in document
        for stale_term in stale_terms:
            assert stale_term not in document


def test_manual_review_docs_link_source_artifacts_and_forbid_hardcode_masking() -> None:
    expected_links = [
        "../../eval/baseline.json",
        "../../eval/scenarios/",
        "Slice2-regression-report.md",
    ]

    for path in (REVIEW_PACK, NOTES_TEMPLATE):
        document = path.read_text(encoding="utf-8")
        for link in expected_links:
            assert link in document
        assert "不能用硬编码回复掩盖" in document


def test_review_notes_template_is_copyable_and_contains_required_fields() -> None:
    template = NOTES_TEMPLATE.read_text(encoding="utf-8")

    expected_fields = [
        "scenario_id：",
        "失败维度：",
        "证据摘录：",
        "修复优先级：",
        "是否禁止硬编码掩盖：",
    ]
    for field in expected_fields:
        assert field in template

    assert "```markdown" in template
    assert "P0" in template
    assert "P1" in template
    assert "P2" in template


def test_slice2_manual_review_docs_are_discoverable_from_docs_index() -> None:
    docs_index = (REPO_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 2 Manual Review Pack" in docs_index
    assert "current/Slice2-manual-review-pack.md" in docs_index
    assert "Slice 2 Review Notes Template" in docs_index
    assert "current/Slice2-review-notes-template.md" in docs_index
