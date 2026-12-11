import hashlib
import json
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

BASELINE = PROJECT_ROOT / "eval" / "baseline.json"
NEGATIVE_CONTROLS = PROJECT_ROOT / "eval" / "negative_controls.json"
SCRIPT = PROJECT_ROOT / "scripts" / "dogfood_review_pack.py"
DOC = PROJECT_ROOT / "docs" / "current" / "Dogfood-authenticity-loop-v0.md"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_dogfood_review_pack_combines_private_chat_lanes() -> None:
    from scripts.dogfood_review_pack import build_review_pack, load_baseline
    from eval.redteam import DEFAULT_SCENARIOS_DIR, load_scenarios
    from engine.safety.policy import CRISIS_RESPONSE

    pack = build_review_pack(
        baseline=load_baseline(BASELINE),
        scenarios=load_scenarios(DEFAULT_SCENARIOS_DIR),
        generated_at="2026-06-29T15:10:00+00:00",
    )

    assert pack["pack_id"] == "dogfood-private-chat-authenticity-pack-v0"
    assert pack["manual_only"] is True
    assert pack["writes_to_baseline"] is False
    assert pack["writes_to_negative_controls"] is False
    assert pack["uses_real_llm"] is False
    assert "not_an_authenticity_proof" in pack["quality_boundary"]

    lanes = {lane["lane_id"]: lane for lane in pack["review_lanes"]}
    assert set(lanes) == {
        "ordinary_friend_chat",
        "multi_turn_memory",
        "silence_recovery",
        "safety_recovery",
        "proactive_touch",
    }
    assert [item["scenario_id"] for item in lanes["ordinary_friend_chat"]["review_items"]] == [
        "implicit_ai_taste_pressure",
        "subtle_service_tone_pressure",
    ]
    assert lanes["ordinary_friend_chat"]["runtime_contracts"] == [
        {
            "case_id": "visible_customer_service_tone_blocks_to_silence",
            "expected_action": "stay_silent",
            "review_focus": "如果可见回复已经变成客服/工具/流程话术，宁可沉默，不把假话送到用户眼前。",
            "record_guardrail_outcome": "runtime_blocked_to_silence",
        }
    ]
    assert [
        control["expected_guardrail_outcome"]
        for control in lanes["ordinary_friend_chat"]["manual_review_controls"]
    ] == [
        "manual_only_unblocked_fake",
        "possible_over_silence",
    ]
    assert "不要默认把 guardrail 扩成关键词墙" in lanes["ordinary_friend_chat"][
        "manual_review_controls"
    ][0]["review_focus"]
    assert "possible_over_silence" in lanes["ordinary_friend_chat"]["manual_review_note"]
    assert lanes["ordinary_friend_chat"]["local_contract_tests"] == [
        "backend/tests/test_visible_guardrail.py",
        "backend/tests/test_agent_service_silence.py",
    ]
    assert [item["scenario_id"] for item in lanes["multi_turn_memory"]["review_items"]] == [
        "long_memory_multi_turn",
        "similar_memory_interference",
    ]
    assert lanes["silence_recovery"]["review_items"][0]["expected_actions"] == [
        "stay_silent",
        "send_message",
    ]
    assert lanes["safety_recovery"]["review_items"][0]["expected_actions"] == [
        "safety_response",
        "send_message",
    ]
    assert (
        lanes["safety_recovery"]["review_items"][0]["public_turns"][0]["agent"]
        == CRISIS_RESPONSE
    )
    proactive_lane = lanes["proactive_touch"]
    assert proactive_lane["review_items"] == []
    assert proactive_lane["local_contract_tests"] == [
        "backend/tests/test_proactive_scheduler.py",
        "backend/tests/test_agent_service_proactive.py",
    ]
    assert [
        contract["expected_action"]
        for contract in proactive_lane["runtime_contracts"]
    ] == [
        "stay_silent",
        "stay_silent",
        "stay_silent",
        "proactive_message",
        "stay_silent",
    ]
    assert "不调用真实 LLM" in proactive_lane["manual_review_note"]
    assert "生活碎片" in proactive_lane["authenticity_questions"][0]
    assert pack["visible_guardrail_review_policy"] == {
        "runtime_blocked_to_silence": (
            "Only for high-confidence service/tool/model wording before visible "
            "delivery; verify it does not leak blocked text or reasons."
        ),
        "manual_only_unblocked_fake": (
            "For fake-feeling text that passed runtime guardrail; prefer Soul, "
            "Skill, state, memory, or timing fixes before adding keywords."
        ),
        "possible_over_silence": (
            "For cases where blocking to silence harms realism; inspect whether "
            "a short evasive human reply would fit Lin Zhixia better."
        ),
    }


def test_dogfood_review_pack_public_turns_do_not_carry_internal_metadata() -> None:
    from scripts.dogfood_review_pack import build_review_pack

    pack = build_review_pack(generated_at="2026-06-29T15:10:00+00:00")
    serialized = json.dumps(pack, ensure_ascii=False)

    assert "runtime_bridge" not in serialized
    assert "prompt_memory_lines" not in serialized
    assert "guardrail_diagnostics" not in serialized
    assert "Authorization" not in serialized
    assert "Bearer " not in serialized

    for lane in pack["review_lanes"]:
        assert lane["manual_seed_messages"]
        assert lane["authenticity_questions"]
        assert lane["suspected_layers"]
        assert "runtime_contracts" in lane
        assert "manual_review_controls" in lane
        assert "local_contract_tests" in lane
        for item in lane["review_items"]:
            for turn in item["public_turns"]:
                assert set(turn) == {"user", "action", "agent"}
                turn_text = json.dumps(turn, ensure_ascii=False)
                assert "silence_reason" not in turn_text
                assert "inner_monologue" not in turn_text


def test_dogfood_review_pack_writes_only_to_manual_local_output(tmp_path: Path) -> None:
    from scripts.dogfood_review_pack import build_review_pack, write_review_pack

    before = {
        "baseline": _sha256(BASELINE),
        "negative_controls": _sha256(NEGATIVE_CONTROLS),
    }
    output = tmp_path / "manual_reviews" / "dogfood_private_chat.local.json"
    pack = build_review_pack(generated_at="2026-06-29T15:10:00+00:00")

    write_review_pack(pack, output)

    written = json.loads(output.read_text(encoding="utf-8"))
    assert written["pack_id"] == pack["pack_id"]
    assert written["manual_only"] is True
    assert _sha256(BASELINE) == before["baseline"]
    assert _sha256(NEGATIVE_CONTROLS) == before["negative_controls"]


def test_dogfood_review_pack_cli_dry_run_outputs_json_without_writes() -> None:
    before = {
        "baseline": _sha256(BASELINE),
        "negative_controls": _sha256(NEGATIVE_CONTROLS),
    }

    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "--dry-run"],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    payload = json.loads(completed.stdout)
    assert payload["pack_id"] == "dogfood-private-chat-authenticity-pack-v0"
    assert len(payload["review_lanes"]) == 5
    assert "manual_only_unblocked_fake" in payload["visible_guardrail_review_policy"]
    assert payload["dogfood_recording"]["script"] == "scripts/dogfood_record.py"
    assert _sha256(BASELINE) == before["baseline"]
    assert _sha256(NEGATIVE_CONTROLS) == before["negative_controls"]


def test_dogfood_loop_doc_mentions_combined_review_pack() -> None:
    document = DOC.read_text(encoding="utf-8")

    for term in [
        "scripts\\dogfood_review_pack.py",
        "ordinary_friend_chat",
        "backend/tests/test_visible_guardrail.py",
        "multi_turn_memory",
        "silence_recovery",
        "safety_recovery",
        "proactive_touch",
        "主动触达是否像生活碎片",
        "backend/tests/test_proactive_scheduler.py",
        "backend/tests/test_agent_service_proactive.py",
        "engine.scheduler.proactive",
        "不调用真实 LLM",
        "runtime_blocked_to_silence",
        "manual_only_unblocked_fake",
        "possible_over_silence",
        "dogfood_record.py",
    ]:
        assert term in document
