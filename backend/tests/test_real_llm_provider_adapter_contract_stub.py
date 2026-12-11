import hashlib
import json
import sys
from pathlib import Path
from typing import Protocol, runtime_checkable


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

BASELINE = PROJECT_ROOT / "eval" / "baseline.json"
NEGATIVE_CONTROLS = PROJECT_ROOT / "eval" / "negative_controls.json"
CONTRACT_SCRIPT = PROJECT_ROOT / "scripts" / "real_llm_provider_adapter_contract.py"
BRANCH_SCRIPT = PROJECT_ROOT / "scripts" / "real_llm_provider_branch_stub.py"
DOC = (
    PROJECT_ROOT
    / "docs"
    / "current"
    / "Slice3-real-llm-provider-adapter-contract-stub-v0.md"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_provider_adapter_request_and_result_schema() -> None:
    from scripts.real_llm_provider_adapter_contract import (
        CONTRACT_ID,
        ProviderAdapterRequest,
        ProviderAdapterResult,
    )

    request = ProviderAdapterRequest(
        provider="fake_provider_stub",
        model="stub-model-v0",
        messages=({"role": "user", "content": "ping"},),
    )
    result = ProviderAdapterResult.build_not_implemented(request)

    assert CONTRACT_ID == "slice3-real-llm-provider-adapter-contract-stub-v0"
    assert request.as_dict() == {
        "schema_version": 1,
        "contract_id": CONTRACT_ID,
        "provider": "fake_provider_stub",
        "model": "stub-model-v0",
        "messages": [{"role": "user", "content": "ping"}],
        "dry_run": True,
        "request_kind": "provider_adapter_contract_stub",
    }
    assert result.as_dict() == {
        "schema_version": 1,
        "contract_id": CONTRACT_ID,
        "ok": True,
        "provider": "fake_provider_stub",
        "model": "stub-model-v0",
        "status": "not_implemented",
        "dry_run": True,
        "not_implemented": True,
        "content": None,
        "finish_reason": "not_implemented",
        "usage": None,
        "errors": [],
        "uses_real_llm": False,
        "reads_api_keys": False,
        "imports_provider_sdk": False,
    }


def test_fake_provider_stub_adapter_is_protocol_compatible_and_deterministic() -> None:
    from scripts.real_llm_provider_adapter_contract import (
        FakeProviderStubAdapter,
        ProviderAdapter,
        ProviderAdapterRequest,
    )

    adapter = FakeProviderStubAdapter()
    request = ProviderAdapterRequest(
        provider="fake_provider_stub",
        model="stub-model-v0",
        messages=({"role": "user", "content": "ping"},),
    )

    first = adapter.generate(request).as_dict()
    second = adapter.generate(request).as_dict()

    assert isinstance(adapter, ProviderAdapter)
    assert first == second
    assert first["ok"] is True
    assert first["status"] == "not_implemented"
    assert first["uses_real_llm"] is False
    assert first["reads_api_keys"] is False
    assert first["imports_provider_sdk"] is False


def test_fake_provider_stub_adapter_rejects_unsupported_provider() -> None:
    from scripts.real_llm_provider_adapter_contract import (
        FakeProviderStubAdapter,
        ProviderAdapterRequest,
    )

    result = FakeProviderStubAdapter().generate(
        ProviderAdapterRequest(
            provider="anthropic",
            model="claude-placeholder",
        )
    )

    assert result.as_dict() == {
        "schema_version": 1,
        "contract_id": "slice3-real-llm-provider-adapter-contract-stub-v0",
        "ok": False,
        "provider": "anthropic",
        "model": "claude-placeholder",
        "status": "unsupported_provider_stub",
        "dry_run": True,
        "not_implemented": True,
        "content": None,
        "finish_reason": "unsupported_provider_stub",
        "usage": None,
        "errors": [
            {
                "code": "unsupported_provider_stub",
                "message": "provider adapter contract only accepts fake_provider_stub",
            }
        ],
        "uses_real_llm": False,
        "reads_api_keys": False,
        "imports_provider_sdk": False,
    }


def test_provider_branch_stub_uses_fake_adapter_contract() -> None:
    from scripts.real_llm_provider_branch_stub import build_provider_branch_status

    status = build_provider_branch_status(
        enabled=True,
        provider="fake_provider_stub",
        model="stub-model-v0",
    )

    assert status["ok"] is True
    assert status["provider_stub"]["contract_id"] == (
        "slice3-real-llm-provider-adapter-contract-stub-v0"
    )
    assert status["provider_stub"]["status"] == "not_implemented"
    assert status["provider_stub"]["uses_real_llm"] is False
    assert status["provider_stub"]["reads_api_keys"] is False
    assert status["provider_stub"]["imports_provider_sdk"] is False


def test_provider_adapter_contract_does_not_modify_eval_assets() -> None:
    from scripts.real_llm_provider_adapter_contract import (
        FakeProviderStubAdapter,
        ProviderAdapterRequest,
    )

    before = {
        "baseline": _sha256(BASELINE),
        "negative_controls": _sha256(NEGATIVE_CONTROLS),
    }

    result = FakeProviderStubAdapter().generate(
        ProviderAdapterRequest(
            provider="fake_provider_stub",
            model="stub-model-v0",
        )
    )

    assert result.ok is True
    assert _sha256(BASELINE) == before["baseline"]
    assert _sha256(NEGATIVE_CONTROLS) == before["negative_controls"]


def test_provider_adapter_contract_source_has_no_env_key_or_provider_access() -> None:
    combined_source = "\n".join(
        [
            CONTRACT_SCRIPT.read_text(encoding="utf-8"),
            BRANCH_SCRIPT.read_text(encoding="utf-8"),
        ]
    )

    forbidden_terms = [
        "os.environ",
        "getenv",
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "KIMI_API_KEY",
        "MINIMAX_API_KEY",
        "import openai",
        "import anthropic",
        "from openai",
        "from anthropic",
        "requests",
        "httpx",
        "aiohttp",
    ]
    for term in forbidden_terms:
        assert term not in combined_source


def test_eval_quality_gate_default_does_not_call_provider_adapter_contract() -> None:
    from scripts import eval_quality_gate

    summary = eval_quality_gate.run_gate(run_local_smoke_step=False)
    step_names = {step["name"] for step in summary["steps"]}

    assert step_names == {
        "local_smoke",
        "eval_harness",
        "baseline_boundary",
        "negative_controls",
    }
    assert "real_llm_provider_adapter_contract" not in step_names
    assert "provider_adapter_contract" not in step_names


def test_provider_adapter_contract_doc_exists_and_links_sources() -> None:
    document = DOC.read_text(encoding="utf-8")

    required_terms = [
        "../../scripts/real_llm_provider_adapter_contract.py",
        "../../scripts/real_llm_provider_branch_stub.py",
        "../../scripts/real_llm_opt_in_config.py",
        "Slice3-real-llm-provider-branch-stub-v0.md",
        "Slice3-real-llm-opt-in-config-guard-v0.md",
        "Slice3-real-llm-opt-in-dry-run-adapter-shell-v0.md",
        "../../scripts/eval_quality_gate.py",
        "ProviderAdapterRequest",
        "ProviderAdapterResult",
        "ProviderAdapter",
        "FakeProviderStubAdapter",
        "fake_provider_stub",
        "deterministic",
        "failure fallback",
        "uses_real_llm=false",
        "reads_api_keys=false",
        "imports_provider_sdk=false",
        "不读取真实 API key",
        "不导入真实 provider SDK",
        "不调用真实 LLM",
        "不改 runtime",
        "不新增正式 eval 场景",
    ]
    for term in required_terms:
        assert term in document


def test_provider_adapter_contract_doc_is_discoverable_from_docs_index() -> None:
    docs_index = (PROJECT_ROOT / "docs" / "README.md").read_text(encoding="utf-8")

    assert "Slice 3 Real LLM Provider Adapter Contract Stub v0" in docs_index
    assert (
        "current/Slice3-real-llm-provider-adapter-contract-stub-v0.md" in docs_index
    )
