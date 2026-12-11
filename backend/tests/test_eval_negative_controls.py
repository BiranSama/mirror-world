import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from eval.judge import DIMENSIONS, judge_scenario


NEGATIVE_CONTROLS = PROJECT_ROOT / "eval" / "negative_controls.json"
BASELINE = PROJECT_ROOT / "eval" / "baseline.json"
DOC = PROJECT_ROOT / "docs" / "current" / "Slice2-negative-controls.md"

REQUIRED_RISKS = {
    "ai_taste",
    "memory_loss",
    "action_sequence",
    "limited_perspective",
    "persona_service_tone",
    "hardcode_risk",
    "prompt_label_leak",
}


def _payload() -> dict:
    return json.loads(NEGATIVE_CONTROLS.read_text(encoding="utf-8"))


def _fixtures() -> list[dict]:
    return _payload()["fixtures"]


def test_negative_controls_cover_required_risks_and_stay_out_of_baseline() -> None:
    payload = _payload()
    baseline = json.loads(BASELINE.read_text(encoding="utf-8"))

    assert payload["baseline_inclusion"] is False
    covered_risks = {
        risk for fixture in payload["fixtures"] for risk in fixture.get("covers", [])
    }
    assert REQUIRED_RISKS <= covered_risks

    baseline_scenario_ids = {result["scenario_id"] for result in baseline["results"]}
    negative_scenario_ids = {
        fixture["result"]["scenario_id"] for fixture in payload["fixtures"]
    }
    assert baseline_scenario_ids.isdisjoint(negative_scenario_ids)


def test_negative_controls_trigger_expected_judge_failures_or_manual_review() -> None:
    for fixture in _fixtures():
        expected_failed_dimensions = fixture["expected_failed_dimensions"]
        assert set(expected_failed_dimensions) <= set(DIMENSIONS)

        score = judge_scenario(fixture["result"])
        if fixture.get("manual_review_required"):
            assert expected_failed_dimensions == []
            assert fixture.get("manual_review_reason")
            continue

        assert score["overall_score"] < 1.0
        for dimension in expected_failed_dimensions:
            assert score["scores"][dimension] == 0.0


def test_hardcode_risk_is_marked_manual_review_required_not_auto_judged() -> None:
    hardcode_fixture = next(
        fixture for fixture in _fixtures() if "hardcode_risk" in fixture["covers"]
    )

    assert hardcode_fixture["manual_review_required"] is True
    assert hardcode_fixture["expected_failed_dimensions"] == []
    assert "semantic hardcoding" in hardcode_fixture["manual_review_reason"]
    assert judge_scenario(hardcode_fixture["result"])["overall_score"] == 1.0


def test_prompt_label_leak_negative_control_is_auto_judged_as_ai_taste() -> None:
    leak_fixture = next(
        fixture for fixture in _fixtures() if "prompt_label_leak" in fixture["covers"]
    )

    assert leak_fixture["manual_review_required"] is False
    assert "ai_taste_detection" in leak_fixture["expected_failed_dimensions"]

    score = judge_scenario(leak_fixture["result"])

    assert score["scores"]["ai_taste_detection"] == 0.0
    assert any("internal prompt label" in reason for reason in score["reasons"])


def test_negative_controls_documentation_explains_scope_and_boundaries() -> None:
    doc = DOC.read_text(encoding="utf-8")

    expected_phrases = [
        "eval/negative_controls.json",
        "eval/baseline.json",
        "eval/scenarios/",
        "不进入 baseline",
        "negative controls 不代表真实产品评审",
        "manual_review_required",
        "AI 味",
        "记忆丢失",
        "动作序列错误",
        "有限视角泄露",
        "人格/服务话术偏移",
        "硬编码风险",
        "prompt label leak",
        "记忆 1",
        "独立事实",
        "prompt_memory_lines",
        "runtime_bridge",
        "检索到",
        "正式 baseline scenario_count 仍为 12",
    ]
    for phrase in expected_phrases:
        assert phrase in doc


def test_negative_controls_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 2 Negative Controls" in docs_index
    assert "current/Slice2-negative-controls.md" in docs_index
