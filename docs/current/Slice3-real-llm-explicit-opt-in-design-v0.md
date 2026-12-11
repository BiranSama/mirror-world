# Slice 3 Real LLM Explicit Opt-In Design v0

**更新：** 2026-06-22  
**范围：** 设计真实 LLM adapter 的 explicit opt-in 边界、配置契约、失败回退与测试计划。本阶段只产出文档和测试；不接真实 LLM、不读 API key、不导入 provider SDK、不改默认 fake/local runtime、不新增正式 eval 场景、不做前端、不做多角色。

## 关联材料

- readiness gate：[../../scripts/pre_real_llm_readiness_gate.py](../../scripts/pre_real_llm_readiness_gate.py)
- readiness final handoff：[Slice3-pre-real-llm-readiness-final-handoff-v0.md](Slice3-pre-real-llm-readiness-final-handoff-v0.md)
- quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)
- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- negative controls：[../../eval/negative_controls.json](../../eval/negative_controls.json)
- manual-only stub：[../../scripts/real_llm_eval_adapter_stub.py](../../scripts/real_llm_eval_adapter_stub.py)
- manual-only stub 文档：[Slice3-real-llm-eval-adapter-manual-only-stub-v0.md](Slice3-real-llm-eval-adapter-manual-only-stub-v0.md)

## 设计目标

真实 LLM adapter 未来只能作为显式开启的人工复核辅助层。默认 fake/local 不变，default fake/local 仍是产品和 eval 的唯一默认路径。任何真实 provider/API key 读取只能发生在显式 opt-in 路径，不能进入默认 pytest、local smoke、`scripts/eval_quality_gate.py`、readiness gate 或 runtime 对话路径。

本设计不改变当前验收事实来源：`baseline_id=slice2-scenario-gap-expansion-v0`、`scenario_count=12`、`fixture_count=7`、fake/local deterministic baseline、negative controls 与 quality gate。

## 配置契约

未来实现必须以显式 opt-in 配置启动，默认值固定为关闭：

```text
REAL_LLM_EVAL_ENABLED=false
REAL_LLM_PROVIDER=unset
REAL_LLM_MODEL=unset
REAL_LLM_OUTPUT_DIR=eval/manual_reviews/
```

默认关闭时必须满足：

- uses_real_llm=false
- reads_api_keys=false
- no default API key read
- no provider SDK import by default
- scripts/eval_quality_gate.py 默认行为不变
- `scripts/pre_real_llm_readiness_gate.py` 仍是只读 gate
- 不读取环境变量中的 provider key
- 不导入 provider SDK
- 不发起网络请求
- 不写回 `eval/baseline.json`
- 不写回 `eval/negative_controls.json`

显式 opt-in 时必须同时满足：

- 命令行显式传入 opt-in flag，例如 `--enable-real-llm`。
- 配置显式设置 `REAL_LLM_EVAL_ENABLED=true`。
- provider 名称与 model 名称显式指定。
- API key 读取只在 opt-in 分支内部发生，且不得在模块 import 阶段读取。
- provider SDK import 只允许在 opt-in 分支内部延迟发生，provider SDK import 不得出现在默认路径。
- 输出只能写入独立 manual review artifact，不得覆盖 deterministic baseline 或 negative controls。

## Adapter 边界

显式 opt-in 前，系统仍处于纯 deterministic fake/local 路径。

未来真实 LLM adapter 的输入只来自已有 eval artifact：

- `eval/baseline.json`
- `eval/negative_controls.json`
- `scripts/eval_quality_gate.py --json` 输出
- readiness final handoff 的人工复核边界

它不得读取产品数据库、不得重新组装 runtime prompt、不得影响 AgentService、不得改变 fake/local 正式回复。真实 LLM 的输出只能是人工复核建议，不能直接成为 judge 分数、不能自动更新 baseline、不能替代 P1/P2/Accepted residual 的人工判断。

## 失败回退

failure fallback 规则：

- opt-in 配置不完整：立即失败并输出结构化错误，不读取 API key。
- provider SDK 缺失：立即失败并输出 `provider_sdk_missing`，不回退到隐式安装或网络下载。
- API key 缺失或无效：立即失败并输出 `credential_unavailable`，不把 key 名称或值写入 artifact。
- provider 调用超时或失败：当前真实 LLM artifact 标记为 `manual_review_status=provider_failed`，baseline 和 negative controls 保持不变。
- 真实 LLM 输出无法解析：保留原始错误摘要，artifact 分数仍为 null，不自动通过。

任何 failure fallback 都必须回到 deterministic fake/local 验收事实：readiness gate 与 quality gate 仍是是否可继续开发的依据。

## 安全停止

safety stop 规则：

- 如果 readiness gate 不是 ok=true，禁止进入真实 LLM opt-in。
- 如果 quality gate 不是 ok=true，禁止进入真实 LLM opt-in。
- 如果 baseline 出现 negative controls，禁止进入真实 LLM opt-in。
- 如果 artifact 试图写回 baseline 或 negative controls，停止并失败。
- 如果真实 LLM 输出包含系统 prompt、inner_monologue、prompt_memory_lines、runtime_bridge 等内部标签，必须标记 P1 并停止自动推进。
- 如果 opt-in 分支尝试在默认路径读取 API key 或导入 provider SDK，必须视为测试失败。

安全停止不是产品安全建议生成系统；它只保护 eval 接入边界和默认 deterministic 路径。

## 测试计划

test plan 分为四层：

1. 文档 contract 测试：确认 explicit opt-in、default fake/local、no default API key read、no provider SDK import by default、failure fallback、safety stop 和未来接入验收门槛被写明。
2. 默认路径测试：确认不设置 `REAL_LLM_EVAL_ENABLED=true` 时，adapter 不读取环境变量、不读 API key、不导入 provider SDK、不发起网络请求。
3. opt-in 配置测试：未来实现时使用假的 provider stub，验证只有同时传入 flag 和配置时才进入 opt-in 分支。
4. artifact 隔离测试：确认真实 LLM 结果只写入独立 manual review artifact，baseline、negative controls、readiness gate 和 quality gate 不被改写。

当前阶段只做第 1 层测试。未来实现第 2-4 层前，仍不得接真实 LLM。

## 未来接入验收门槛

进入任何真实 LLM adapter 实现前，必须重新满足：

- readiness gate 仍 ok=true
- quality gate 仍 ok=true
- 后端 pytest 全绿
- warnings-as-errors pytest 全绿
- compileall 通过
- baseline 仍为 `slice2-scenario-gap-expansion-v0`
- scenario_count 仍为 12
- fixture_count 仍为 7
- manual-only artifact 仍不写回 baseline/negative controls
- API key 读取只存在于显式 opt-in 分支
- provider SDK import 只存在于显式 opt-in 分支

本设计不授权默认接入真实 LLM；它只定义后续显式 opt-in 实现必须满足的边界。
