# Slice 3 Real LLM Provider Adapter Contract Stub v0

**更新：** 2026-06-22  
**范围：** 新增默认不启用的 provider adapter 请求/响应契约与 fake adapter stub。它只服务 provider branch stub，不接 runtime，不读取真实 API key，不导入真实 provider SDK，不调用真实 LLM，不新增正式 eval 场景。

## 关联材料

- provider adapter contract：[../../scripts/real_llm_provider_adapter_contract.py](../../scripts/real_llm_provider_adapter_contract.py)
- provider branch stub：[../../scripts/real_llm_provider_branch_stub.py](../../scripts/real_llm_provider_branch_stub.py)
- config guard：[../../scripts/real_llm_opt_in_config.py](../../scripts/real_llm_opt_in_config.py)
- provider branch stub 文档：[Slice3-real-llm-provider-branch-stub-v0.md](Slice3-real-llm-provider-branch-stub-v0.md)
- config guard 文档：[Slice3-real-llm-opt-in-config-guard-v0.md](Slice3-real-llm-opt-in-config-guard-v0.md)
- dry-run shell 文档：[Slice3-real-llm-opt-in-dry-run-adapter-shell-v0.md](Slice3-real-llm-opt-in-dry-run-adapter-shell-v0.md)
- eval quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)

## Contract 目的

`real_llm_provider_adapter_contract.py` 把未来 provider adapter 的边界固定成代码级契约，但当前只允许 `fake_provider_stub`：

- `ProviderAdapterRequest`：描述 provider、model、messages 与 dry-run 请求。
- `ProviderAdapterResult`：描述 ok/status/content/usage/errors 与 no-real-LLM 边界字段。
- `ProviderAdapter`：最小 protocol/interface，只暴露 `generate(request)`。
- `FakeProviderStubAdapter`：deterministic fake adapter，永远返回 dry-run/not_implemented 或 unsupported provider failure fallback。

该 contract 不进入 runtime，也不进入 `eval_quality_gate` 默认路径。它只服务 `real_llm_provider_branch_stub.py`，让 provider branch stub 的返回结构不再是散落的内联 dict。

## 请求/响应边界

`ProviderAdapterRequest.as_dict()` 必须稳定包含：

- `schema_version=1`
- `contract_id=slice3-real-llm-provider-adapter-contract-stub-v0`
- `provider`
- `model`
- `messages`
- `dry_run=true`
- `request_kind=provider_adapter_contract_stub`

`ProviderAdapterResult.as_dict()` 必须稳定包含：

- `ok`
- `status`
- `dry_run=true`
- `not_implemented=true`
- `content=null`
- `finish_reason`
- `usage=null`
- `errors`
- `uses_real_llm=false`
- `reads_api_keys=false`
- `imports_provider_sdk=false`

这些字段是下一阶段真实 provider 接入前的测试边界，不代表已经可以调用真实 provider。

## Failure Fallback

当前 failure fallback 只有一类 adapter 级失败：

- provider 不是 `fake_provider_stub` 时返回 `status=unsupported_provider_stub`。

provider branch stub 仍先复用 config guard 处理显式 opt-in 缺参；只有 provider/model 完整且 provider 为 `fake_provider_stub` 时，才会构造 `ProviderAdapterRequest` 并调用 `FakeProviderStubAdapter`。

所有结果都必须保持：

- uses_real_llm=false
- reads_api_keys=false
- imports_provider_sdk=false
- 不读取真实 API key
- 不导入真实 provider SDK
- 不调用真实 LLM
- 不改 runtime
- 不新增正式 eval 场景
- 不写 baseline/negative controls

## 默认路径隔离

`scripts/eval_quality_gate.py` 默认 steps 仍只能是：

- `local_smoke`
- `eval_harness`
- `baseline_boundary`
- `negative_controls`

provider adapter contract 是显式 provider-branch 内部依赖，不进入 local smoke，不进入 baseline 生成，不进入 negative controls，不影响 fake/local deterministic 路径。

## 下一阶段前置条件

如果后续要把 fake adapter 替换为真实 provider adapter，必须先新增测试证明：

- 默认路径不导入真实 provider SDK。
- 默认路径不读取真实 API key。
- 只有完整显式 opt-in 分支才能读取 key。
- provider 调用失败、超时、不可解析输出都不能自动写分数。
- 真实 provider 输出只能写入独立 manual review artifact，不能写 baseline/negative controls。
