# Slice 3 Real LLM Opt-In Config Guard v0

**更新：** 2026-06-22  
**范围：** 为真实 LLM 显式 opt-in 增加默认关闭的本地配置守卫。当前阶段只提供只读配置解析与结构化状态；不读取 API key、不导入 provider SDK、不接真实 LLM、不改 runtime、不进入 `scripts/eval_quality_gate.py` 默认路径。

## 关联材料

- config guard：[../../scripts/real_llm_opt_in_config.py](../../scripts/real_llm_opt_in_config.py)
- explicit opt-in design：[Slice3-real-llm-explicit-opt-in-design-v0.md](Slice3-real-llm-explicit-opt-in-design-v0.md)
- readiness gate：[../../scripts/pre_real_llm_readiness_gate.py](../../scripts/pre_real_llm_readiness_gate.py)
- quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)

## 默认关闭契约

默认调用不传任何真实 LLM 参数，输出结构化状态：

- `config_id=slice3-real-llm-opt-in-config-guard-v0`
- `enabled=false`
- `ok=true`
- `deterministic_default_path=fake-local-v0`
- `uses_real_llm=false`
- `reads_api_keys=false`
- `reads_env=false`
- `imports_provider_sdk=false`
- `enters_quality_gate_default_path=false`

默认关闭时，guard 只解析显式参数，不读取环境变量，不读取 API key，不导入 provider SDK，不发起真实 LLM 调用，不写回 baseline 或 negative controls。

## 显式 opt-in 参数

未来真实 LLM 路径必须同时满足显式参数与外层实现的 opt-in 条件。当前 guard 只验证最小参数：

```powershell
.\backend\venv\Scripts\python.exe scripts\real_llm_opt_in_config.py --json --enable-real-llm --provider <name> --model <name>
```

如果只传 `--enable-real-llm` 但缺少 provider 或 model，guard deterministic 失败：

- `ok=false`
- `missing_provider`
- `missing_model`
- `uses_real_llm=false`
- `reads_api_keys=false`

这表示配置不满足显式 opt-in 的最低要求；它不会尝试读取 key，也不会调用 provider。

## 无 env/key/provider import 边界

当前 guard 的边界固定为：

- 无 env/key/provider import 边界。
- 不读取 API key。
- 不读取环境变量。
- 不导入 provider SDK。
- 不接真实 LLM。
- 不做网络调用。
- 不进入 `scripts/eval_quality_gate.py` 默认路径。
- 不改 fake/local runtime。
- 不新增正式 eval 场景。

如果后续阶段需要读取真实 key 或导入 provider SDK，必须在新的显式 opt-in 目标里单独实现，并增加 source scan、默认路径隔离、artifact 隔离和 failure fallback 测试。

## 测试覆盖

当前测试覆盖：

- 默认关闭状态。
- 显式 opt-in 缺 provider/model 时 deterministic 失败。
- 默认路径不读 env/API key。
- source 不包含 provider SDK import。
- `eval_quality_gate` 默认行为不包含 config guard。
- 本文档可从 `docs/README.md` 发现。

验收仍以 readiness gate、quality gate、后端 pytest、warnings-as-errors pytest 和 compileall 为准。
