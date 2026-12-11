# Slice 3 Real LLM Provider Manual Review Artifact Writer v0

**Updated:** 2026-06-22  
**Scope:** Add an explicit `manual review artifact writer` for provider preflight dry-run output. The writer does not read real API keys, does not import a real provider SDK, does not call a real LLM, does not change runtime behavior, and does not enter `eval_quality_gate` default path.

## Linked Sources

- artifact writer: [../../scripts/real_llm_provider_artifact_writer.py](../../scripts/real_llm_provider_artifact_writer.py)
- provider preflight: [../../scripts/real_llm_provider_preflight.py](../../scripts/real_llm_provider_preflight.py)
- provider boundary source gate: [../../scripts/real_llm_provider_boundary_source_gate.py](../../scripts/real_llm_provider_boundary_source_gate.py)
- eval quality gate: [../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)
- preflight doc: [Slice3-real-llm-provider-preflight-v0.md](Slice3-real-llm-provider-preflight-v0.md)
- source gate doc: [Slice3-real-llm-provider-boundary-source-gate-v0.md](Slice3-real-llm-provider-boundary-source-gate-v0.md)

## Writer Behavior

The writer converts the provider preflight `fake_provider_stub` / `not_implemented` dry-run result into a manual review artifact payload.

Default path is `default dry-run`:

```powershell
.\backend\venv\Scripts\python.exe scripts\real_llm_provider_artifact_writer.py --json --enable-real-llm --provider fake_provider_stub --model stub-model-v0
```

Default behavior:

- returns artifact payload in JSON
- does not write a file
- `manual_only=true`
- includes `preflight_id`
- includes `provider`, `model`, `status`
- includes `source_gate summary`
- `uses_real_llm=false`
- `reads_api_keys=false`
- `imports_provider_sdk=false`
- `calls_network=false`

File writing requires explicit `--write-artifact`:

```powershell
.\backend\venv\Scripts\python.exe scripts\real_llm_provider_artifact_writer.py --json --enable-real-llm --provider fake_provider_stub --model stub-model-v0 --write-artifact
```

By default, the artifact writes to `eval/manual_reviews`. A caller may provide `--output-dir <dir>` for an explicit alternate manual review directory.

## Preflight Integration

`real_llm_provider_preflight.py` keeps default behavior unchanged. It only invokes the writer when `--write-artifact` is supplied. Missing provider/model arguments produce `config_invalid` and do not create an artifact.

## Boundaries

- does not write baseline or negative controls
- does not enter eval_quality_gate default path
- does not enter runtime
- does not add formal eval scenarios
- no frontend or multi-role behavior
- output is a manual review artifact, not an automatic score

The writer is now included in the provider boundary source gate scan and must keep `violations=0`.
