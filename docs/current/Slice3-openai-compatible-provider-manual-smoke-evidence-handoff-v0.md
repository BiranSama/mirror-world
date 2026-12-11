# Slice 3 OpenAI-Compatible Provider Manual Smoke Evidence Handoff v0

**更新：** 2026-06-23  
**范围：** 汇总 `openai_compatible` provider manual smoke 相关文档、模板和本地 gate 证据，交接下一阶段是否可以人工执行真实 smoke 的前置条件。本 handoff 不实际调用真实 LLM、不接 LLM judge、不新增自动评分、不改 runtime 行为、不做前端、不做多角色。

## 关联材料

- runtime provider 文档：[Slice3-runtime-custom-openai-compatible-provider-v0.md](Slice3-runtime-custom-openai-compatible-provider-v0.md)
- manual smoke 流程：[Slice3-openai-compatible-provider-manual-smoke-v0.md](Slice3-openai-compatible-provider-manual-smoke-v0.md)
- manual smoke review pack：[Slice3-openai-compatible-provider-manual-smoke-review-pack-v0.md](Slice3-openai-compatible-provider-manual-smoke-review-pack-v0.md)
- manual smoke 记录模板：[../../eval/manual_reviews/openai_compatible_manual_smoke_template.json](../../eval/manual_reviews/openai_compatible_manual_smoke_template.json)
- source gate：[../../scripts/real_llm_provider_boundary_source_gate.py](../../scripts/real_llm_provider_boundary_source_gate.py)
- readiness gate：[../../scripts/pre_real_llm_readiness_gate.py](../../scripts/pre_real_llm_readiness_gate.py)
- eval quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)
- startup env validator：[../../scripts/validate_startup_env.py](../../scripts/validate_startup_env.py)

## Evidence Summary

本 handoff 只汇总当前已建立的本地证据链：

| 证据 | 当前含义 | 不能证明什么 |
| --- | --- | --- |
| runtime provider 文档 | `openai_compatible` 是显式 runtime provider，依赖 `DEFAULT_LLM_PROVIDER=openai_compatible`、`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`。 | 不证明真实 endpoint 已可用，不证明真实回复质量。 |
| manual smoke 文档 | 已定义人工执行 REST/WebSocket smoke 的步骤、记录方式和停止条件。 | 不代表已执行真实 smoke。 |
| manual smoke review pack | 已定义人工复核清单、失败分类、回滚判断标准和禁止硬编码掩盖规则。 | 不代表任何真实 provider 输出已通过复核。 |
| manual smoke template | 已有 `openai_compatible_manual_smoke_template.json`，只记录 provider、model、时间、人工观察、失败原因和回滚判断。 | 不包含真实 API key，不是自动评分 artifact。 |
| source gate | `slice3-real-llm-provider-boundary-source-gate-v0` 证明 manual-only preflight/stub 源码边界和 eval 默认路径隔离。 | 不扫描整个 runtime provider，也不证明真实 provider 质量。 |
| readiness gate | `slice3-pre-real-llm-readiness-gate-v0` 汇总 quality gate、baseline、negative controls、artifact 和 source gate contract。 | 不代表真实 LLM 已接入默认路径。 |
| eval quality gate | `slice2-eval-quality-gate-v0` 默认仍只跑 fake/local deterministic 路径。 | 不包含 manual smoke，不包含真实 provider 输出。 |

## Gate Evidence

当前应刷新并保留的本地 gate 证据：

```powershell
.\backend\venv\Scripts\python.exe scripts\real_llm_provider_boundary_source_gate.py --json
```

期望证据：

- `gate_id=slice3-real-llm-provider-boundary-source-gate-v0`
- `ok=true`
- `uses_real_llm=false`
- `reads_api_keys=false`
- `imports_provider_sdk=false`
- `calls_network=false`
- `eval_quality_gate_default_path_isolation=true`

```powershell
.\backend\venv\Scripts\python.exe scripts\pre_real_llm_readiness_gate.py --json --skip-quality-local-smoke
```

期望证据：

- `gate_id=slice3-pre-real-llm-readiness-gate-v0`
- `ok=true`
- `contracts.source_gate=true`
- `contracts.quality_gate=true`
- `uses_real_llm=false`
- `reads_api_keys=false`

```powershell
.\backend\venv\Scripts\python.exe scripts\eval_quality_gate.py --json
```

期望证据：

- `gate_id=slice2-eval-quality-gate-v0`
- `ok=true`
- eval quality gate 默认 steps 仍为：
  - `local_smoke`
  - `eval_harness`
  - `baseline_boundary`
  - `negative_controls`

这些 gate 证明 fake/local deterministic 边界仍然稳定。它们不执行真实 OpenAI-compatible endpoint。

## 当前真实 smoke 状态

真实 smoke 尚未执行。当前仍未实际调用真实 LLM。

已完成的是：

- runtime provider 配置路径已存在。
- startup env validator 可验证 `openai_compatible` 所需字段。
- manual smoke 只是一套人工流程。
- review pack 已定义人工复核和失败处理。
- 本地 source/readiness/eval gate 仍可作为边界证据。

未完成的是：

- 未配置或提交任何真实 provider secret。
- 未对真实 OpenAI-compatible endpoint 发出请求。
- 未产出真实 provider manual smoke 记录副本。
- 未进行真实回复的人工真实性复核。

因此，本 handoff 不是自动质量证明，不是产品真实性通过证明，也不是将真实 provider 纳入默认 eval 的许可。

## 与 eval/baseline 的边界

handoff 的边界固定如下：

- 不写 eval/baseline.json。
- 不写 eval/negative_controls.json。
- 不进入 eval_quality_gate 默认路径。
- 不接 LLM judge。
- 不新增自动评分。
- 不修改 rule-based judge。
- 不改 fake/local deterministic path。
- 不改变 source gate/readiness gate 的通过条件。
- 不把 API key 写入仓库。
- 不实际调用真实 LLM。
- 不改 runtime 行为。

如果下一阶段执行真实 smoke，输出也只能作为本地 manual review artifact，不得写回 baseline 或 negative controls。

## 下一阶段是否可以人工执行真实 smoke 的前置清单

只有以下全部满足时，下一阶段才可以人工执行真实 smoke：

- 本地 backend/.env 已配置 `DEFAULT_LLM_PROVIDER=openai_compatible`、`LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`。
- startup env validator 通过。
- runtime provider 文档已阅读，理解 `LLM_BASE_URL` 会请求 `{LLM_BASE_URL}/chat/completions`。
- manual smoke 文档已阅读，REST/WebSocket smoke 步骤和停止条件明确。
- review pack 已阅读，失败分类、回滚判断标准和禁止硬编码掩盖规则明确。
- manual smoke 记录模板已复制为本地 `.local.json` 记录文件。
- 回滚路径已准备，可立即切回 `DEFAULT_LLM_PROVIDER=local` 或 fake/local 已验证路径。
- source/readiness/eval gate 已重新通过。
- 复核者确认不会把真实 key、Authorization header、provider dashboard 截图、完整敏感日志或用户隐私写入仓库。
- 复核者确认真实 smoke 失败时先记录并停止扩大范围，不通过硬编码回复掩盖。

任一项不满足时，不执行真实 smoke。

## Handoff Stop Condition

本 handoff 到此为止。下一阶段如要真正执行 provider manual smoke，必须作为新的显式目标，并继续保持：

- 手动执行。
- 本地记录。
- 不进入 eval_quality_gate 默认路径。
- 不写 baseline 或 negative controls。
- 不接 LLM judge。
- 不把 smoke 结果当成自动真实性评分。
