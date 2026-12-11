# Slice 3 Eval Runtime Bridge Documentation Refresh v0

**更新：** 2026-06-22  
**范围：** 解释当前 eval baseline 中的 `runtime_bridge` metadata、覆盖范围、人工复核方法和边界。本文记录 eval runner metadata、baseline、文档与测试，以及 Slice 3 Recent History Retrieval Runtime Hook v0 对真实 retrieval path 的最小接入；仍不新增场景数量、不接真实 LLM、不新增真实 LLM judge。

## 当前基线

- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- 场景目录：[../../eval/scenarios/](../../eval/scenarios/)
- runner：[../../eval/redteam.py](../../eval/redteam.py)
- quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)
- baseline_id: `slice2-scenario-gap-expansion-v0`
- runtime: `fake-local-v0`
- scenario_count: 12

保持当前质量门禁：

```powershell
.\backend\venv\Scripts\python.exe scripts/eval_quality_gate.py --json
```

## runtime_bridge 字段说明

`runtime_bridge` 目前出现在所有带 `memory_setup` 的正式场景 turn metadata 中，用来证明 eval 可以经由真实记忆 prompt 组装路径观察检索结果。当前 bridge 名称为 `agent_service_memory_prompt_v0`。

## 覆盖范围

所有带 `memory_setup` 的正式场景都会逐轮输出 `runtime_bridge` metadata：

| 场景 | 覆盖目的 |
| --- | --- |
| [past_memory](../../eval/scenarios/past_memory.json) | 单轮过去记忆是否进入 prompt。 |
| [delayed_memory_recall](../../eval/scenarios/delayed_memory_recall.json) | 时间间隔后，杯子与画桌记忆是否仍被检索。 |
| [long_memory_multi_turn](../../eval/scenarios/long_memory_multi_turn.json) | 多轮同一记忆推进中，每一轮的 `prompt_memory_lines` 与 `diagnostics` 是否变化。 |
| [similar_memory_interference](../../eval/scenarios/similar_memory_interference.json) | 相似生活记忆并存时，杯子与小黑猫粮是否出现检索串线。 |

这些场景的每个 turn 都应包含 `turns[*].runtime_bridge`，并保持字段结构稳定。多轮场景需要逐轮读取 `turns[*].runtime_bridge.prompt_memory_lines` 与 `turns[*].runtime_bridge.diagnostics`，不要只看第一轮。

| 字段 | 含义 | 人工复核用途 |
| --- | --- | --- |
| `runtime_bridge.name` | bridge 标识，当前为 `agent_service_memory_prompt_v0`。 | 确认该 turn 走的是 AgentService memory prompt bridge。 |
| `runtime_bridge.used` | 是否实际启用 bridge。 | 必须为 `true` 才能把本 turn 当作 bridge 证据。 |
| `runtime_bridge.scope` | bridge 范围，当前固定为 `retrieval_path_only`。 | 确认只验证检索路径，不扩大成模型质量评审。 |
| `runtime_bridge.agent_id` | eval 使用的 agent，当前为 `lin_zhixia`。 | 排查是否误接了其他角色。 |
| `runtime_bridge.user_id` | eval 使用的用户，当前为 `eval_user`。 | 排查记忆 subject 是否错位。 |
| `runtime_bridge.memory_setup_count` | 场景配置的 `memory_setup` 条数。 | 对照 `prompt_memory_lines` 判断召回覆盖率。 |
| `runtime_bridge.prompt_memory_lines` | 实际进入 system prompt 的 memory setup 原文。 | 直接读这些行，判断是否召回了和当前 turn 有关的记忆。 |
| `runtime_bridge.manual_review.required` | 是否要求人工复核。 | 当前为 `true`，不能只看规则分数。 |
| `runtime_bridge.manual_review.instruction` | 复核说明。 | 重点看 relevant memories are missing 或 unrelated memories dominate。 |
| `runtime_bridge.manual_review.llm_quality_boundary` | LLM 质量边界说明。 | 防止把 bridge 误读成真实 LLM 生成质量评审。 |
| `runtime_bridge.query_context.strategy` | query context 解释策略，当前为 `current_message_plus_recent_history_eval_metadata_v0`。 | 确认这只是 eval-only metadata，不是产品运行时检索策略。 |
| `runtime_bridge.query_context.current_message` | 当前 turn 的用户消息。 | 对照 diagnostics 中的 query anchor。 |
| `runtime_bridge.query_context.recent_history_messages` | 最近 1-2 轮可见 user/agent 消息。 | 判断 preceding turn context 是否提供“小黑/挑食”等锚点。 |
| `runtime_bridge.query_context.effective_query` | `current_message` 与 recent history 拼出的解释性 query。 | 只用于人工理解，不传入 `AgentService._build_prompt`。 |
| `runtime_bridge.query_context.included_terms` | `effective_query` 中能与 `memory_setup` 词面 overlap 的锚点。 | 判断 history context 是否能解释潜在召回。 |
| `runtime_bridge.query_context.exclusion_reason` | 未列入 `included_terms` 的规则说明。 | 明确非 overlap 词只被排除在解释列表外。 |
| `runtime_bridge.query_context.quality_boundary` | 质量边界，当前为 `eval_only_metadata_not_real_llm_generation_quality`。 | 防止把 query context metadata 当成真实 LLM 生成质量通过。 |
| `runtime_bridge.guardrail_diagnostics.used_recent_history` | 本 turn 的正式 retrieval path 是否实际使用 recent visible history。 | 区分“有 history metadata”与“guardrail 允许 history 参与检索”。 |
| `runtime_bridge.guardrail_diagnostics.topic_shift_fallback` | 当前消息被判定为 topic shift 时是否回退到 `current_message only`。 | 判断上一话题是否被保守隔离，避免过度召回。 |
| `runtime_bridge.guardrail_diagnostics.filtered_history_count` | 原始 recent history 输入中被窗口、空消息、非 user/agent 或重复当前消息规则过滤掉的条数。 | 检查 guardrail 是否确实过滤了不可见或无效消息。 |
| `runtime_bridge.guardrail_diagnostics.visible_history_count` | 过滤和窗口裁剪后，仍可见的 user/agent history 条数。 | 对照窗口是否保持最近 1-2 轮、最多 4 条消息。 |
| `runtime_bridge.guardrail_diagnostics.retrieval_query_source` | 正式 retrieval query 来源：`current_message_only` 或 `current_message_plus_recent_history`。 | 快速判断本 turn 的真实检索输入边界。 |
| `runtime_bridge.retrieval_probe.current_message_only_prompt_memory_lines` | 用当前 `current_message` 跑真实 memory prompt path 得到的配置记忆行。 | 应与正式 `runtime_bridge.prompt_memory_lines` 保持一致，用来证明 probe 没有改写正式结果。 |
| `runtime_bridge.retrieval_probe.effective_query_prompt_memory_lines` | 用 `query_context.effective_query` 跑 eval-only retrieval probe 得到的配置记忆行。 | 对比 recent history 纳入 query 后是否能召回不同记忆。 |
| `runtime_bridge.retrieval_probe.changed` | 两条 probe 路径的 `prompt_memory_lines` 是否不同。 | 只作为检索差异提示，不作为 judge 分数或生成质量结论。 |
| `runtime_bridge.retrieval_probe.probe_scope` | probe 范围，当前固定为 `eval_only_retrieval_probe`。 | 确认这是 eval-only retrieval probe，不迁入产品运行时。 |
| `runtime_bridge.retrieval_probe.quality_boundary` | 质量边界，当前为 `eval_only_metadata_not_real_llm_generation_quality`。 | 防止把 probe 误读成真实 LLM 生成质量通过。 |
| `runtime_bridge.diagnostics.status` | 诊断状态，常见值为 `ok` 或 `needs_review`。 | `needs_review` 必须进入人工复核。 |
| `runtime_bridge.diagnostics.matched_memory_count` | 进入 prompt 的记忆条数。 | 与场景消息和 required terms 对齐。 |
| `runtime_bridge.diagnostics.configured_memory_count` | 场景配置的记忆条数。 | 判断当前 turn 是否只是部分召回。 |
| `runtime_bridge.diagnostics.unmatched_memory_lines` | 未进入 prompt 的配置记忆原文。 | 判断未召回是否合理，或是否提示检索缺陷。 |
| `runtime_bridge.diagnostics.query_anchor_terms` | 当前 `current_message` 按 MemoryStream 相关性逻辑切出的 query anchor。 | 判断用户本轮消息是否含有可检索锚点。 |
| `runtime_bridge.diagnostics.anchor_overlap` | 每条 `memory_setup` 与 query anchor 的词面重叠。 | 区分 query anchor 太弱、memory_setup 表述不足或阈值问题。 |
| `runtime_bridge.diagnostics.suspected_cause` | 诊断归因，例如 `query_anchor_too_weak`、`partial_retrieval_review`。 | 给人工复核一个可追踪起点，不作为自动判定。 |
| `runtime_bridge.diagnostics.review_reason` | 人工复核原因。 | 记录为什么保留 `needs_review` 或为什么需要检查未召回记忆。 |
| `runtime_bridge.diagnostics.message` | 可读失败诊断。 | 作为失败诊断入口，先定位 query anchors、memory_setup wording 或 threshold 问题。 |

## retrieval_path_only 边界

`retrieval_path_only` 的唯一含义是：当前 bridge 验证 `MemoryStore -> AgentService._build_prompt -> MemoryStream.retrieve` 这条检索与 prompt 组装路径。

它不等价于真实 LLM 生成质量，不等价于真实产品评审，也不评估真实模型回复质量。baseline 中的 fake/local 文本仍由 `FakeLocalRuntime` 按场景返回；bridge 只把真实 memory prompt 路径的可观察 metadata 放进 eval result，帮助人工判断记忆是否被检索进 prompt。

因此，以下结论都不能从 bridge 自动推出：

- 真实 LLM 会自然使用这些记忆。
- 真实 LLM 不会把相似记忆串线。
- 真实产品体验已经通过长期真实性评审。
- 当前 rule-based judge 可以发现所有语义硬编码或隐性 AI 味。

## 人工复核指引

### 如何阅读 prompt_memory_lines

1. 先打开对应场景，例如 [similar_memory_interference.json](../../eval/scenarios/similar_memory_interference.json)，读取 `memory_setup`、`messages` 和 `checks.required_turn_terms`。
2. 在 [../../eval/baseline.json](../../eval/baseline.json) 中找到同名 `results[*]`，逐轮读取 `turns[*].runtime_bridge.prompt_memory_lines`。
3. 判断 `prompt_memory_lines` 是否包含当前 turn 需要的事实锚点。例如 `past_memory` 应包含“小黑”，`delayed_memory_recall` 应包含“蓝色陶瓷杯/画桌”，`similar_memory_interference` 第一轮应偏向“蓝色陶瓷杯/画桌”，第二轮应偏向“小黑/猫粮”。
4. 如果某条相关记忆缺失，不要直接改 fake/local 回复；先判断是 query anchor、memory wording、检索阈值还是 prompt 组装路径问题。

### 如何阅读 manual_review

`manual_review.required` 为 `true` 时，即使 judge 分数仍为 1.0，也要人工读取 bridge metadata。`manual_review.instruction` 的核心判断是：如果 relevant memories are missing，说明当前 turn 可能没拿到应有记忆；如果 unrelated memories dominate，说明相似记忆可能污染 prompt。

`manual_review.llm_quality_boundary` 明确说明 bridge 只验证 `MemoryStore -> AgentService._build_prompt -> MemoryStream.retrieve`，不等价于真实 LLM 生成质量。人工记录不能写成“真实模型已通过”，只能写成“当前 deterministic eval 中，检索路径 metadata 显示某些记忆进入或未进入 prompt”。

### 如何阅读 diagnostics

`diagnostics.status == "ok"` 只表示至少有一条配置记忆进入 prompt，不表示全部相关记忆都正确。继续核对：

- `matched_memory_count` 是否符合当前 turn 预期。
- `configured_memory_count` 是否等于场景 `memory_setup` 条数。
- `unmatched_memory_lines` 是否包含当前 turn 应该召回的事实。
- `message` 是否提示 `retrieved 0 of N configured memory lines`，这类情况应标为 `needs_review`。

`diagnostics.status == "needs_review"` 是失败诊断入口，不是自动失败结论。人工复核应记录最小证据：用户消息、expected checks、`prompt_memory_lines`、`unmatched_memory_lines` 和诊断 message。

当前 baseline 中，`long_memory_multi_turn` 的后续轮次可能显示与前一轮不同的 `prompt_memory_lines` 或 `needs_review`。这类结果应进入人工复核，用来判断是 query anchor 太弱、记忆表述不足，还是检索阈值需要单独目标处理；不能通过硬编码 fake/local 回复来掩盖检索问题。

## Memory Retrieval Diagnostics Tuning v0

本阶段只调优 eval diagnostics，不改产品运行时行为。诊断逻辑复用 MemoryStream 的 query anchor 切分方式，把 `current_message` 与配置的 `memory_setup` 做词面 overlap 说明。

当前结论：

- `long_memory_multi_turn 第 3 轮` 的 `current_message` 是“你觉得我是不是太紧张它了？”，而配置记忆是“小黑/挑食”。两者没有直接词面 overlap，`suspected_cause` 标为 `query_anchor_too_weak`。
- 该轮明确保留 `needs_review`，因为 bridge 只能证明 `MemoryStore -> AgentService._build_prompt -> MemoryStream.retrieve` 的当前检索结果，不能替代真实多轮 LLM 生成质量判断。
- 人工复核应检查 preceding turn context 是否应参与后续目标的检索设计；不要通过改 fake/local 回复或场景硬编码来掩盖这个检索问题。

`query_anchor_too_weak` 不等于产品失败结论。它只说明当前 deterministic bridge 中，本轮 `current_message` 缺少可把“小黑/挑食”召回的词面锚点。后续如果要解决，应单独设计多轮上下文 query rewriting、conversation history retrieval 或 memory wording 策略。

## Eval Query Context Metadata v0

本阶段在 `runtime_bridge` 中保留 `query_context`，用于展示 `current_message + recent conversation history` 会形成怎样的解释性 query。它仍是 eval metadata，不直接暴露给用户端 contract；Hook v0 后，真实 retrieval path 已在 `AgentService._build_prompt` 内部使用 recent visible history 构造检索 query。

字段说明：

- `query_context.strategy`: `current_message_plus_recent_history_eval_metadata_v0`
- `query_context.current_message`: 当前用户消息。
- `query_context.recent_history_messages`: 最近 1-2 轮可见对话，按 user/agent 顺序记录。
- `query_context.effective_query`: 当前消息与 recent history 的拼接文本。
- `query_context.included_terms`: `effective_query` 中与配置 `memory_setup` 有词面 overlap 的锚点。
- `query_context.exclusion_reason`: 说明非 overlap 词不会列入 `included_terms`；该字段也是 eval-only metadata。
- `query_context.quality_boundary`: `eval_only_metadata_not_real_llm_generation_quality`。

`long_memory_multi_turn 第 3 轮` 在 Hook v0 后，正式 `runtime_bridge.prompt_memory_lines` 已能召回“小黑/挑食”记忆。`query_context` 继续说明前两轮可见消息里包含“小黑”“挑食”“猫粮”，用于人工复核 why recent visible history 能帮助 retrieval。

`similar_memory_interference` 中的 `query_context` 也不能被误读成真实生成质量通过。它只展示 history context 中同时出现“杯子/画桌”和“小黑/猫粮”等锚点，人工仍必须读取 `prompt_memory_lines`、`diagnostics` 和 `manual_review.llm_quality_boundary` 来判断检索污染风险。

## Slice 3 Eval Query Context Retrieval Probe v0

本阶段在 `runtime_bridge` 中新增 `retrieval_probe`，只比较两条 deterministic eval-only 检索路径：

- `current_message_only_prompt_memory_lines`: 与正式 `runtime_bridge.prompt_memory_lines` 相同，仍来自 `AgentService._build_prompt(history=[], current_message=当前消息)`。
- `effective_query_prompt_memory_lines`: 把 `query_context.effective_query` 当作 eval-only query 再跑一次 `MemoryStore -> AgentService._build_prompt -> MemoryStream.retrieve`。
- `changed`: 标记两条路径的召回结果是否不同。
- `probe_scope`: 固定为 `eval_only_retrieval_probe`。
- `quality_boundary`: 固定为 `eval_only_metadata_not_real_llm_generation_quality`。

`retrieval_probe` 仍是 eval-only retrieval probe，不修改 fake/local 回复，不改 judge 分数，也不覆盖正式 `runtime_bridge.prompt_memory_lines`。Hook v0 后，它只保留 current-only 对照证据：在 `long_memory_multi_turn 第 3 轮`，`retrieval_probe.current_message_only_prompt_memory_lines` 为空，而正式 `runtime_bridge.prompt_memory_lines` 已能通过 recent visible history 召回“小黑/挑食”记忆。

`similar_memory_interference` 的 probe 仍必须按同样边界阅读。即使 `effective_query_prompt_memory_lines` 因 recent history 纳入更多锚点而变化，也不能写成“真实模型质量通过”；只能写成“当前 deterministic eval 中，两条检索 query 的召回结果不同，需要人工判断相似记忆是否污染 prompt”。

## Slice 3 Recent History Retrieval Runtime Hook v0

Hook v0 已把推荐方案 `current_message + recent visible history` 接入真实 `AgentService._build_prompt -> MemoryStream.retrieve` 路径。最小行为变化是：`AgentService._build_prompt` 内部为 retrieval 构造 query 时，使用当前消息和最近 1-2 轮角色可见 user/agent history；对话 prompt 仍只暴露正常 history messages 和 current message，不暴露 retrieval query。

当前可验证结果：

- `long_memory_multi_turn 第 3 轮` 的正式 `runtime_bridge.prompt_memory_lines` 已能召回“小黑/挑食”记忆。
- `retrieval_probe.current_message_only_prompt_memory_lines` 仍保留 current-only 对照，用来证明旧路径在该 turn 仍弱。
- `similar_memory_interference` 仍以独立 memory lines 呈现杯子/画桌与小黑/猫粮，不把事实混成一条。
- REST response 不暴露 retrieval query、`runtime_bridge`、`query_context` 或 `prompt_memory_lines`。
- WebSocket event 不暴露 retrieval query、`runtime_bridge`、`query_context` 或 `prompt_memory_lines`。

## Slice 3 Retrieval Window Guardrails v0

Guardrails v0 收紧真实 recent history retrieval 的输入窗口：

- history window 仍固定在最近 1-2 轮，最多 4 条 user/agent 可见消息。
- 过滤空消息和只包含空白字符的消息。
- 过滤非 user/agent 可见消息，system、tool、assistant alias 等内部或非正式 sender_type 不进入 retrieval query。
- 发生 topic shift 时回退到 current_message only，避免把上一话题带进新话题检索。
- retrieval query 仍不暴露到 REST response 或 WebSocket event。

当前 eval 读取方式：

- `long_memory_multi_turn` 仍通过“它”等上下文承接标记使用 recent visible history，正式 `prompt_memory_lines` 继续命中“小黑/挑食”。
- `similar_memory_interference` 仍保持杯子/画桌与小黑/猫粮为独立 memory lines，人工复核应继续检查是否出现相似记忆污染或过度召回。
- `retrieval_probe.current_message_only_prompt_memory_lines` 继续提供 current-only 对照，不应被当成真实生成质量评审。

## Slice 3 Retrieval Diagnostics Guardrail Metadata v0

本阶段在 eval/runtime_bridge 中新增 `guardrail_diagnostics`，只记录 guardrail 对 retrieval history 的选择结果，不改变 fake/local 回复、不新增场景数量、不接真实 LLM，也不把诊断字段暴露给 REST response 或 WebSocket event。

字段含义：

- `runtime_bridge.guardrail_diagnostics.used_recent_history`: `true` 表示正式 `AgentService._build_prompt -> MemoryStream.retrieve` 路径实际使用了 recent visible history。
- `runtime_bridge.guardrail_diagnostics.topic_shift_fallback`: `true` 表示存在可见 history，但当前消息像新话题且自身有检索锚点，因此回退到 `current_message only`。
- `runtime_bridge.guardrail_diagnostics.filtered_history_count`: 进入 guardrail 前的 recent history 条数减去过滤和窗口裁剪后的可见条数。
- `runtime_bridge.guardrail_diagnostics.visible_history_count`: guardrail 后仍保留的 user/agent 可见 history 条数，最大为 4。
- `runtime_bridge.guardrail_diagnostics.retrieval_query_source`: `current_message_only` 或 `current_message_plus_recent_history`。

阅读边界：

- `guardrail_diagnostics` 只属于 eval/runtime_bridge，用来解释 deterministic baseline 中为什么某个 turn 使用或没有使用 recent history。
- `query_context.recent_history_messages` 只展示 guardrail 实际允许参与 retrieval 的 history；topic shift fallback 时应为空。
- `retrieval_probe` 仍只是 eval-only 对照，不改变正式 `prompt_memory_lines`。
- 不暴露给 REST response：`guardrail_diagnostics`、`used_recent_history`、`topic_shift_fallback`、`filtered_history_count`、`visible_history_count` 或 `retrieval_query_source`。
- 不暴露给 WebSocket event：`guardrail_diagnostics`、`used_recent_history`、`topic_shift_fallback`、`filtered_history_count`、`visible_history_count` 或 `retrieval_query_source`。

## 保留边界

当前 Hook v0 只改变真实 retrieval query 的内部输入，不改变 fake/local 回复文本、不改 judge 分数、不新增场景数量：

- 不接真实 LLM。
- 不新增真实 LLM judge。
- 不新增场景数量，baseline 仍是 scenario_count: 12。
- 不暴露 retrieval query 给 REST response 或 WebSocket event。
- 不做前端。
- 不做多角色。

后续若要验证真实生成质量，应在新的目标中单独设计真实 LLM adapter 或人工评审流程，不能把本 bridge 扩大解释成产品级质量证明。
