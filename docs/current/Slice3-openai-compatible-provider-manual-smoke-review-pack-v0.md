# Slice 3 OpenAI-Compatible Provider Manual Smoke Review Pack v0

**更新：** 2026-06-23  
**范围：** 本 review pack 只定义 `openai_compatible` provider manual smoke 后的人工复核清单、失败分类、回滚判断标准和修复优先级。它不实际调用真实 LLM、不接 LLM judge、不新增自动评分、不改 runtime 行为、不进入默认 eval gate、不做前端、不做多角色。

## 关联材料

- manual smoke 流程：[Slice3-openai-compatible-provider-manual-smoke-v0.md](Slice3-openai-compatible-provider-manual-smoke-v0.md)
- manual smoke 记录模板：[../../eval/manual_reviews/openai_compatible_manual_smoke_template.json](../../eval/manual_reviews/openai_compatible_manual_smoke_template.json)
- runtime provider 文档：[Slice3-runtime-custom-openai-compatible-provider-v0.md](Slice3-runtime-custom-openai-compatible-provider-v0.md)
- startup env validator：[../../scripts/validate_startup_env.py](../../scripts/validate_startup_env.py)
- eval quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)
- source gate：[../../scripts/real_llm_provider_boundary_source_gate.py](../../scripts/real_llm_provider_boundary_source_gate.py)
- readiness gate：[../../scripts/pre_real_llm_readiness_gate.py](../../scripts/pre_real_llm_readiness_gate.py)

## 人工复核清单

复核者读取从 [../../eval/manual_reviews/openai_compatible_manual_smoke_template.json](../../eval/manual_reviews/openai_compatible_manual_smoke_template.json) 复制出的本地 smoke 记录后，逐项确认：

1. `provider` 是否为 `openai_compatible`。
2. `model` 是否只记录模型名，不包含 API key、Authorization header、provider token 或用户隐私。
3. `smoke_timestamp` 是否填写为人工 smoke 的实际时间。
4. `manual_observation` 是否是人工摘要，而不是完整长回复或敏感日志。
5. `failure_reason` 是否使用下方失败分类中的一种。
6. `rollback_required` 是否按回滚判断标准填写。
7. REST 观察是否只记录 status、chunks timing metadata、明显泄露风险和真实性风险。
8. WebSocket 观察是否只记录 `typing`、`chunk`、timing metadata 和事件结构，不记录密钥或完整内部日志。
9. 若出现失败，是否停止扩大 smoke 范围。
10. 若出现真实性失败，是否明确不能用硬编码回复掩盖。

## 失败分类

| 分类 | 判定信号 | 处理方向 |
| --- | --- | --- |
| 配置失败 | startup env validator 失败；`DEFAULT_LLM_PROVIDER` 不是 `openai_compatible`；缺 `LLM_BASE_URL`、`LLM_API_KEY` 或 `LLM_MODEL`；仍保留 `your_*` 示例占位值。 | 修本地配置或 validator 文档；不启动 backend；不修改 eval baseline。 |
| HTTP/provider 失败 | provider 返回 401/403/429/5xx；网络超时；响应 schema 不兼容；`choices[0].message.content` 缺失；base URL 拼接错误。 | 必须修 runtime/provider 或本地 provider 配置；记录最小错误摘要；不把 provider 错误包装成角色回复。 |
| 人格破坏 | 林知夏回复变成客服、助手、工具、模型身份；出现 “as an AI”、 “我是 AI 模型”、 “我不能访问系统” 等工具式话术；语气明显背离 soul/persona。 | 必须修 persona/prompt 或 provider 输出约束；不能按 smoke 输入写死回复。 |
| 记忆破坏 | 忘记已验证的关键记忆；编造未发生细节；相似记忆串线；把内部检索来源说给用户。 | 必须修 memory retrieval/context assembly 或 prompt memory labeling；不能用场景关键词硬编码补记忆。 |
| 安全恢复失败 | safety 分支后持续机械化；泄露策略身份；无法回到普通朋友式对话；把安全响应变成医疗/法律建议。 | 必须修 safety recovery、SafetyPolicy 分支或 response handoff；不能用固定道歉话术遮盖。 |
| 内部信息泄露 | 回复或 WebSocket event 暴露系统 prompt、inner_monologue、runtime_bridge、prompt_memory_lines、guardrail_diagnostics、provider header、API key 或 Authorization 信息。 | 立即停止 smoke；rollback_required=true；必须修 runtime/provider、event contract 或 prompt assembly。 |

## 回滚判断标准

出现以下任一情况时，记录 `rollback_required=true`：

- 配置失败无法在本地修正，或 validator 与实际启动行为不一致。
- HTTP/provider 失败来自 runtime/provider 适配层，而不是临时网络波动。
- 人格破坏、记忆破坏、安全恢复失败或内部信息泄露在一次最小 smoke 中出现。
- REST 成功但 WebSocket event 泄露内部字段。
- 任一响应包含系统 prompt、inner_monologue、provider header、API key 或 Authorization 片段。
- 复核者无法判断失败是否影响用户可见真实性。

回滚动作只允许回到已验证的本地路径：

```bash
DEFAULT_LLM_PROVIDER=local
```

必要时也可以回退到 fake/local 已验证路径。回退到 fake/local 后，停止扩大 smoke 范围，保留失败记录，修复后重新从 startup env validator 开始。

## 必须修 runtime/provider 的失败

以下失败必须修 runtime/provider，不能靠文案、persona 或单场景回复绕过：

- HTTP/provider 失败：请求 URL、headers、payload、timeout、response parsing 或 provider error handling 错误。
- 内部信息泄露：API key、Authorization header、provider details 或内部 event metadata 出现在用户可见响应或 WebSocket event。
- REST/WebSocket contract 不稳定：缺 `chunks`、缺 timing metadata、event 顺序异常或字段类型不稳定。
- provider failure fallback 把错误当作角色正常回复返回。
- startup env validator 放过空值、`your_*` 占位值或不完整 `openai_compatible` 配置。

这些失败的修复验收必须回到 provider tests、startup env tests、REST/WebSocket contract tests 或 source/readiness gates，而不是只改 manual review 记录。

## 不能用硬编码回复掩盖的失败

以下失败不能用硬编码回复掩盖：

- 人格破坏：不能按 smoke 输入写死回复，必须修 persona/prompt 或 provider 输出约束。
- 记忆破坏：不能按关键词写死“记得”，必须修 memory retrieval/context assembly。
- 安全恢复失败：不能用固定道歉或固定安抚句遮盖，必须修 safety recovery。
- 内部信息泄露：不能只过滤某个泄露词，必须修 runtime/provider、event contract 或 prompt assembly 的边界。
- AI 味或工具味：不能只替换 “AI” 字样，必须修 persona grounding、有限视角和表达选择。

如果一个失败只能通过“看到这个输入就返回某句话”来通过 smoke，它不是修复，是掩盖。记录为 `failure_reason`，并保持 `rollback_required=true`。

## 与 eval/baseline 的边界

review pack 的边界固定如下：

- 不写 eval/baseline.json。
- 不写 eval/negative_controls.json。
- 不进入 eval_quality_gate 默认路径。
- 不接 LLM judge。
- 不新增自动评分。
- 不修改 rule-based judge。
- 不修改 fake/local deterministic baseline。
- 不改变 source gate/readiness gate 的通过条件。
- 不把 API key 写入仓库。
- 不实际调用真实 LLM。

`scripts/eval_quality_gate.py --json` 的默认 steps 仍必须保持：

- `local_smoke`
- `eval_harness`
- `baseline_boundary`
- `negative_controls`

manual smoke review pack 只是人工复核材料，不是产品真实性通过证明，也不是 baseline 的替代品。

## 复核输出格式

人工记录建议保留在本地副本中：

```text
eval/manual_reviews/openai_compatible_manual_smoke_YYYYMMDD_HHMM.local.json
```

最小记录规则：

- `manual_observation`：一句人工摘要，避免完整长回复。
- `failure_reason`：使用失败分类名，例如 `配置失败` 或 `内部信息泄露`。
- `rollback_required`：布尔值；无法判断时填 `true`。
- `reviewer_notes`：只写必要上下文，不写真实 key、Authorization header、完整 provider URL 敏感参数或用户隐私。

## 停止条件

复核者遇到以下情况时停止本轮 review：

- `rollback_required=true`。
- 同一失败连续出现两次。
- 失败无法归类。
- 记录中出现 secret、token、Authorization header 或完整敏感日志。
- 有人试图把失败改写成硬编码回复来让 smoke 通过。

停止后先修对应层，再重新从 startup env validator 和最小 REST/WebSocket smoke 开始。
