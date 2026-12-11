# Slice 3 Real LLM Provider Preflight CLI v0

**Updated:** 2026-06-22  
**Scope:** Add an explicit local preflight command for the manual-only provider-prep path. This is a dry-run aggregator only. It does not read real API keys, does not import a real provider SDK, does not call a real LLM, does not change runtime behavior, and does not enter `eval_quality_gate` default path.

> 2026-06-23 reconciliation: runtime now has an explicit `openai_compatible` provider documented in [Slice3-runtime-custom-openai-compatible-provider-v0.md](Slice3-runtime-custom-openai-compatible-provider-v0.md). This preflight remains a separate manual-only dry-run command; it is not the runtime launch path and still must not write baseline or negative controls.

## Linked Sources

- provider preflight CLI: [../../scripts/real_llm_provider_preflight.py](../../scripts/real_llm_provider_preflight.py)
- config guard: [../../scripts/real_llm_opt_in_config.py](../../scripts/real_llm_opt_in_config.py)
- provider boundary source gate: [../../scripts/real_llm_provider_boundary_source_gate.py](../../scripts/real_llm_provider_boundary_source_gate.py)
- provider branch stub: [../../scripts/real_llm_provider_branch_stub.py](../../scripts/real_llm_provider_branch_stub.py)
- provider adapter contract: [../../scripts/real_llm_provider_adapter_contract.py](../../scripts/real_llm_provider_adapter_contract.py)
- manual review artifact writer: [../../scripts/real_llm_provider_artifact_writer.py](../../scripts/real_llm_provider_artifact_writer.py)
- eval quality gate: [../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)
- readiness final evidence handoff: [Slice3-real-llm-readiness-final-evidence-handoff-v0.md](Slice3-real-llm-readiness-final-evidence-handoff-v0.md)
- source gate doc: [Slice3-real-llm-provider-boundary-source-gate-v0.md](Slice3-real-llm-provider-boundary-source-gate-v0.md)
- provider branch stub doc: [Slice3-real-llm-provider-branch-stub-v0.md](Slice3-real-llm-provider-branch-stub-v0.md)
- runtime custom provider doc: [Slice3-runtime-custom-openai-compatible-provider-v0.md](Slice3-runtime-custom-openai-compatible-provider-v0.md)

## Preflight Purpose

`preflight purpose`: `real_llm_provider_preflight.py` is a single explicit command that gathers the local evidence needed before any future real-provider implementation:

- config guard result
- `source_gate` summary
- `provider branch stub` dry-run result

It is not a runtime hook, not an eval scenario, and not an LLM judge. The `readiness gate` remains the broader handoff gate; preflight is a narrower provider-prep/manual-review command and remains separate from `DEFAULT_LLM_PROVIDER=openai_compatible`.

## Expected Commands

Default disabled path:

```powershell
.\backend\venv\Scripts\python.exe scripts\real_llm_provider_preflight.py --json
```

Expected default summary:

- `ok=true`
- `status=disabled`
- `default disabled`
- `uses_real_llm=false`
- `reads_api_keys=false`
- `imports_provider_sdk=false`
- `calls_network=false`
- `provider_branch_enabled=false`

Explicit opt-in missing fields:

```powershell
.\backend\venv\Scripts\python.exe scripts\real_llm_provider_preflight.py --json --enable-real-llm
```

Expected deterministic failure:

- `ok=false`
- `status=config_invalid`
- `missing_provider`
- `missing_model`
- `failure fallback`
- still `uses_real_llm=false`
- still `reads_api_keys=false`
- still `imports_provider_sdk=false`
- still `calls_network=false`

Fake stub dry-run path:

```powershell
.\backend\venv\Scripts\python.exe scripts\real_llm_provider_preflight.py --json --enable-real-llm --provider fake_provider_stub --model stub-model-v0
```

Expected result:

- `ok=true`
- `status=not_implemented`
- `fake_provider_stub`
- `not_implemented/dry-run`
- `provider_branch_enabled=true`
- no baseline or negative-control writes

Optional artifact write:

```powershell
.\backend\venv\Scripts\python.exe scripts\real_llm_provider_preflight.py --json --enable-real-llm --provider fake_provider_stub --model stub-model-v0 --write-artifact
```

`--write-artifact` is the only preflight path that invokes the manual review artifact writer. Without this flag, preflight output stays unchanged and no file is created.

## Relationship To Existing Gates

- Config guard remains the only opt-in field validator.
- Provider boundary source gate now scans `scripts/real_llm_provider_preflight.py` and must keep `violations=0`.
- Provider boundary source gate now scans `scripts/real_llm_provider_artifact_writer.py` and must keep `violations=0`.
- Provider branch stub remains fake-provider-only.
- Provider adapter contract remains a dry-run/not_implemented contract.
- `eval_quality_gate` default behavior remains unchanged and must not enter preflight.

## Hard Boundaries

- `uses_real_llm=false`
- `reads_api_keys=false`
- `imports_provider_sdk=false`
- `calls_network=false`
- must not enter runtime by default
- must not enter eval_quality_gate default path
- must not write baseline or negative controls
- must not add formal eval scenarios
- must not add frontend or multi-role behavior

## Next-Stage Prerequisites

Any later real provider implementation must remain `explicit opt-in`, use delayed provider imports, read API keys only inside a complete opt-in branch, return deterministic `failure fallback` output on incomplete config or provider failure, and write any real-provider output only as a manual review artifact rather than overwriting baseline or negative controls.
