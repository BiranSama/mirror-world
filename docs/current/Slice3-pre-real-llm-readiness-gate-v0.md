# Slice 3 Pre-Real-LLM Readiness Gate v0

**更新：** 2026-06-22  
**范围：** 在真实 LLM adapter 或真实 LLM judge 显式 opt-in 前，新增一个本地只读 readiness gate。它只读取 deterministic eval 资产、manual-only artifact 与人工复核 handoff，不改变 runtime、不新增正式场景、不接真实 LLM。

## 入口

- gate 脚本：[../../scripts/pre_real_llm_readiness_gate.py](../../scripts/pre_real_llm_readiness_gate.py)
- manual-only artifact：[../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json](../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json)
- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- negative controls：[../../eval/negative_controls.json](../../eval/negative_controls.json)
- existing quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)
- provider boundary source gate：[../../scripts/real_llm_provider_boundary_source_gate.py](../../scripts/real_llm_provider_boundary_source_gate.py)
- provider boundary source gate 文档：[Slice3-real-llm-provider-boundary-source-gate-v0.md](Slice3-real-llm-provider-boundary-source-gate-v0.md)
- handoff：[Slice3-manual-review-findings-handoff-v0.md](Slice3-manual-review-findings-handoff-v0.md)

## 输出契约

`pre_real_llm_readiness_gate.py` 输出结构化 JSON：

- `gate_id=slice3-pre-real-llm-readiness-gate-v0`
- `ok`
- `contracts`
- `steps`
- `uses_real_llm=false`
- `reads_api_keys=false`

`contracts` 固定覆盖：

- `quality_gate`
- `baseline_contract`
- `negative_controls_contract`
- `artifact_contract`
- `baseline_boundary`
- `source_gate`
- `handoff_exit_criteria`

`source_gate` step 固定来自 `gate_id=slice3-real-llm-provider-boundary-source-gate-v0`，并在 readiness summary 中暴露：
- `scanned_paths`
- `violations=0`
- `uses_real_llm=false`
- `reads_api_keys=false`
- `imports_provider_sdk=false`
- `calls_network=false`

该 step 只读调用 provider boundary source gate；它不写 baseline、negative controls 或 manual-only artifact。

## 退出标准

该 gate 将 handoff 的真实 LLM 接入前退出标准固化为只读检查：

- quality gate ok=true
- `baseline_id=slice2-scenario-gap-expansion-v0`
- `scenario_count=12`
- `fixture_count=7`
- artifact `manual_only=true`
- artifact `llm_judge_optional=true`
- artifact `overall_score=null`
- artifact `dimension_scores` 全部为 `null`
- baseline 不包含 negative controls
- source gate ok=true，且 provider opt-in 边界 violations=0
- `no_unresolved_p1_blockers=true`
- P2 与 Accepted residual 已记录为人工复核项

这些条件只说明“可以进入下一阶段显式 opt-in 设计/准备”，不说明真实 LLM 质量已经通过。

## 边界

- 不读取环境变量/API key。
- 不调用真实 LLM。
- 不导入真实 provider SDK。
- 不触发真实 LLM/network 调用。
- 不改 scripts/eval_quality_gate.py 的默认行为。
- 不写回 baseline。
- 不写回 negative controls。
- 不写回 manual-only artifact。
- 不改变 runtime。
- 不新增正式 eval 场景。
- 不改变 fake/local 正式回复。
- 不做前端。
- 不做多角色。

## 运行

```powershell
.\backend\venv\Scripts\python.exe scripts\pre_real_llm_readiness_gate.py --json
```

快速单测路径可跳过 existing quality gate 内部 local smoke：

```powershell
.\backend\venv\Scripts\python.exe scripts\pre_real_llm_readiness_gate.py --json --skip-quality-local-smoke
```

该脚本会调用 existing quality gate 与 provider boundary source gate，但 readiness gate 不会进入 `scripts/eval_quality_gate.py` 的默认路径，也不会把 source gate 加入 eval_quality_gate 默认 steps。默认 deterministic 验收仍以 fake/local baseline、negative controls 与 local smoke 为准。
