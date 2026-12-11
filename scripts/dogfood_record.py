"""Create local dogfood authenticity records.

This script is intentionally manual-only. It records moments that felt fake
and maps them to the layer most likely to need product work.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = (
    PROJECT_ROOT
    / "eval"
    / "manual_reviews"
    / "dogfood_authenticity.local.jsonl"
)
ALLOWED_LAYERS = {
    "persona",
    "skill",
    "memory",
    "timing",
    "runtime",
    "safety",
    "provider",
    "ui",
    "unknown",
}
ALLOWED_GUARDRAIL_OUTCOMES = {
    "not_applicable",
    "runtime_blocked_to_silence",
    "manual_only_unblocked_fake",
    "possible_over_silence",
}
SECRET_MARKERS = (
    "api_key",
    "authorization:",
    "bearer ",
    "sk-",
    "token=",
    "llm_api_key",
    "openai_api_key",
    "anthropic_api_key",
)


def build_record(args: argparse.Namespace) -> dict[str, Any]:
    layer = args.layer.strip().lower()
    if layer not in ALLOWED_LAYERS:
        allowed = ", ".join(sorted(ALLOWED_LAYERS))
        raise ValueError(f"layer must be one of: {allowed}")

    guardrail_outcome = (
        getattr(args, "guardrail_outcome", "not_applicable").strip().lower()
    )
    if guardrail_outcome not in ALLOWED_GUARDRAIL_OUTCOMES:
        allowed = ", ".join(sorted(ALLOWED_GUARDRAIL_OUTCOMES))
        raise ValueError(f"guardrail_outcome must be one of: {allowed}")

    record = {
        "record_id": args.record_id,
        "recorded_at": args.recorded_at
        or datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "manual_only": True,
        "writes_to_baseline": False,
        "writes_to_negative_controls": False,
        "agent_id": args.agent_id,
        "conversation_id": args.conversation_id,
        "fake_moment": args.fake_moment,
        "why_it_felt_fake": args.why_it_felt_fake,
        "product_principle": args.product_principle,
        "suspected_layer": layer,
        "guardrail_outcome": guardrail_outcome,
        "proposed_change": args.proposed_change,
        "next_verification": args.next_verification,
        "severity": args.severity,
    }
    _reject_secret_like_text(record)
    return record


def append_record(record: dict[str, Any], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True))
        handle.write("\n")


def _reject_secret_like_text(record: dict[str, Any]) -> None:
    serialized = json.dumps(record, ensure_ascii=False).lower()
    for marker in SECRET_MARKERS:
        if marker in serialized:
            raise ValueError(
                "record looks like it may contain a secret or Authorization header"
            )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Append a local dogfood authenticity finding."
    )
    parser.add_argument("--record-id", required=True)
    parser.add_argument("--agent-id", default="lin_zhixia")
    parser.add_argument("--conversation-id", default="")
    parser.add_argument("--fake-moment", required=True)
    parser.add_argument("--why-it-felt-fake", required=True)
    parser.add_argument(
        "--product-principle",
        required=True,
        help="Example: 角色不能像客服、助手、工具或模型",
    )
    parser.add_argument(
        "--layer",
        required=True,
        help="persona/skill/memory/timing/runtime/...",
    )
    parser.add_argument(
        "--guardrail-outcome",
        choices=sorted(ALLOWED_GUARDRAIL_OUTCOMES),
        default="not_applicable",
        help=(
            "Use runtime_blocked_to_silence when guardrail hid a fake reply, "
            "manual_only_unblocked_fake when a human caught fake text that passed "
            "runtime, possible_over_silence when the block may be too strict."
        ),
    )
    parser.add_argument("--proposed-change", required=True)
    parser.add_argument("--next-verification", required=True)
    parser.add_argument("--severity", choices=["P0", "P1", "P2", "P3"], default="P2")
    parser.add_argument("--recorded-at", default="")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = parse_args()
    record = build_record(args)
    if args.dry_run:
        print(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True))
        return 0

    append_record(record, args.output)
    print(f"OK: wrote dogfood record to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
