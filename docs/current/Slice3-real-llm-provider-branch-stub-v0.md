# Slice 3 Real LLM Provider Branch Stub v0

**更新：** 2026-06-22  
**范围：** 新增默认不启用的 provider 分支 stub。它只验证 provider 分支未来接入点的结构，不读取真实 API key、不导入真实 provider SDK、不调用真实 LLM、不改 runtime、不新增正式 eval 场景。

## 关联材料

- provider branch stub：[../../scripts/real_llm_provider_branch_stub.py](../../scripts/real_llm_provider_branch_stub.py)
- config guard：[../../scripts/real_llm_opt_in_config.py](../../scripts/real_llm_opt_in_config.py)
- config guard 文档：[Slice3-real-llm-opt-in-config-guard-v0.md](Slice3-real-llm-opt-in-config-guard-v0.md)
- dry-run shell 文档：[Slice3-real-llm-opt-in-dry-run-adapter-shell-v0.md](Slice3-real-llm-opt-in-dry-run-adapter-shell-v0.md)
- implementation handoff：[Slice3-real-llm-opt-in-implementation-handoff-v0.md](Slice3-real-llm-opt-in-implementation-handoff-v0.md)
- eval quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)

## Stub 目的

`real_llm_provider_branch_stub.py` 是 provider 分支的最小实现占位。它证明未来 provider 分支有一个显式入口，但当前仍保持：

- 默认不启用
- not_implemented/dry-run
- uses_real_llm=false
- reads_api_keys=false
- imports_provider_sdk=false
- 不读取真实 API key
- 不导入真实 provider SDK
- 不调用真实 LLM
- 不写 baseline/negative controls
- 不进入 eval_quality_gate 默认路径

这不是 provider 接入，也不是 LLM judge。它只为下一阶段真实 provider 接入前的测试门槛提供可执行边界。

## 与 Config Guard / Dry-Run Shell 的关系

provider branch stub 复用 `real_llm_opt_in_config.py` 的显式 opt-in 校验：

1. 未传 `--enable-real-llm` 时，返回 `status=disabled`，仍是安全成功状态。
2. 传了 `--enable-real-llm` 但缺少 provider 或 model 时，返回 `status=config_invalid`，failure fallback 为结构化失败，不读取 key、不导入 SDK。
3. provider 不是 `fake_provider_stub` 时，返回 `status=unsupported_provider_stub`。
4. 只有 `--enable-real-llm --provider fake_provider_stub --model <name>` 时，返回 `status=not_implemented` 和 not_implemented/dry-run 结果。

dry-run shell 仍负责 artifact schema 草案；provider branch stub 不写 artifact，只返回 provider 分支的结构化状态。

## Failure Fallback

当前 failure fallback 只允许三类 deterministic 结果：

- `disabled`：默认关闭，正常返回，证明默认路径不启用 provider 分支。
- `config_invalid`：显式 opt-in 缺参，返回 missing_provider/missing_model。
- `unsupported_provider_stub`：拒绝任何非 `fake_provider_stub` provider，防止误把真实 provider 名称接入本阶段。

这些失败都必须保持 `uses_real_llm=false`、`reads_api_keys=false`、`imports_provider_sdk=false`，并且不写 baseline/negative controls。

## 默认路径隔离

`scripts/eval_quality_gate.py` 默认 steps 仍只能是：

- `local_smoke`
- `eval_harness`
- `baseline_boundary`
- `negative_controls`

provider branch stub 是显式命令，不进入 `eval_quality_gate` 默认路径，不进入 local smoke，不影响 fake/local baseline 生成，不影响 runtime 对话路径。

## 验收测试边界

本阶段测试必须证明：

- 默认关闭状态稳定。
- 显式 opt-in 缺参失败。
- fake_provider_stub 配置完整时只返回 not_implemented/dry-run。
- source scan 不包含真实 provider SDK import、真实 API key/env 读取、网络客户端调用。
- baseline 与 negative controls 不被修改。
- eval_quality_gate 默认行为不包含 provider branch stub。
- 本文档可从 `docs/README.md` 发现。

下一阶段如要接入真实 provider，只能在新的显式目标中进行，并必须继续保留默认关闭、延迟导入、key 读取只发生在完整 opt-in 分支、failure fallback 不自动打分的测试门槛。
