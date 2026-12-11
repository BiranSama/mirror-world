import hashlib
import json
import subprocess
import sys
from argparse import Namespace
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

BASELINE = PROJECT_ROOT / "eval" / "baseline.json"
NEGATIVE_CONTROLS = PROJECT_ROOT / "eval" / "negative_controls.json"
SCRIPT = PROJECT_ROOT / "scripts" / "dogfood_record.py"
DOC = PROJECT_ROOT / "docs" / "current" / "Dogfood-authenticity-loop-v0.md"
TEMPLATE = PROJECT_ROOT / "eval" / "manual_reviews" / "dogfood_authenticity_log_template.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _args(**overrides) -> Namespace:
    defaults = {
        "record_id": "dogfood-test-001",
        "recorded_at": "2026-06-29T13:00:00+00:00",
        "agent_id": "lin_zhixia",
        "conversation_id": "conv-test",
        "fake_moment": "林知夏连续给建议，像客服。",
        "why_it_felt_fake": "她没有自己的状态，只围着用户解决问题。",
        "product_principle": "角色不能像客服、助手、工具或模型。",
        "layer": "skill",
        "guardrail_outcome": "manual_only_unblocked_fake",
        "proposed_change": "收紧 chat skill，非明确求建议时不连续给方案。",
        "next_verification": "同一场景人工复聊 5 轮。",
        "severity": "P1",
    }
    defaults.update(overrides)
    return Namespace(**defaults)


def test_dogfood_record_builds_manual_only_mapping() -> None:
    from scripts.dogfood_record import build_record

    record = build_record(_args())

    assert record["manual_only"] is True
    assert record["writes_to_baseline"] is False
    assert record["writes_to_negative_controls"] is False
    assert record["agent_id"] == "lin_zhixia"
    assert record["suspected_layer"] == "skill"
    assert record["guardrail_outcome"] == "manual_only_unblocked_fake"
    assert "客服" in record["fake_moment"]
    assert "chat skill" in record["proposed_change"]


def test_dogfood_record_rejects_unknown_layer_and_secret_like_text() -> None:
    from scripts.dogfood_record import build_record

    with pytest.raises(ValueError, match="layer must be one of"):
        build_record(_args(layer="helper_bot"))

    with pytest.raises(ValueError, match="guardrail_outcome must be one of"):
        build_record(_args(guardrail_outcome="keyword_wall"))

    with pytest.raises(ValueError, match="secret"):
        build_record(_args(fake_moment="Authorization: Bearer sk-secret"))


def test_dogfood_record_appends_jsonl_without_touching_eval_assets(tmp_path: Path) -> None:
    from scripts.dogfood_record import append_record, build_record

    before = {
        "baseline": _sha256(BASELINE),
        "negative_controls": _sha256(NEGATIVE_CONTROLS),
    }
    output = tmp_path / "manual_reviews" / "dogfood.local.jsonl"
    record = build_record(_args())

    append_record(record, output)

    lines = output.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["record_id"] == "dogfood-test-001"
    assert _sha256(BASELINE) == before["baseline"]
    assert _sha256(NEGATIVE_CONTROLS) == before["negative_controls"]


def test_dogfood_record_cli_dry_run_outputs_json() -> None:
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--dry-run",
            "--record-id",
            "dogfood-cli-001",
            "--fake-moment",
            "林知夏像客服一样连续提供方案。",
            "--why-it-felt-fake",
            "她没有自己的生活状态。",
            "--product-principle",
            "真实感高于一切。",
            "--layer",
            "skill",
            "--guardrail-outcome",
            "manual_only_unblocked_fake",
            "--proposed-change",
            "减少主动建议，允许短句或沉默。",
            "--next-verification",
            "人工复聊 5 轮。",
        ],
        cwd=PROJECT_ROOT,
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    payload = json.loads(completed.stdout)
    assert payload["record_id"] == "dogfood-cli-001"
    assert payload["manual_only"] is True
    assert payload["guardrail_outcome"] == "manual_only_unblocked_fake"
    assert payload["writes_to_baseline"] is False


def test_dogfood_template_and_doc_define_boundaries() -> None:
    template = json.loads(TEMPLATE.read_text(encoding="utf-8"))
    document = DOC.read_text(encoding="utf-8")
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")
    gitignore = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")

    assert template["manual_only"] is True
    assert template["writes_to_baseline"] is False
    assert template["writes_to_negative_controls"] is False
    assert "persona | skill | memory | timing | runtime" in template["suspected_layer"]
    assert "manual_only_unblocked_fake" in template["guardrail_outcome"]

    for term in [
        "不写 `eval/baseline.json`",
        "不写 `eval/negative_controls.json`",
        "不把失败用硬编码回复掩盖",
        "persona、skill、memory、timing、runtime",
        "manual_only_unblocked_fake",
        "possible_over_silence",
    ]:
        assert term in document

    assert "Dogfood Authenticity Loop v0" in docs_index
    assert "eval/manual_reviews/*.local.jsonl" in gitignore
