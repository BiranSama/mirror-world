# Slice 3 Real LLM Provider Boundary Source Gate v0

**更新：** 2026-06-22  
**范围：** 新增只读 source gate，集中检查真实 LLM provider opt-in 边界。它不读取真实 API key、不导入真实 provider SDK、不调用真实 LLM、不改 runtime、不新增正式 eval 场景。

> 2026-06-23 同步说明：当前 runtime 已新增 `openai_compatible` provider，见 [Slice3-runtime-custom-openai-compatible-provider-v0.md](Slice3-runtime-custom-openai-compatible-provider-v0.md)。本文的 `uses_real_llm=false`、`reads_api_keys=false`、`calls_network=false` 只描述本 source gate 扫描的 manual-only preflight/stub 文件，不表示全仓库 runtime 没有真实 provider。runtime provider 由 `DEFAULT_LLM_PROVIDER=openai_compatible` 显式启用，并由 startup env validator 与 provider tests 单独约束。

## 关联材料

- boundary source gate：[../../scripts/real_llm_provider_boundary_source_gate.py](../../scripts/real_llm_provider_boundary_source_gate.py)
- provider branch stub：[../../scripts/real_llm_provider_branch_stub.py](../../scripts/real_llm_provider_branch_stub.py)
- adapter contract：[../../scripts/real_llm_provider_adapter_contract.py](../../scripts/real_llm_provider_adapter_contract.py)
- provider preflight：[../../scripts/real_llm_provider_preflight.py](../../scripts/real_llm_provider_preflight.py)
- artifact writer：[../../scripts/real_llm_provider_artifact_writer.py](../../scripts/real_llm_provider_artifact_writer.py)
- config guard：[../../scripts/real_llm_opt_in_config.py](../../scripts/real_llm_opt_in_config.py)
- dry-run shell：[../../scripts/real_llm_opt_in_dry_run_adapter.py](../../scripts/real_llm_opt_in_dry_run_adapter.py)
- eval quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)
- readiness gate：[../../scripts/pre_real_llm_readiness_gate.py](../../scripts/pre_real_llm_readiness_gate.py)
- provider branch stub 文档：[Slice3-real-llm-provider-branch-stub-v0.md](Slice3-real-llm-provider-branch-stub-v0.md)
- adapter contract 文档：[Slice3-real-llm-provider-adapter-contract-stub-v0.md](Slice3-real-llm-provider-adapter-contract-stub-v0.md)

## Source Gate 目的

`real_llm_provider_boundary_source_gate.py` 是只读 source gate，用来把当前散落在单测里的 provider 边界检查集中成一个可执行门禁：

- 默认路径无 API key/env 读取。
- 无真实 provider SDK import。
- 无真实 LLM/network 调用。
- `provider branch stub` 和 `adapter contract` 不进入 `eval_quality_gate` 默认路径。

它的输出是结构化 JSON summary，包含 `gate_id=slice3-real-llm-provider-boundary-source-gate-v0`、`ok`、各 step contract 和 violations。

## 扫描范围

本阶段扫描范围只覆盖真实 LLM opt-in/provider 相关边界文件：

- `scripts/real_llm_opt_in_config.py`
- `scripts/real_llm_opt_in_dry_run_adapter.py`
- `scripts/real_llm_provider_branch_stub.py`
- `scripts/real_llm_provider_adapter_contract.py`
- `scripts/real_llm_provider_preflight.py`
- `scripts/real_llm_provider_artifact_writer.py`
- `scripts/eval_quality_gate.py`

这不是全仓库 runtime 扫描。现有 runtime 中包含历史 Kimi/MiniMax provider，也包含当前新增的 `openai_compatible` provider；本 gate 的职责是证明 manual-only opt-in/provider stub/preflight 路径没有进入默认 fake/local eval 边界。

## 禁止项

source gate 检查三类禁止项：

1. API key/env 读取边界：默认路径不得出现 key/env 读取表达式或真实 API key 常量。
2. provider SDK import 边界：默认路径不得导入真实 provider SDK。
3. real LLM/network call 边界：默认路径不得出现真实网络客户端调用痕迹。

命中时 gate 会返回 deterministic failure，包含文件、行号和 term。

## 与现有 Gate 的关系

- `readiness gate` 仍是接入真实 LLM 前的总体验收 gate。
- `eval_quality_gate` 仍保持默认 fake/local 路径，只包含 `local_smoke`、`eval_harness`、`baseline_boundary`、`negative_controls`。
- `provider branch stub` 继续默认关闭，只允许 `fake_provider_stub`。
- `adapter contract` 继续只返回 deterministic dry-run/not_implemented 或 failure fallback。

本 source gate 不被 `eval_quality_gate` 默认调用；它是显式命令，供真实 provider 接入前手动或 CI 独立执行。

## 保持的硬边界

- 不读取真实 API key
- 不导入真实 provider SDK
- 不调用真实 LLM
- 不改本 gate 扫描的 manual-only preflight/stub 路径
- 不新增正式 eval 场景
- 不做前端
- 不做多角色

后续如果要把 manual preflight/stub 升级为真实 provider artifact 或让它读取 runtime provider 输出，必须继续保留此 gate，并明确扩展扫描范围或新增 runtime provider 专用 gate。
