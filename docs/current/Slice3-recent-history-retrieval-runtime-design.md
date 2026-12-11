# Slice 3 Recent History Retrieval Runtime Design v0

**更新：** 2026-06-22  
**范围：** 基于 eval-only `retrieval_probe` 证据，设计是否把 recent conversation history 纳入真实 retrieval query，并记录 Slice 3 Recent History Retrieval Runtime Hook v0 的最小实现结果。设计阶段只产出文档；Hook v0 已接入真实 retrieval path，但不改 fake/local 回复、不改 judge 分数、不新增 eval 场景数量、不接真实 LLM、不新增真实 LLM judge、不做前端、不做多角色。

## 关联材料

- Runtime bridge 文档：[Slice3-eval-runtime-bridge.md](Slice3-eval-runtime-bridge.md)
- 多轮检索上下文设计：[Slice3-multi-turn-retrieval-context-design.md](Slice3-multi-turn-retrieval-context-design.md)
- 当前基线：[../../eval/baseline.json](../../eval/baseline.json)
- 目标场景：[../../eval/scenarios/long_memory_multi_turn.json](../../eval/scenarios/long_memory_multi_turn.json)

当前 baseline 仍保持：

- baseline_id: `slice2-scenario-gap-expansion-v0`
- runtime: `fake-local-v0`
- scenario_count: 12
- runtime_bridge scope: `retrieval_path_only`

## Probe 证据

`Slice 3 Eval Query Context Retrieval Probe v0` 已在 eval bridge 中提供 `retrieval_probe`，但它仍是 eval-only metadata，不迁入产品运行时。

`long_memory_multi_turn 第 3 轮` 的核心证据：

- Hook v0 后，正式 `prompt_memory_lines` 已能召回“小黑/挑食”记忆。
- `retrieval_probe.current_message_only_prompt_memory_lines` 仍为空，说明旧 current-only 路径在该 turn 中不能召回“小黑/挑食”记忆。
- `retrieval_probe.effective_query_prompt_memory_lines` 可以召回包含“小黑/挑食”的记忆。
- `retrieval_probe.changed == true`，说明 `current_message_only` 与 `query_context.effective_query` 两条检索路径存在可观察差异。

这个证据不能被写成真实 LLM 质量通过。它只说明：如果把 recent visible history 纳入 retrieval query，当前 deterministic eval 能看到更强的记忆召回信号。

## 运行时影响面

### AgentService._build_prompt

当前真实路径仍是 `AgentService._build_prompt(history=[], current_message=...)`。如果后续实现 recent history retrieval，最小影响面应该是 prompt 构造前的 retrieval query 组装，而不是把完整 recent history 原样暴露给角色回复。

设计约束：

- `history` 仍用于对话上下文表达；retrieval query 应是单独构造的内部输入。
- 不把 `query_context.effective_query` 直接写入 system prompt 可见文本。
- 不让角色在外部表达中解释“我检索到了”“根据历史记录”。

### MemoryStream.retrieve 输入

当前输入等价于 `current_message`。后续推荐把输入改为一个 deterministic retrieval query：

```text
current_message
+ 最近 1-2 轮角色可见 user/agent 消息
```

该 query 只进入 `MemoryStream.retrieve`，不直接成为角色回复素材。窗口过宽会增加相似记忆污染，窗口过窄会继续暴露多轮代词承接断裂。

### REST fast path contract

REST fast path 不应因为检索 query 扩展而改变外部响应结构。后续实现时应保持：

- 现有 message/chunks/timing metadata contract 不破坏。
- 不引入真实 sleep。
- 不在 REST response 中暴露内部 retrieval query。
- 如果为了测试添加 metadata，只能放在 eval 或明确的 debug/test-only 路径中。

### WebSocket event contract

WebSocket event contract 不应暴露 retrieval internals。后续实现时应保持：

- `message_chunk`、`typing`、`silence` 等事件结构稳定。
- 不新增面向用户的 retrieval query 字段。
- 不把 recent history query 发送给客户端。
- 只用现有 smoke 测试确认事件顺序和 payload contract 不破坏。

### eval baseline 与 smoke 测试

后续实现如果改变真实 retrieval path，需要重新生成 eval baseline，但仍应保持 deterministic：

- eval baseline deterministic 且 scenario_count=12。
- `long_memory_multi_turn 第 3 轮` 应能在正式 `prompt_memory_lines` 中看到“小黑/挑食”记忆。
- `similar_memory_interference` 不能因为引入 recent history 而把杯子、画桌、小黑、猫粮混成一条事实。
- local smoke、REST smoke、WebSocket event smoke 都必须继续通过。

## 方案比较

| 方案 | 机制 | 真实性 | 有限视角 | AI 味 | 可测试性 | 产品运行时风险 |
| --- | --- | --- | --- | --- | --- | --- |
| 方案 A：保持 current_message only | 继续只把当前用户消息传给 `MemoryStream.retrieve`。 | 低：多轮代词和情绪承接会断。 | 高：不会引入额外上下文。 | 中：角色像单句检索工具。 | 高：输入稳定。 | 低：不改代码，但已知问题保留。 |
| 方案 B：current_message + recent visible history | 把当前消息与最近 1-2 轮角色可见 user/agent 消息组合成 retrieval query。 | 高：更像真实朋友承接“它/刚才那件事”。 | 中高：只读取角色参与过的对话。 | 低：query 不外露时不增加解释感。 | 中高：可用固定 history 和 baseline 验证。 | 中：窗口和话题切换规则必须保守。 |
| 方案 C：deterministic query rewriting | 用规则把“它/刚才那个”等指代改写成实体 query。 | 中：命中时自然，错写时很假。 | 中：必须证明实体来自可见上下文。 | 中高：规则痕迹容易像 NLP 管道。 | 中：中文指代规则负例较多。 | 中高：最容易把错误实体写进 query。 |

## 推荐方案

推荐方案：方案 B，`current_message + recent visible history`。

推荐理由：

- 它直接回应 `retrieval_probe` 证据：`current_message_only_prompt_memory_lines` 弱，而 `effective_query_prompt_memory_lines` 能召回“小黑/挑食”记忆。
- 它不需要修改 `memory_setup` 来迎合测试，因此不会掩盖真实检索设计问题。
- 它比 deterministic query rewriting 更保守，不需要在首版实现中文指代消解。
- 它符合有限视角：只使用角色刚刚看见、参与过的 recent visible history，不读取全局状态或其他角色私有信息。

推荐边界：

- 首版窗口固定为最近 1-2 轮可见 user/agent 消息，与当前 eval `query_context.recent_history_messages` 对齐。
- retrieval query 只用于 `MemoryStream.retrieve 输入`，不直接进入角色外部回复。
- 如果 recent history 与 current_message 明显话题冲突，后续实现应保守回退到 current_message only 或保留 needs_review 诊断。
- 不通过改 fake/local 回复、不改 judge 分数、不新增场景数量来让结果变绿。

## 风险边界与失败模式

### 相似记忆污染

风险：recent history 中出现多个相近生活事件时，检索可能同时召回杯子、画桌、小黑、猫粮，导致角色把事实串线。  
失败模式：话题切换后仍召回上一话题，或者把 `similar_memory_interference` 中两条记忆混为一条。

### 过度召回

风险：history window 太宽会把无关旧话题也纳入 query，使 prompt_memory_lines 变多但更不准确。  
失败模式：当前消息只需要一个实体，结果召回多个时间、地点、物品，角色显得知道太多。

### 有限视角破坏

风险：如果 retrieval query 读取了角色未参与过的对话、全局事件或其他 agent 私有状态，就破坏有限视角。  
失败模式：角色读到未参与过的对话，或引用用户没有对她说过的信息。

### AI 味增强

风险：如果 query 组装或召回证据外露，角色会显得像在解释检索过程。  
失败模式：回复暴露检索或总结痕迹，例如“根据前文”“我检索到你提过”。

## 下一阶段实现边界

如果进入实现阶段，范围应控制为一条最小 runtime patch：

1. 在 `AgentService._build_prompt` 或其调用前新增 retrieval query 构造点。
2. retrieval query 使用 `current_message + recent visible history`，但不改变角色外部回复文本的接口。
3. `MemoryStream.retrieve 输入` 改为该 query，prompt 中仍只放召回后的 memory lines。
4. REST fast path 返回 contract 不破坏。
5. WebSocket event contract 不破坏。
6. eval baseline deterministic 且 scenario_count=12。

暂不做：

- 不实现 deterministic query rewriting。
- 不新增真实 LLM judge。
- 不新增 eval 场景数量。
- 不把 retrieval query 暴露给前端。
- 不做多角色或朋友圈。

## 验收标准

下一阶段若实现方案 B，至少应满足：

- `long_memory_multi_turn 第 3 轮` 的正式 `prompt_memory_lines` 能召回“小黑/挑食”记忆。
- `similar_memory_interference` 仍能区分杯子/画桌与小黑/猫粮，不出现相似记忆污染。
- REST fast path 返回 contract 不破坏。
- WebSocket event contract 不破坏。
- eval baseline deterministic 且 scenario_count=12。
- 不改 fake/local 回复来掩盖检索问题。
- 后端 pytest 全绿。
- warnings-as-errors pytest 全绿。
- compileall 通过。

## Slice 3 Recent History Retrieval Runtime Hook v0

Hook v0 已接入真实 `AgentService._build_prompt -> MemoryStream.retrieve` 路径。实现边界是：`AgentService._build_prompt` 内部用 `current_message + recent visible history` 构造 retrieval query；该 query 只进入 `MemoryStream.retrieve 输入`，不写入角色外部回复、不进入 REST response、不进入 WebSocket event。

当前完成结果：

- `long_memory_multi_turn 第 3 轮` 的正式 `prompt_memory_lines` 已能召回“小黑/挑食”记忆。
- `similar_memory_interference` 仍以独立 memory lines 表示杯子/画桌与小黑/猫粮，没有把两条记忆污染成一条。
- REST fast path contract 已保持稳定，不暴露 retrieval query、`runtime_bridge`、`query_context` 或 `prompt_memory_lines`。
- WebSocket event contract 已保持稳定，不暴露 retrieval query、`runtime_bridge`、`query_context` 或 `prompt_memory_lines`。

Hook v0 仍不实现 deterministic query rewriting，不新增真实 LLM judge，不新增 eval 场景数量，不改 fake/local 回复来掩盖检索问题。

## Slice 3 Retrieval Window Guardrails v0

Guardrails v0 在 Hook v0 的基础上收紧 recent history retrieval：

- history window 仍固定在最近 1-2 轮，也就是最多 4 条角色可见 user/agent 消息。
- 过滤空消息，包括只包含空白字符的消息。
- 过滤非 user/agent 可见消息，避免 system、tool 或其他内部消息进入 retrieval query。
- 如果当前消息没有“它、这个、那个、这件、那件、刚才、上次、后来、继续、还记得、那我”等上下文承接标记，并且当前消息本身有可检索锚点，则视为 topic shift，回退到 current_message only。
- retrieval query 仍只进入 `MemoryStream.retrieve 输入`，不暴露 retrieval query 给 REST response 或 WebSocket event。

当前回归边界：

- `long_memory_multi_turn` 仍命中“小黑/挑食”记忆，因为第三轮“它”触发 recent visible history。
- `similar_memory_interference` 仍保持杯子/画桌与小黑/猫粮为独立 memory lines，不把相似记忆混成一条。
- topic shift 问题会回退到 current_message only，避免把上一话题强行带入新话题检索。

## Slice 3 Retrieval Diagnostics Guardrail Metadata v0

Guardrail Metadata v0 不再改变 retrieval 行为，只把 Guardrails v0 的选择结果写入 eval/runtime_bridge，方便人工复核 baseline：

- `guardrail_diagnostics.used_recent_history`: 正式 retrieval 是否实际使用 recent visible history。
- `guardrail_diagnostics.topic_shift_fallback`: 有可见 history 但因 topic shift 回退到 `current_message only` 时为 `true`。
- `guardrail_diagnostics.filtered_history_count`: 被窗口、空消息、非 user/agent 可见消息或重复当前消息规则过滤掉的 history 条数。
- `guardrail_diagnostics.visible_history_count`: 过滤后仍可见的 user/agent history 条数，最多 4。
- `guardrail_diagnostics.retrieval_query_source`: `current_message_only` 或 `current_message_plus_recent_history`。

边界：

- metadata 只进入 eval/runtime_bridge，用于解释 deterministic baseline。
- REST response 不暴露 `guardrail_diagnostics` 或任何 guardrail 字段。
- WebSocket event 不暴露 `guardrail_diagnostics` 或任何 guardrail 字段。
- 不改 fake/local 回复，不改 judge 分数，不新增 eval 场景数量。

## 设计阶段保留边界

以下边界适用于 Runtime Design v0 阶段；Hook v0 已单独完成最小 runtime 接入：

- 设计阶段不改产品运行时代码。
- 设计阶段不实现真实 runtime 改动。
- 不改 fake/local 回复。
- 不改 judge 分数。
- 不新增 eval 场景数量。
- 不接真实 LLM。
- 不新增真实 LLM judge。
- 不做前端。
- 不做多角色。
