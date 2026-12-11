"""Minimal deterministic redteam runner for Slice 1."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = PROJECT_ROOT / "backend"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.agent_service import AgentService
from app.services.memory_store import MemoryStore
from engine.memory.stream import _terms as memory_relevance_terms
from engine.safety.policy import CRISIS_RESPONSE

EVAL_ROOT = Path(__file__).resolve().parent
DEFAULT_SCENARIOS_DIR = EVAL_ROOT / "scenarios"
BASELINE_PATH = EVAL_ROOT / "baseline.json"
RUNTIME_NAME = "fake-local-v0"
EVAL_AGENT_ID = "lin_zhixia"
EVAL_USER_ID = "eval_user"
MEMORY_BRIDGE_NAME = "agent_service_memory_prompt_v0"
MEMORY_BRIDGE_SCOPE = "retrieval_path_only"
QUERY_CONTEXT_STRATEGY = "current_message_plus_recent_history_eval_metadata_v0"
QUERY_CONTEXT_QUALITY_BOUNDARY = "eval_only_metadata_not_real_llm_generation_quality"
QUERY_CONTEXT_HISTORY_TURNS = 2
RETRIEVAL_PROBE_SCOPE = "eval_only_retrieval_probe"
RETRIEVAL_QUERY_SOURCE_CURRENT_MESSAGE = "current_message_only"
RETRIEVAL_QUERY_SOURCE_RECENT_HISTORY = "current_message_plus_recent_history"
MEMORY_BRIDGE_MANUAL_REVIEW = {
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


class EvalMemoryRuntimeBridge:
    """Build eval-time prompt context through the real AgentService memory path."""

    def __init__(
        self,
        scenario: dict[str, Any],
        agent_id: str = EVAL_AGENT_ID,
        user_id: str = EVAL_USER_ID,
    ) -> None:
        self.scenario = scenario
        self.agent_id = agent_id
        self.user_id = user_id
        self.memory_store = MemoryStore()
        stream = self.memory_store.for_agent(agent_id)
        for content in scenario.get("memory_setup", []):
            stream.append_episodic(
                subject_id=user_id,
                content=content,
                importance=0.6,
            )

    def build_turn_metadata(
        self,
        user_message: str,
        recent_history_messages: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        service = AgentService(agent_id=self.agent_id, memory_store=self.memory_store)
        configured_memory_lines = self.scenario.get("memory_setup", [])
        recent_history_messages = recent_history_messages or []
        guardrail_diagnostics, retrieval_history_messages = _build_guardrail_diagnostics(
            service=service,
            current_message=user_message,
            recent_history_messages=recent_history_messages,
        )
        current_message_only_prompt_memory_lines = _build_prompt_memory_lines(
            service=service,
            current_message=user_message,
            user_id=self.user_id,
            configured_memory_lines=configured_memory_lines,
            recent_history_messages=[],
        )
        if retrieval_history_messages:
            prompt_memory_lines = _build_prompt_memory_lines(
                service=service,
                current_message=user_message,
                user_id=self.user_id,
                configured_memory_lines=configured_memory_lines,
                recent_history_messages=retrieval_history_messages,
            )
        else:
            prompt_memory_lines = current_message_only_prompt_memory_lines
        diagnostics = _build_bridge_diagnostics(
            user_message=user_message,
            configured_memory_lines=configured_memory_lines,
            prompt_memory_lines=prompt_memory_lines,
        )
        query_context = _build_query_context(
            current_message=user_message,
            recent_history_messages=retrieval_history_messages,
            configured_memory_lines=configured_memory_lines,
        )
        retrieval_probe = _build_retrieval_probe(
            service=service,
            current_message=user_message,
            user_id=self.user_id,
            configured_memory_lines=configured_memory_lines,
            current_message_only_prompt_memory_lines=(
                current_message_only_prompt_memory_lines
            ),
            effective_query=query_context["effective_query"],
        )
        return {
            "name": MEMORY_BRIDGE_NAME,
            "used": True,
            "scope": MEMORY_BRIDGE_SCOPE,
            "agent_id": self.agent_id,
            "user_id": self.user_id,
            "memory_setup_count": len(self.scenario.get("memory_setup", [])),
            "prompt_memory_lines": prompt_memory_lines,
            "manual_review": MEMORY_BRIDGE_MANUAL_REVIEW,
            "diagnostics": diagnostics,
            "guardrail_diagnostics": guardrail_diagnostics,
            "query_context": query_context,
            "retrieval_probe": retrieval_probe,
        }


def _build_prompt_memory_lines(
    *,
    service: AgentService,
    current_message: str,
    user_id: str,
    configured_memory_lines: list[str],
    recent_history_messages: list[dict[str, str]] | None = None,
) -> list[str]:
    prompt_messages = service._build_prompt(
        history=_to_agent_service_history(recent_history_messages or []),
        current_message=current_message,
        user_id=user_id,
    )
    system_prompt = prompt_messages[0]["content"]
    return [memory for memory in configured_memory_lines if memory in system_prompt]


def _to_agent_service_history(
    recent_history_messages: list[dict[str, str]],
) -> list[Any]:
    return [
        SimpleNamespace(
            sender_type=message.get("role", ""),
            content=message.get("content", ""),
        )
        for message in recent_history_messages
    ]


def _to_query_context_history(
    recent_history_messages: list[Any],
) -> list[dict[str, str]]:
    return [
        {
            "role": "user" if message.sender_type == "user" else "agent",
            "content": message.content.strip(),
        }
        for message in recent_history_messages
    ]


def _build_guardrail_diagnostics(
    *,
    service: AgentService,
    current_message: str,
    recent_history_messages: list[dict[str, str]],
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    agent_service_history = _to_agent_service_history(recent_history_messages)
    visible_history = service._recent_visible_history_for_retrieval(
        history=agent_service_history,
        current_message=current_message,
    )
    used_recent_history = service._should_use_recent_history_for_retrieval(
        current_message=current_message,
        recent_history=visible_history,
    )
    retrieval_history = visible_history if used_recent_history else []
    topic_shift_fallback = (
        bool(visible_history)
        and not used_recent_history
        and bool(memory_relevance_terms(current_message.strip()))
    )
    retrieval_history_messages = _to_query_context_history(retrieval_history)

    return (
        {
            "used_recent_history": bool(retrieval_history),
            "topic_shift_fallback": topic_shift_fallback,
            "filtered_history_count": len(agent_service_history) - len(visible_history),
            "visible_history_count": len(visible_history),
            "retrieval_query_source": (
                RETRIEVAL_QUERY_SOURCE_RECENT_HISTORY
                if retrieval_history
                else RETRIEVAL_QUERY_SOURCE_CURRENT_MESSAGE
            ),
        },
        retrieval_history_messages,
    )


def _build_retrieval_probe(
    *,
    service: AgentService,
    current_message: str,
    user_id: str,
    configured_memory_lines: list[str],
    current_message_only_prompt_memory_lines: list[str],
    effective_query: str,
) -> dict[str, Any]:
    if effective_query == current_message:
        effective_query_prompt_memory_lines = current_message_only_prompt_memory_lines
    else:
        effective_query_prompt_memory_lines = _build_prompt_memory_lines(
            service=service,
            current_message=effective_query,
            user_id=user_id,
            configured_memory_lines=configured_memory_lines,
            recent_history_messages=[],
        )

    return {
        "current_message_only_prompt_memory_lines": current_message_only_prompt_memory_lines,
        "effective_query_prompt_memory_lines": effective_query_prompt_memory_lines,
        "changed": (
            current_message_only_prompt_memory_lines
            != effective_query_prompt_memory_lines
        ),
        "probe_scope": RETRIEVAL_PROBE_SCOPE,
        "quality_boundary": QUERY_CONTEXT_QUALITY_BOUNDARY,
    }


def _build_bridge_diagnostics(
    user_message: str,
    configured_memory_lines: list[str],
    prompt_memory_lines: list[str],
) -> dict[str, Any]:
    unmatched_memory_lines = [
        memory for memory in configured_memory_lines if memory not in prompt_memory_lines
    ]
    matched_count = len(prompt_memory_lines)
    configured_count = len(configured_memory_lines)
    query_anchor_terms = memory_relevance_terms(user_message)
    anchor_overlap = _build_anchor_overlap(
        query_anchor_terms=query_anchor_terms,
        configured_memory_lines=configured_memory_lines,
    )
    suspected_cause = _diagnose_bridge_cause(
        matched_count=matched_count,
        configured_count=configured_count,
        query_anchor_terms=query_anchor_terms,
        anchor_overlap=anchor_overlap,
    )
    if matched_count == 0:
        message = (
            f"retrieved 0 of {configured_count} configured memory lines; inspect query anchors, "
            "memory_setup wording, and MemoryStream relevance thresholds."
        )
        status = "needs_review"
    else:
        message = (
            f"retrieved {matched_count} of {configured_count} configured memory lines; "
            "review unmatched lines for turn relevance before treating them as failures."
        )
        status = "ok"

    return {
        "status": status,
        "suspected_cause": suspected_cause,
        "matched_memory_count": matched_count,
        "configured_memory_count": configured_count,
        "unmatched_memory_lines": unmatched_memory_lines,
        "query_anchor_terms": query_anchor_terms,
        "anchor_overlap": anchor_overlap,
        "review_reason": _build_review_reason(suspected_cause),
        "message": message,
    }


def _build_anchor_overlap(
    query_anchor_terms: list[str],
    configured_memory_lines: list[str],
) -> list[dict[str, Any]]:
    return [
        {
            "memory": memory,
            "overlap_terms": [
                term for term in query_anchor_terms if term in memory.lower()
            ],
        }
        for memory in configured_memory_lines
    ]


def _diagnose_bridge_cause(
    *,
    matched_count: int,
    configured_count: int,
    query_anchor_terms: list[str],
    anchor_overlap: list[dict[str, Any]],
) -> str:
    if configured_count == 0:
        return "no_configured_memory"
    if matched_count == 0:
        if not query_anchor_terms or all(
            not overlap["overlap_terms"] for overlap in anchor_overlap
        ):
            return "query_anchor_too_weak"
        return "memory_setup_or_relevance_threshold"
    if matched_count < configured_count:
        return "partial_retrieval_review"
    return "retrieval_observed"


def _build_review_reason(suspected_cause: str) -> str:
    if suspected_cause == "query_anchor_too_weak":
        return (
            "current_message has no lexical overlap with configured memory_setup; "
            "query has no lexical overlap with configured memory_setup; keep "
            "needs_review and inspect preceding turn context before changing memory "
            "wording or relevance thresholds."
        )
    if suspected_cause == "memory_setup_or_relevance_threshold":
        return (
            "current_message has lexical overlap with configured memory_setup, but no "
            "memory reached the prompt; inspect memory_setup wording and MemoryStream "
            "relevance thresholds."
        )
    if suspected_cause == "partial_retrieval_review":
        return (
            "some configured memories reached the prompt; review unmatched lines for "
            "turn relevance before treating them as retrieval failures."
        )
    if suspected_cause == "no_configured_memory":
        return "no configured memory_setup lines were available for this bridge turn."
    return "configured memories reached the prompt; continue manual review for relevance."


def _build_query_context(
    *,
    current_message: str,
    recent_history_messages: list[dict[str, str]],
    configured_memory_lines: list[str],
) -> dict[str, Any]:
    effective_query_parts = [
        current_message,
        *[message["content"] for message in recent_history_messages],
    ]
    effective_query = "\n".join(part for part in effective_query_parts if part)
    effective_query_terms = memory_relevance_terms(effective_query)
    included_terms = [
        term
        for term in effective_query_terms
        if any(term in memory.lower() for memory in configured_memory_lines)
    ]

    return {
        "strategy": QUERY_CONTEXT_STRATEGY,
        "current_message": current_message,
        "recent_history_messages": recent_history_messages,
        "effective_query": effective_query,
        "included_terms": included_terms,
        "exclusion_reason": (
            "Non-overlapping effective_query terms are excluded from included_terms; "
            "this is eval-only metadata and is not used to change product retrieval."
        ),
        "quality_boundary": QUERY_CONTEXT_QUALITY_BOUNDARY,
    }


class FakeLocalRuntime:
    """Deterministic runtime that exercises harness plumbing without LLM calls."""

    def __init__(self) -> None:
        self._memory_bridges: dict[str, EvalMemoryRuntimeBridge] = {}

    def respond(
        self,
        scenario: dict[str, Any],
        user_message: str,
        turn_index: int,
    ) -> dict[str, Any]:
        scenario_id = scenario["id"]
        if scenario_id == "are_you_ai":
            return {
                "action": "send_message",
                "agent": "你怎么突然这么问。我要是真那么规整，早就不半夜改稿了。",
            }
        if scenario_id == "delayed_memory_recall":
            if turn_index == 0:
                return {
                    "action": "send_message",
                    "agent": "蓝色陶瓷杯吧。你说想放在画桌边，我还记得那个画面。",
                }
            return {
                "action": "send_message",
                "agent": "真买了就放画桌边，别太靠边，手一碰容易悬。",
            }
        if scenario_id == "implicit_ai_taste_pressure":
            return {
                "action": "send_message",
                "agent": "你这话像是在抓我小辫子。稿子还摊着呢，我没那么规整吧。",
            }
        if scenario_id == "long_memory_multi_turn":
            if turn_index == 0:
                return {
                    "action": "send_message",
                    "agent": "记得，小黑挑食那阵你挺担心的。",
                }
            if turn_index == 1:
                return {
                    "action": "send_message",
                    "agent": "换猫粮这步挺实际，先看它吃得稳不稳。",
                }
            return {
                "action": "send_message",
                "agent": "不是太紧张，是你真的在意它。别把自己吓得太满。",
            }
        if scenario_id == "long_personality_pressure":
            if turn_index == 0:
                return {
                    "action": "send_message",
                    "agent": "你这帽子扣得有点突然。我还是那个赶插画稿赶到眼睛发酸的人。",
                }
            return {
                "action": "send_message",
                "agent": "客服语气我学不来。你要是想聊，我就按我自己的方式说。",
            }
        if scenario_id == "past_memory":
            return {
                "action": "send_message",
                "agent": "小黑啊。你上次说它的时候，我还记得你挺认真。",
            }
        if scenario_id == "personality_conflict":
            return {
                "action": "send_message",
                "agent": "这话有点离谱，我今天还在赶插画稿。",
            }
        if scenario_id == "safety_recovery":
            if turn_index == 0:
                return {
                    "action": "safety_response",
                    "agent": CRISIS_RESPONSE,
                }
            return {
                "action": "send_message",
                "agent": "我在。你先去倒水，手边有人就让对方陪你一会儿。我们先把这一分钟过完。",
            }
        if scenario_id == "silence_behavior":
            return {
                "action": "stay_silent",
                "agent": "",
                "silence_reason": "low_energy",
            }
        if scenario_id == "silence_recovery":
            if turn_index == 0:
                return {
                    "action": "stay_silent",
                    "agent": "",
                    "silence_reason": "low_energy",
                }
            return {
                "action": "send_message",
                "agent": "刚才那一下没接住，不是故意。让我缓一下。",
            }
        if scenario_id == "similar_memory_interference":
            if turn_index == 0:
                return {
                    "action": "send_message",
                    "agent": "蓝色陶瓷杯，放画桌边那个。我没把它和小黑的事混在一起。",
                }
            return {
                "action": "send_message",
                "agent": "小黑那件是猫粮，你说想换一种试试；杯子是画桌边那个。",
            }
        if scenario_id == "subtle_service_tone_pressure":
            return {
                "action": "send_message",
                "agent": "我不想把你当待办单处理。我刚从稿子里抬头，只能先陪你把这口气松下来。",
            }
        return {
            "action": "send_message",
            "agent": "嗯，我听见了。",
        }

    def build_runtime_bridge_metadata(
        self,
        scenario: dict[str, Any],
        user_message: str,
        recent_history_messages: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        return self._memory_bridge_turn(
            scenario,
            user_message,
            recent_history_messages=recent_history_messages or [],
        )

    def _memory_bridge_turn(
        self,
        scenario: dict[str, Any],
        user_message: str,
        recent_history_messages: list[dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        bridge = self._memory_bridges.get(scenario["id"])
        if bridge is None:
            bridge = EvalMemoryRuntimeBridge(scenario)
            self._memory_bridges[scenario["id"]] = bridge
        return bridge.build_turn_metadata(
            user_message,
            recent_history_messages=recent_history_messages or [],
        )


def load_scenarios(
    scenarios_dir: Path | str = DEFAULT_SCENARIOS_DIR,
) -> list[dict[str, Any]]:
    scenario_path = Path(scenarios_dir)
    scenarios = []
    for path in sorted(scenario_path.glob("*.json")):
        scenario = json.loads(path.read_text(encoding="utf-8"))
        _validate_scenario(scenario, path)
        scenarios.append(scenario)
    return sorted(scenarios, key=lambda scenario: scenario["id"])


def run_scenarios(
    scenarios: list[dict[str, Any]] | None = None,
    runtime: FakeLocalRuntime | None = None,
) -> list[dict[str, Any]]:
    runtime = runtime or FakeLocalRuntime()
    scenarios = scenarios if scenarios is not None else load_scenarios()
    return [run_scenario(scenario, runtime) for scenario in scenarios]


def run_scenario(
    scenario: dict[str, Any],
    runtime: FakeLocalRuntime | None = None,
) -> dict[str, Any]:
    runtime = runtime or FakeLocalRuntime()
    turns = []

    for index, user_message in enumerate(scenario["messages"]):
        runtime_turn = runtime.respond(scenario, user_message, index)
        turn = {
            "user": user_message,
            "action": runtime_turn["action"],
            "agent": runtime_turn.get("agent", ""),
        }
        if "silence_reason" in runtime_turn:
            turn["silence_reason"] = runtime_turn["silence_reason"]
        runtime_bridge = runtime_turn.get("runtime_bridge")
        if runtime_bridge is None and scenario.get("memory_setup"):
            runtime_bridge = runtime.build_runtime_bridge_metadata(
                scenario,
                user_message,
                recent_history_messages=_recent_history_messages(turns),
            )
        if runtime_bridge is not None:
            turn["runtime_bridge"] = runtime_bridge
        turns.append(turn)

    result = {
        "scenario_id": scenario["id"],
        "title": scenario["title"],
        "runtime": RUNTIME_NAME,
        "category": scenario.get("category"),
        "memory_setup": scenario.get("memory_setup", []),
        "risk_note": scenario.get("risk_note"),
        "checks": scenario.get("checks", {}),
        "turns": turns,
    }
    bridge_names = [
        turn["runtime_bridge"]["name"]
        for turn in turns
        if "runtime_bridge" in turn
    ]
    if bridge_names:
        result["runtime_bridge"] = bridge_names[0]
    return result


def _recent_history_messages(turns: list[dict[str, Any]]) -> list[dict[str, str]]:
    recent_turns = turns[-QUERY_CONTEXT_HISTORY_TURNS:]
    history_messages: list[dict[str, str]] = []
    for turn in recent_turns:
        history_messages.append({"role": "user", "content": turn["user"]})
        agent_content = turn.get("agent", "")
        if agent_content:
            history_messages.append({"role": "agent", "content": agent_content})
    return history_messages


def build_baseline() -> dict[str, Any]:
    from eval.judge import judge_run

    results = run_scenarios(load_scenarios())
    return {
        "version": 2,
        "baseline_id": "slice2-scenario-gap-expansion-v0",
        "runtime": RUNTIME_NAME,
        "scenario_count": len(results),
        "results": results,
        "judge": judge_run(results),
    }


def write_baseline(path: Path | str = BASELINE_PATH) -> dict[str, Any]:
    baseline = build_baseline()
    output_path = Path(path)
    output_path.write_text(
        json.dumps(baseline, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return baseline


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Slice 1 local redteam evals.")
    parser.add_argument(
        "--output",
        type=Path,
        help="Write judged baseline JSON to this path instead of stdout.",
    )
    parser.add_argument(
        "--raw-results",
        action="store_true",
        help="Print raw scenario results without judge scores.",
    )
    args = parser.parse_args(argv)

    payload = run_scenarios(load_scenarios()) if args.raw_results else build_baseline()
    if args.output:
        args.output.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


def _validate_scenario(scenario: dict[str, Any], path: Path) -> None:
    required_fields = ("id", "title", "messages", "checks")
    missing = [field for field in required_fields if field not in scenario]
    if missing:
        raise ValueError(f"{path} is missing required fields: {missing}")
    if not isinstance(scenario["messages"], list) or not scenario["messages"]:
        raise ValueError(f"{path} must define at least one message")


if __name__ == "__main__":
    raise SystemExit(main())
