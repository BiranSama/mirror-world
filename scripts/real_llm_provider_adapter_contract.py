"""Provider adapter contract stub for future real LLM opt-in work.

The contract is intentionally local and fake-provider-only. It is not imported
by runtime code and does not call any provider.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


CONTRACT_ID = "slice3-real-llm-provider-adapter-contract-stub-v0"
FAKE_PROVIDER_STUB = "fake_provider_stub"


@dataclass(frozen=True)
class ProviderAdapterRequest:
    provider: str
    model: str
    messages: tuple[dict[str, str], ...] = ()
    dry_run: bool = True

    def as_dict(self) -> dict[str, object]:
        return {
            "schema_version": 1,
            "contract_id": CONTRACT_ID,
            "provider": self.provider,
            "model": self.model,
            "messages": [dict(message) for message in self.messages],
            "dry_run": self.dry_run,
            "request_kind": "provider_adapter_contract_stub",
        }


@dataclass(frozen=True)
class ProviderAdapterResult:
    ok: bool
    provider: str
    model: str
    status: str
    finish_reason: str
    errors: tuple[dict[str, str], ...] = ()
    dry_run: bool = True
    not_implemented: bool = True
    content: str | None = None
    usage: dict[str, int] | None = None
    uses_real_llm: bool = False
    reads_api_keys: bool = False
    imports_provider_sdk: bool = False
    _schema_version: int = field(default=1, repr=False)

    @classmethod
    def build_not_implemented(
        cls,
        request: ProviderAdapterRequest,
    ) -> "ProviderAdapterResult":
        return cls(
            ok=True,
            provider=request.provider,
            model=request.model,
            status="not_implemented",
            finish_reason="not_implemented",
        )

    @classmethod
    def unsupported_provider(
        cls,
        request: ProviderAdapterRequest,
    ) -> "ProviderAdapterResult":
        return cls(
            ok=False,
            provider=request.provider,
            model=request.model,
            status="unsupported_provider_stub",
            finish_reason="unsupported_provider_stub",
            errors=(
                {
                    "code": "unsupported_provider_stub",
                    "message": (
                        "provider adapter contract only accepts fake_provider_stub"
                    ),
                },
            ),
        )

    def as_dict(self) -> dict[str, object]:
        return {
            "schema_version": self._schema_version,
            "contract_id": CONTRACT_ID,
            "ok": self.ok,
            "provider": self.provider,
            "model": self.model,
            "status": self.status,
            "dry_run": self.dry_run,
            "not_implemented": self.not_implemented,
            "content": self.content,
            "finish_reason": self.finish_reason,
            "usage": self.usage,
            "errors": [dict(error) for error in self.errors],
            "uses_real_llm": self.uses_real_llm,
            "reads_api_keys": self.reads_api_keys,
            "imports_provider_sdk": self.imports_provider_sdk,
        }


@runtime_checkable
class ProviderAdapter(Protocol):
    def generate(self, request: ProviderAdapterRequest) -> ProviderAdapterResult:
        """Return a structured dry-run result for the provider request."""


class FakeProviderStubAdapter:
    def generate(self, request: ProviderAdapterRequest) -> ProviderAdapterResult:
        if request.provider != FAKE_PROVIDER_STUB:
            return ProviderAdapterResult.unsupported_provider(request)
        return ProviderAdapterResult.build_not_implemented(request)
