# Slice 3 Real LLM Opt-In Implementation Handoff v0

**更新：** 2026-06-22  
**范围：** 汇总真实 LLM opt-in 实现前的交接证据与代码级测试门槛。本阶段只产出文档和测试；不读取 API key、不导入 provider SDK、不调用真实 LLM、不改 runtime、不新增正式 eval 场景、不做前端、不做多角色。

## 关联材料

- config guard：[../../scripts/real_llm_opt_in_config.py](../../scripts/real_llm_opt_in_config.py)
- dry-run shell：[../../scripts/real_llm_opt_in_dry_run_adapter.py](../../scripts/real_llm_opt_in_dry_run_adapter.py)
- readiness gate：[../../scripts/pre_real_llm_readiness_gate.py](../../scripts/pre_real_llm_readiness_gate.py)
- eval quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)
- explicit opt-in design：[Slice3-real-llm-explicit-opt-in-design-v0.md](Slice3-real-llm-explicit-opt-in-design-v0.md)
- config guard 文档：[Slice3-real-llm-opt-in-config-guard-v0.md](Slice3-real-llm-opt-in-config-guard-v0.md)
- dry-run shell 文档：[Slice3-real-llm-opt-in-dry-run-adapter-shell-v0.md](Slice3-real-llm-opt-in-dry-run-adapter-shell-v0.md)

## Config Guard 输出契约

`real_llm_opt_in_config.py` 当前是默认关闭的只读配置守卫：

- config_id=slice3-real-llm-opt-in-config-guard-v0
- enabled=false
- ok=true
- deterministic_default_path=fake-local-v0
- uses_real_llm=false
- reads_api_keys=false
- imports_provider_sdk=false
- enters_quality_gate_default_path=false

显式 opt-in 缺 provider/model 时必须 deterministic 失败，并且仍保持 `uses_real_llm=false` 与 `reads_api_keys=false`。这证明 provider 分支实现前，配置层已经能阻断不完整 opt-in。

## Dry-Run Shell 输出契约

`real_llm_opt_in_dry_run_adapter.py` 当前只输出结构化 dry-run 状态：

- adapter_id=slice3-real-llm-opt-in-dry-run-adapter-shell-v0
- dry_run=true
- uses_real_llm=false
- reads_api_keys=false
- imports_provider_sdk=false
- enters_quality_gate_default_path=false
- writes_to_baseline=false
- writes_to_negative_controls=false
- artifact_schema_draft
- real-llm-opt-in-dry-run-artifact-v0

`artifact_schema_draft` 只描述未来 artifact 形状，不写文件，不替代 manual-only stub，不进入 baseline，不进入 negative controls。

## 默认路径隔离证据

默认路径隔离证据当前来自四类检查：

1. readiness gate：`scripts/pre_real_llm_readiness_gate.py --json` 必须保持 ok=true，且 `uses_real_llm=false`、`reads_api_keys=false`。
2. eval_quality_gate 默认行为不变：`scripts/eval_quality_gate.py --json` 仍只包含 `local_smoke`、`eval_harness`、`baseline_boundary`、`negative_controls`。
3. local smoke 仍走 fake/local，不进入 config guard 或 dry-run shell。
4. 后端 pytest、warnings-as-errors pytest、compileall 均通过。

因此，真实 LLM 相关脚本目前都是显式命令，不进入默认 quality gate、runtime 对话路径或 fake/local baseline 生成路径。

## Provider 分支实现前必须满足

provider 分支实现前必须满足以下代码级测试门槛：

- source scan：默认路径源码不得包含 provider key 常量、默认 provider SDK import、网络客户端调用。
- 默认关闭测试：未显式 opt-in 时 `uses_real_llm=false`、`reads_api_keys=false`、`imports_provider_sdk=false`。
- 显式 opt-in 缺参失败：缺 provider/model 时 deterministic 失败，且不读取 API key。
- provider SDK 延迟导入测试：provider SDK import 只能发生在显式 opt-in 分支内部，不得发生在模块 import 阶段。
- API key 读取只在 opt-in 分支测试：只有完整 opt-in 后才允许读取 key，且测试必须能证明默认路径不读 key。
- artifact 隔离测试：真实 LLM 输出只能写入独立 manual review artifact，不写 baseline/negative controls。
- failure fallback 测试：provider 失败、超时、输出不可解析时不能自动通过，分数仍保持 null 或人工复核状态。
- quality gate 隔离测试：`eval_quality_gate` 默认 step 不包含 provider 分支、config guard 或 dry-run adapter。
- readiness gate 回归测试：provider 分支实现后 readiness gate 仍必须 ok=true。

这些门槛必须先以 fake provider/stub 方式验证；在这些测试存在并通过前，不允许读取真实 API key 或调用真实 provider。

## 禁止边界

当前交接继续保持：

- no API key read
- no provider SDK import
- no real LLM call
- no runtime change
- 不读取 API key
- 不导入 provider SDK
- 不调用真实 LLM
- 不改 runtime
- 不新增正式 eval 场景
- 不做前端
- 不做多角色

下一阶段若要实现 provider 分支，必须作为新的显式目标，并继续证明默认 fake/local 路径不变。
