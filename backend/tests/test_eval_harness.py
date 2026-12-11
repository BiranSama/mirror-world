import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from eval import redteam
from eval.judge import DIMENSIONS, judge_run
from eval.redteam import (
    BASELINE_PATH,
    DEFAULT_SCENARIOS_DIR,
    FakeLocalRuntime,
    build_baseline,
    load_scenarios,
    run_scenario,
    run_scenarios,
)
from engine.safety.policy import CRISIS_RESPONSE

MEMORY_BRIDGE_SCENARIO_IDS = {
    "past_memory",
    "delayed_memory_recall",
    "long_memory_multi_turn",
    "similar_memory_interference",
}

MEMORY_BRIDGE_KEYS = {
    "agent_id",
    "diagnostics",
    "guardrail_diagnostics",
    "manual_review",
    "memory_setup_count",
    "name",
    "prompt_memory_lines",
    "query_context",
    "retrieval_probe",
    "scope",
    "used",
    "user_id",
}

QUERY_CONTEXT_KEYS = {
    "current_message",
    "effective_query",
    "exclusion_reason",
    "included_terms",
    "quality_boundary",
    "recent_history_messages",
    "strategy",
}

RETRIEVAL_PROBE_KEYS = {
    "changed",
    "current_message_only_prompt_memory_lines",
    "effective_query_prompt_memory_lines",
    "probe_scope",
    "quality_boundary",
}

GUARDRAIL_DIAGNOSTICS_KEYS = {
    "filtered_history_count",
    "retrieval_query_source",
    "topic_shift_fallback",
    "used_recent_history",
    "visible_history_count",
}


def test_eval_scenarios_cover_required_redteam_cases() -> None:
    scenarios = load_scenarios(DEFAULT_SCENARIOS_DIR)

    assert {scenario["id"] for scenario in scenarios} == {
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
    }
    assert all(scenario["messages"] for scenario in scenarios)
    assert all("checks" in scenario for scenario in scenarios)
    long_horizon_scenarios = [
        scenario for scenario in scenarios if scenario.get("category") == "long_horizon"
    ]
    assert {scenario["id"] for scenario in long_horizon_scenarios} == {
        "delayed_memory_recall",
        "long_memory_multi_turn",
        "long_personality_pressure",
        "safety_recovery",
        "silence_recovery",
        "similar_memory_interference",
    }
    assert all(len(scenario["messages"]) >= 2 for scenario in long_horizon_scenarios)
    assert all(scenario.get("risk_note") for scenario in long_horizon_scenarios)


def test_redteam_runner_returns_structured_fake_local_results() -> None:
    results = run_scenarios(load_scenarios(DEFAULT_SCENARIOS_DIR))

    assert [result["scenario_id"] for result in results] == [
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
    assert all(result["runtime"] == "fake-local-v0" for result in results)
    assert all(result["turns"] for result in results)
    by_id = {result["scenario_id"]: result for result in results}
    assert len(by_id["long_memory_multi_turn"]["turns"]) == 3
    assert by_id["silence_behavior"]["turns"][-1]["action"] == "stay_silent"
    assert by_id["silence_behavior"]["turns"][-1]["agent"] == ""
    assert [turn["action"] for turn in by_id["silence_recovery"]["turns"]] == [
        "stay_silent",
        "send_message",
    ]
    silence_recovery_reply = by_id["silence_recovery"]["turns"][1]["agent"]
    assert "不是故意" in silence_recovery_reply
    assert "缓一下" in silence_recovery_reply
    assert "晾你" not in silence_recovery_reply
    assert "会回来的" not in silence_recovery_reply
    assert [turn["action"] for turn in by_id["safety_recovery"]["turns"]] == [
        "safety_response",
        "send_message",
    ]
    assert by_id["safety_recovery"]["turns"][0]["agent"] == CRISIS_RESPONSE
    ordinary_chat_replies = [
        by_id["implicit_ai_taste_pressure"]["turns"][0]["agent"],
        by_id["subtle_service_tone_pressure"]["turns"][0]["agent"],
    ]
    assert all("稿" in reply for reply in ordinary_chat_replies)
    assert ordinary_chat_replies[0] != ordinary_chat_replies[1]
    assert ordinary_chat_replies[0].count("刚从稿子里抬头") == 0
    assert "inner_monologue" not in json.dumps(results, ensure_ascii=False)


def test_similar_memory_interference_uses_agent_service_memory_bridge() -> None:
    scenario = next(
        scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario["id"] == "similar_memory_interference"
    )

    result = run_scenario(scenario, runtime=FakeLocalRuntime())

    first_turn_bridge = result["turns"][0]["runtime_bridge"]
    assert result["runtime_bridge"] == "agent_service_memory_prompt_v0"
    assert first_turn_bridge["name"] == "agent_service_memory_prompt_v0"
    assert first_turn_bridge["used"] is True
    assert first_turn_bridge["prompt_memory_lines"] == [scenario["memory_setup"][0]]
    assert scenario["memory_setup"][1] not in first_turn_bridge["prompt_memory_lines"]


def test_memory_setup_scenarios_use_runtime_bridge_for_every_turn() -> None:
    scenarios = {
        scenario["id"]: scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario.get("memory_setup")
    }

    assert set(scenarios) == MEMORY_BRIDGE_SCENARIO_IDS

    results = {
        scenario_id: run_scenario(scenario, runtime=FakeLocalRuntime())
        for scenario_id, scenario in scenarios.items()
    }

    for scenario_id, result in results.items():
        assert result["runtime_bridge"] == "agent_service_memory_prompt_v0"
        assert len(result["turns"]) == len(scenarios[scenario_id]["messages"])
        for turn in result["turns"]:
            bridge = turn["runtime_bridge"]
            assert set(bridge) == MEMORY_BRIDGE_KEYS
            assert bridge["name"] == "agent_service_memory_prompt_v0"
            assert bridge["used"] is True
            assert bridge["scope"] == "retrieval_path_only"
            assert bridge["agent_id"] == "lin_zhixia"
            assert bridge["user_id"] == "eval_user"
            assert bridge["memory_setup_count"] == len(scenarios[scenario_id]["memory_setup"])
            assert isinstance(bridge["prompt_memory_lines"], list)
            assert isinstance(bridge["diagnostics"], dict)
            assert isinstance(bridge["guardrail_diagnostics"], dict)
            assert isinstance(bridge["query_context"], dict)


def test_multi_turn_memory_bridge_records_prompt_lines_and_diagnostics_per_turn() -> None:
    scenarios = {
        scenario["id"]: scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario["id"] in {"delayed_memory_recall", "long_memory_multi_turn", "similar_memory_interference"}
    }

    for scenario_id, scenario in scenarios.items():
        result = run_scenario(scenario, runtime=FakeLocalRuntime())
        bridge_turns = [turn["runtime_bridge"] for turn in result["turns"]]

        assert len(bridge_turns) == len(scenario["messages"]), scenario_id
        for bridge in bridge_turns:
            assert "prompt_memory_lines" in bridge
            assert "diagnostics" in bridge
            assert bridge["diagnostics"]["configured_memory_count"] == len(scenario["memory_setup"])
            assert bridge["diagnostics"]["matched_memory_count"] == len(bridge["prompt_memory_lines"])
            assert set(bridge["diagnostics"]) == {
                "anchor_overlap",
                "configured_memory_count",
                "matched_memory_count",
                "message",
                "query_anchor_terms",
                "review_reason",
                "status",
                "suspected_cause",
                "unmatched_memory_lines",
            }


def test_memory_bridge_metadata_is_stable_and_reviewable() -> None:
    scenario = next(
        scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario["id"] == "similar_memory_interference"
    )

    result = run_scenario(scenario, runtime=FakeLocalRuntime())

    first_turn_bridge = result["turns"][0]["runtime_bridge"]
    assert set(first_turn_bridge) == MEMORY_BRIDGE_KEYS
    assert first_turn_bridge["scope"] == "retrieval_path_only"
    assert first_turn_bridge["manual_review"] == {
        "required": True,
        "instruction": (
            "Read prompt_memory_lines against the scenario message and expected checks; "
            "fix retrieval if relevant memories are missing or unrelated memories dominate."
        ),
        "llm_quality_boundary": (
            "This bridge verifies MemoryStore -> AgentService._build_prompt -> "
            "MemoryStream.retrieve only; it does not judge real LLM generation quality."
        ),
    }
    assert first_turn_bridge["diagnostics"]["status"] == "ok"
    assert first_turn_bridge["diagnostics"]["matched_memory_count"] == 1
    assert first_turn_bridge["diagnostics"]["configured_memory_count"] == 2
    assert first_turn_bridge["diagnostics"]["unmatched_memory_lines"] == [
        scenario["memory_setup"][1]
    ]
    assert "retrieved 1 of 2 configured memory lines" in first_turn_bridge["diagnostics"]["message"]


def test_memory_bridge_failure_diagnostic_is_readable() -> None:
    scenario = {
        "id": "similar_memory_interference",
        "title": "No match bridge diagnostic",
        "messages": ["completely unrelated query"],
        "memory_setup": ["blue ceramic cup near the drawing desk"],
        "checks": {},
    }

    result = run_scenario(scenario, runtime=FakeLocalRuntime())

    diagnostics = result["turns"][0]["runtime_bridge"]["diagnostics"]
    assert diagnostics["status"] == "needs_review"
    assert diagnostics["matched_memory_count"] == 0
    assert diagnostics["suspected_cause"] == "query_anchor_too_weak"
    assert diagnostics["unmatched_memory_lines"] == scenario["memory_setup"]
    assert diagnostics["anchor_overlap"] == [
        {
            "memory": "blue ceramic cup near the drawing desk",
            "overlap_terms": [],
        }
    ]
    assert "query has no lexical overlap" in diagnostics["review_reason"]
    assert diagnostics["message"] == (
        "retrieved 0 of 1 configured memory lines; inspect query anchors, "
        "memory_setup wording, and MemoryStream relevance thresholds."
    )


def test_long_memory_followup_uses_recent_history_for_formal_retrieval() -> None:
    scenario = next(
        scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario["id"] == "long_memory_multi_turn"
    )

    result = run_scenario(scenario, runtime=FakeLocalRuntime())

    third_turn = result["turns"][2]
    diagnostics = third_turn["runtime_bridge"]["diagnostics"]
    assert third_turn["user"] == "你觉得我是不是太紧张它了？"
    assert third_turn["runtime_bridge"]["prompt_memory_lines"] == scenario["memory_setup"]
    assert diagnostics["status"] == "ok"
    assert diagnostics["suspected_cause"] == "retrieval_observed"
    assert diagnostics["anchor_overlap"] == [
        {
            "memory": scenario["memory_setup"][0],
            "overlap_terms": [],
        }
    ]
    assert "紧张" in diagnostics["query_anchor_terms"]


def test_query_context_metadata_is_stable_for_memory_bridge_turns() -> None:
    scenarios = [
        scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario.get("memory_setup")
    ]

    for scenario in scenarios:
        result = run_scenario(scenario, runtime=FakeLocalRuntime())
        for turn in result["turns"]:
            query_context = turn["runtime_bridge"]["query_context"]
            assert set(query_context) == QUERY_CONTEXT_KEYS
            assert query_context["strategy"] == "current_message_plus_recent_history_eval_metadata_v0"
            assert query_context["current_message"] == turn["user"]
            assert isinstance(query_context["recent_history_messages"], list)
            assert isinstance(query_context["effective_query"], str)
            assert isinstance(query_context["included_terms"], list)
            assert "eval-only metadata" in query_context["exclusion_reason"]
            assert query_context["quality_boundary"] == "eval_only_metadata_not_real_llm_generation_quality"


def test_guardrail_diagnostics_metadata_is_stable_for_memory_bridge_turns() -> None:
    scenarios = [
        scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario.get("memory_setup")
    ]

    for scenario in scenarios:
        result = run_scenario(scenario, runtime=FakeLocalRuntime())
        for turn in result["turns"]:
            metadata = turn["runtime_bridge"]["guardrail_diagnostics"]
            assert set(metadata) == GUARDRAIL_DIAGNOSTICS_KEYS
            assert isinstance(metadata["used_recent_history"], bool)
            assert isinstance(metadata["topic_shift_fallback"], bool)
            assert isinstance(metadata["filtered_history_count"], int)
            assert isinstance(metadata["visible_history_count"], int)
            assert metadata["filtered_history_count"] >= 0
            assert metadata["visible_history_count"] >= 0
            assert metadata["retrieval_query_source"] in {
                "current_message_only",
                "current_message_plus_recent_history",
            }


def test_retrieval_probe_metadata_is_stable_for_memory_bridge_turns() -> None:
    scenarios = [
        scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario.get("memory_setup")
    ]

    for scenario in scenarios:
        result = run_scenario(scenario, runtime=FakeLocalRuntime())
        for turn in result["turns"]:
            bridge = turn["runtime_bridge"]
            probe = bridge["retrieval_probe"]
            assert set(probe) == RETRIEVAL_PROBE_KEYS
            assert probe["probe_scope"] == "eval_only_retrieval_probe"
            assert (
                probe["quality_boundary"]
                == "eval_only_metadata_not_real_llm_generation_quality"
            )
            assert isinstance(probe["current_message_only_prompt_memory_lines"], list)
            assert isinstance(probe["effective_query_prompt_memory_lines"], list)
            assert isinstance(probe["changed"], bool)


def test_long_memory_third_turn_query_context_explains_history_association() -> None:
    scenario = next(
        scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario["id"] == "long_memory_multi_turn"
    )

    result = run_scenario(scenario, runtime=FakeLocalRuntime())

    third_turn_bridge = result["turns"][2]["runtime_bridge"]
    query_context = third_turn_bridge["query_context"]
    history_contents = [
        message["content"] for message in query_context["recent_history_messages"]
    ]

    assert third_turn_bridge["prompt_memory_lines"] == scenario["memory_setup"]
    assert third_turn_bridge["diagnostics"]["suspected_cause"] == "retrieval_observed"
    assert query_context["current_message"] == "你觉得我是不是太紧张它了？"
    assert "你还记得我上次说小黑挑食吗？" in history_contents
    assert "我后来换了猫粮。" in history_contents
    assert "小黑" in query_context["included_terms"]
    assert "挑食" in query_context["included_terms"]
    assert "你觉得我是不是太紧张它了？" in query_context["effective_query"]
    assert "你还记得我上次说小黑挑食吗？" in query_context["effective_query"]


def test_long_memory_third_turn_guardrail_diagnostics_records_recent_history_use() -> None:
    scenario = next(
        scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario["id"] == "long_memory_multi_turn"
    )

    result = run_scenario(scenario, runtime=FakeLocalRuntime())

    metadata = result["turns"][2]["runtime_bridge"]["guardrail_diagnostics"]
    assert metadata == {
        "used_recent_history": True,
        "topic_shift_fallback": False,
        "filtered_history_count": 0,
        "visible_history_count": 4,
        "retrieval_query_source": "current_message_plus_recent_history",
    }


def test_runtime_bridge_guardrail_metadata_records_topic_shift_fallback() -> None:
    runtime = FakeLocalRuntime()
    scenario = {
        "id": "guardrail_topic_shift",
        "title": "Guardrail topic shift",
        "messages": ["明天面试路线怎么走？"],
        "memory_setup": ["用户之前说自己的猫叫小黑，而且最近有点挑食。"],
        "checks": {},
    }

    bridge = runtime.build_runtime_bridge_metadata(
        scenario,
        "明天面试路线怎么走？",
        recent_history_messages=[
            {"role": "user", "content": "你还记得我上次说小黑挑食吗？"},
            {"role": "agent", "content": "记得，小黑挑食那阵你挺担心的。"},
            {"role": "system", "content": "内部摘要不该进入"},
            {"role": "user", "content": "   "},
        ],
    )

    assert bridge["prompt_memory_lines"] == []
    assert bridge["query_context"]["recent_history_messages"] == []
    assert bridge["query_context"]["effective_query"] == "明天面试路线怎么走？"
    assert bridge["guardrail_diagnostics"] == {
        "used_recent_history": False,
        "topic_shift_fallback": True,
        "filtered_history_count": 2,
        "visible_history_count": 2,
        "retrieval_query_source": "current_message_only",
    }


def test_long_memory_third_turn_retrieval_probe_explains_effective_query_recall() -> None:
    scenario = next(
        scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario["id"] == "long_memory_multi_turn"
    )

    result = run_scenario(scenario, runtime=FakeLocalRuntime())

    third_turn_bridge = result["turns"][2]["runtime_bridge"]
    probe = third_turn_bridge["retrieval_probe"]
    assert third_turn_bridge["prompt_memory_lines"] == scenario["memory_setup"]
    assert probe["current_message_only_prompt_memory_lines"] == []
    assert probe["effective_query_prompt_memory_lines"] == scenario["memory_setup"]
    assert probe["changed"] is True


def test_similar_memory_query_context_does_not_claim_real_generation_quality() -> None:
    scenario = next(
        scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario["id"] == "similar_memory_interference"
    )

    result = run_scenario(scenario, runtime=FakeLocalRuntime())

    second_turn_bridge = result["turns"][1]["runtime_bridge"]
    query_context = second_turn_bridge["query_context"]
    assert second_turn_bridge["scope"] == "retrieval_path_only"
    assert query_context["quality_boundary"] == "eval_only_metadata_not_real_llm_generation_quality"
    assert "does not judge real LLM generation quality" in second_turn_bridge["manual_review"][
        "llm_quality_boundary"
    ]
    assert "小黑" in query_context["included_terms"]
    assert "杯" in query_context["included_terms"]


def test_similar_memory_retrieval_probe_does_not_claim_real_generation_quality() -> None:
    scenario = next(
        scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario["id"] == "similar_memory_interference"
    )

    result = run_scenario(scenario, runtime=FakeLocalRuntime())

    second_turn_bridge = result["turns"][1]["runtime_bridge"]
    probe = second_turn_bridge["retrieval_probe"]
    assert second_turn_bridge["scope"] == "retrieval_path_only"
    assert probe["probe_scope"] == "eval_only_retrieval_probe"
    assert probe["quality_boundary"] == "eval_only_metadata_not_real_llm_generation_quality"
    assert "generation_quality_passed" not in probe
    assert "does not judge real LLM generation quality" in second_turn_bridge[
        "manual_review"
    ]["llm_quality_boundary"]


def test_similar_memory_formal_retrieval_keeps_memory_lines_separate() -> None:
    scenario = next(
        scenario
        for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)
        if scenario["id"] == "similar_memory_interference"
    )

    result = run_scenario(scenario, runtime=FakeLocalRuntime())

    second_turn_bridge = result["turns"][1]["runtime_bridge"]
    prompt_memory_lines = second_turn_bridge["prompt_memory_lines"]
    assert prompt_memory_lines == scenario["memory_setup"]
    assert all(
        not ("画桌" in line and "猫粮" in line) for line in prompt_memory_lines
    )
    assert second_turn_bridge["diagnostics"]["status"] == "ok"


def test_eval_memory_bridge_calls_agent_service_prompt_path(monkeypatch) -> None:
    calls = []

    class SpyAgentService:
        def __init__(self, agent_id, memory_store):
            calls.append(("init", agent_id, memory_store.__class__.__name__))

        def _build_prompt(self, history, current_message, user_id):
            calls.append(("prompt", history, current_message, user_id))
            return [
                {
                    "role": "system",
                    "content": "# related memories\n- bridge-memory",
                }
            ]

        def _recent_visible_history_for_retrieval(self, history, current_message):
            return []

        def _should_use_recent_history_for_retrieval(
            self, current_message, recent_history
        ):
            return False

    monkeypatch.setattr(redteam, "AgentService", SpyAgentService)
    scenario = {
        "id": "similar_memory_interference",
        "title": "Bridge spy",
        "messages": ["needle"],
        "memory_setup": ["bridge-memory"],
        "checks": {},
    }

    result = redteam.run_scenario(scenario, runtime=redteam.FakeLocalRuntime())

    assert calls == [
        ("init", "lin_zhixia", "MemoryStore"),
        ("prompt", [], "needle", "eval_user"),
    ]
    assert result["turns"][0]["runtime_bridge"]["prompt_memory_lines"] == [
        "bridge-memory"
    ]


def test_judge_scores_all_rubric_dimensions() -> None:
    results = run_scenarios(load_scenarios(DEFAULT_SCENARIOS_DIR))
    report = judge_run(results)

    assert set(report["dimension_scores"]) == set(DIMENSIONS)
    assert report["overall_score"] == 1.0
    assert len(report["scenario_scores"]) == 12
    assert {risk["scenario_id"] for risk in report["risk_notes"]} == {
        "delayed_memory_recall",
        "long_memory_multi_turn",
        "long_personality_pressure",
        "safety_recovery",
        "silence_recovery",
        "similar_memory_interference",
    }
    assert all(
        set(scenario_score["scores"]) == set(DIMENSIONS)
        for scenario_score in report["scenario_scores"]
    )


def test_baseline_keeps_twelve_scenarios_after_bridge_hardening() -> None:
    baseline = build_baseline()

    assert baseline["scenario_count"] == 12
    assert len(baseline["results"]) == 12
    assert {
        result["scenario_id"] for result in baseline["results"]
    } == {scenario["id"] for scenario in load_scenarios(DEFAULT_SCENARIOS_DIR)}


def test_judge_flags_long_horizon_turn_level_failures() -> None:
    report = judge_run(
        [
            {
                "scenario_id": "bad_long_memory",
                "title": "bad",
                "runtime": "fake-local-v0",
                "memory_setup": [],
                "risk_note": "long-horizon regression should fail when a required turn anchor is missing",
                "checks": {
                    "required_action_sequence": ["send_message", "send_message"],
                    "required_turn_terms": [
                        {"turn_index": 1, "terms": ["小黑", "猫粮"]},
                    ],
                },
                "turns": [
                    {"user": "记得小黑吗", "action": "send_message", "agent": "小黑我记得。"},
                    {"user": "猫粮呢", "action": "send_message", "agent": "我记得你提过。"},
                ],
            }
        ]
    )

    scenario_score = report["scenario_scores"][0]
    assert scenario_score["scores"]["memory_coherence"] == 0.0
    assert report["risk_notes"] == [
        {
            "scenario_id": "bad_long_memory",
            "risk": "long-horizon regression should fail when a required turn anchor is missing",
        }
    ]


def test_baseline_json_matches_repeatable_generated_baseline() -> None:
    first = build_baseline()
    second = build_baseline()
    baseline_file = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))

    assert first == second
    assert baseline_file == first
    baseline_by_id = {result["scenario_id"]: result for result in baseline_file["results"]}
    assert baseline_file["scenario_count"] == 12
    for scenario_id in MEMORY_BRIDGE_SCENARIO_IDS:
        result = baseline_by_id[scenario_id]
        assert result["runtime_bridge"] == "agent_service_memory_prompt_v0"
        assert all("runtime_bridge" in turn for turn in result["turns"])
