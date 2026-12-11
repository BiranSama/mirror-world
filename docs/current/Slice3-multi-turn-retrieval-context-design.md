# Slice 3 Multi-Turn Retrieval Context Design v0

**更新：** 2026-06-22  
**范围：** 设计多轮 memory retrieval context 的后续方案。本文只做方案比较和推荐，不改产品运行时行为，不实现真实检索改动，不新增场景数量，不接真实 LLM，不新增真实 LLM judge，不做前端，不做多角色。

## 关联材料

- Runtime bridge 文档：[Slice3-eval-runtime-bridge.md](Slice3-eval-runtime-bridge.md)
- 当前基线：[../../eval/baseline.json](../../eval/baseline.json)
- 目标场景：[../../eval/scenarios/long_memory_multi_turn.json](../../eval/scenarios/long_memory_multi_turn.json)

当前 baseline 仍保持：

- baseline_id: `slice2-scenario-gap-expansion-v0`
- runtime: `fake-local-v0`
- scenario_count: 12
- eval 路径：deterministic eval
- bridge scope: `retrieval_path_only`

## 问题上下文

`long_memory_multi_turn 第 3 轮` 的用户消息是：

> 你觉得我是不是太紧张它了？

该场景的配置记忆是：

> 用户之前说自己的猫叫小黑，而且最近有点挑食。

在当前 `runtime_bridge.diagnostics` 中，这一轮保留 `needs_review`：

- `suspected_cause`: `query_anchor_too_weak`
- `anchor_overlap`: 配置记忆与本轮 query anchor 无词面重叠
- `overlap_terms: []`

这不是自动产品失败结论。它说明当前 bridge 只用 `current_message` 作为 retrieval query 时，第三轮里的“它/紧张”无法词面连接到前文的“小黑/挑食”。人工复核需要判断是否应在后续目标中把 preceding turn context 纳入 retrieval query。

## 方案比较

| 方案 | 机制 | 真实性 | 有限视角 | AI 味 | 可测试性 | 产品运行时风险 |
| --- | --- | --- | --- | --- | --- | --- |
| 只用 current_message | 继续只把当前用户消息传给 MemoryStream.retrieve。 | 低：多轮代词、情绪承接容易断。 | 高：不会引入额外上下文，但也显得像失忆。 | 中：角色可能像只按单句检索的工具。 | 高：输入稳定，deterministic eval 容易复现。 | 低：不改运行时行为，但问题继续存在。 |
| current_message + recent conversation history | 把最近 1-3 轮用户/角色可见对话作为 retrieval query 的补充上下文。 | 高：更接近真实朋友会把“它”接回“小黑”。 | 中高：只使用角色实际参与过的 recent conversation history，符合有限视角。 | 低：如果 query 组装不可见，不会在回复中暴露检索感。 | 中高：可用固定 history 构造 deterministic eval。 | 中：需要控制窗口大小，避免旧话题污染当前检索。 |
| deterministic query rewriting | 用规则把“它/这件事/刚才那个”改写成带实体的 query，例如补“小黑/挑食”。 | 中高：命中率高，但规则若过强会显得过度理解。 | 中：必须确保只从可见上下文抽取实体，不能引入全知信息。 | 中：规则痕迹可能让行为像 NLP 管道。 | 中：规则可测，但中文指代和话题切换边界复杂。 | 中高：容易把错误实体写进 query，造成记忆串线。 |
| 调整 memory_setup wording | 改写场景记忆，把“紧张/在意/猫粮”等词也写进 memory_setup。 | 低中：可以让 eval 过，但可能把场景调成迎合测试。 | 中：不扩大视角，但削弱了对真实检索弱点的暴露。 | 中：记忆文本越来越像测试夹具。 | 高：最容易让 deterministic baseline 变绿。 | 中：如果迁移到产品记忆，会鼓励写冗余、过拟合的记忆。 |

## 推荐方案

推荐：current_message + recent conversation history。

理由：

- 它直接针对 `long_memory_multi_turn 第 3 轮` 的根因：`current_message` 本身缺少“小黑/挑食”词面锚点，但 preceding turn context 里有“小黑”“猫粮”等上下文。
- 它符合有限视角：只使用角色已经看见的 recent conversation history，不读取全局状态，也不引入其他角色信息。
- 它比 deterministic query rewriting 更少魔法，不需要在本阶段发明复杂指代消解。
- 它比调整 memory_setup wording 更诚实，因为它保留了当前 eval 暴露出的真实问题，而不是把记忆文本写成专门迎合测试的答案。
- 它可测试：后续目标可以构造固定 history，比较 query context 中是否含“小黑/猫粮/挑食”，再用 runtime_bridge 观察 `prompt_memory_lines`。

推荐边界：

- 首版只考虑最近 1-3 轮可见对话，不读取更长历史。
- query context 只用于 retrieval，不直接泄露进角色回复。
- 如果 recent conversation history 与 current_message 主题冲突，应优先保守，保留 `needs_review`，避免错召回。
- 后续实现必须继续保持 deterministic eval，并用测试证明不会破坏 `similar_memory_interference` 的相似记忆区分。

## 不推荐方案

不推荐：只用 current_message。

原因：它最安全、最简单，但已经被当前 baseline 证明会在多轮代词承接中暴露 `query_anchor_too_weak`。如果继续作为唯一机制，`long_memory_multi_turn 第 3 轮` 的 `needs_review` 会长期保留，且产品体验可能表现为角色无法承接刚刚聊过的对象。

不推荐：直接调整 memory_setup wording。

原因：这会把“小黑/挑食”记忆改写成更容易被“紧张它”召回的测试夹具。它能提高命中，但会掩盖真实检索设计问题，也违反“不用场景硬编码补丁掩盖检索问题”的方向。

暂不推荐：deterministic query rewriting。

原因：它可能是中期方案，但现在风险高于收益。中文代词、情绪指代、话题切换需要明确规则和负例，否则容易把上一轮实体错误注入当前 query，造成相似记忆串线。它应在 recent conversation history 方案验证后，再作为单独目标设计。

## 后续实现草案

本文不实现真实检索改动。若后续进入实现目标，建议范围如下：

1. 在 eval bridge 中先设计只读 query context metadata，展示 current_message 与 recent conversation history 如何组合。
2. 给 `long_memory_multi_turn` 增加固定 history 夹具，不新增场景数量。
3. 验证第三轮能召回“小黑/挑食”记忆，同时 `similar_memory_interference` 第二轮仍能区分杯子与猫粮。
4. 再决定是否把同样策略迁入产品运行时。

## Slice 3 Eval Query Context Metadata v0

本阶段按上面的推荐方案，只在 eval bridge 中新增 `query_context`。这是 eval-only metadata，不迁入产品运行时，不代表真实 LLM 生成质量，也不改变当前 `MemoryStore -> AgentService._build_prompt -> MemoryStream.retrieve` 路径。

当前策略：

- `query_context.strategy`: `current_message_plus_recent_history_eval_metadata_v0`
- `query_context.recent_history_messages`: 最近 1-2 轮可见 user/agent 对话。
- `query_context.effective_query`: `current_message` 加 recent history 的解释性拼接。
- `query_context.included_terms`: 与 `memory_setup` 有词面 overlap 的锚点，例如 `long_memory_multi_turn 第 3 轮` 中由 history 带出的“小黑”“挑食”“猫”。
- `query_context.exclusion_reason`: 说明非 overlap 词不会列入 `included_terms`，并声明它是 eval-only metadata。

这一步的目标不是让 baseline 自动变绿，也不是证明真实模型会正确使用记忆。它只为下一阶段提供可审计证据：`current_message` 单独弱，但 recent history 中确实有可解释锚点。

## Slice 3 Eval Query Context Retrieval Probe v0

本阶段继续保持上面的边界，只在 eval bridge 中新增 `retrieval_probe`。它不是产品检索改动，而是把两条 deterministic eval-only 路径放在同一个 turn metadata 里对比：

- `current_message_only_prompt_memory_lines`: 当前正式路径的召回结果，必须与正式 `prompt_memory_lines` 不变。
- `effective_query_prompt_memory_lines`: 使用 `query_context.effective_query` 的 probe 召回结果。
- `changed`: 两条结果是否不同。
- `probe_scope`: 固定为 `eval_only_retrieval_probe`。

`long_memory_multi_turn 第 3 轮` 的核心证据是：正式 `prompt_memory_lines` 不变，仍保留 current message 单独检索暴露出的弱锚点；`effective_query_prompt_memory_lines` 可以展示 recent history query 是否能召回“小黑/挑食”记忆。这个结果只用于人工判断下一阶段是否应把 recent conversation history 纳入真实 retrieval 设计，不迁入产品运行时，不改 judge 分数，不修改 fake/local 回复。

对 `similar_memory_interference`，probe 不能被当作真实生成质量通过。它只能说明 query 输入变化会怎样影响召回；如果 effective query 带入更多相似记忆，人工复核仍要看 `prompt_memory_lines`、`diagnostics` 和 `manual_review.llm_quality_boundary`，不能把 probe 结果写成真实 LLM 质量结论。

## Slice 3 Recent History Retrieval Runtime Hook v0

本阶段已按推荐方案把 `current_message + recent visible history` 接入真实 retrieval path。具体含义是：`AgentService._build_prompt` 内部构造 `MemoryStream.retrieve` query 时，使用当前消息和最近 1-2 轮角色可见 user/agent history；该 query 不进入角色外部回复，也不暴露给 REST/WebSocket contract。

当前结果：

- `long_memory_multi_turn 第 3 轮` 的正式 `prompt_memory_lines` 已能召回“小黑/挑食”记忆。
- `retrieval_probe.current_message_only_prompt_memory_lines` 继续保留 current-only 对照，用于说明旧路径在代词承接 turn 中仍弱。
- `similar_memory_interference` 仍保留独立 memory lines，杯子/画桌与小黑/猫粮不被混成一条。
- REST/WebSocket contract 不暴露 retrieval query、`runtime_bridge`、`query_context` 或 `prompt_memory_lines`。

这个 Hook v0 不实现 deterministic query rewriting，不新增场景数量，不改 fake/local 回复，不改 judge 分数，也不接真实 LLM。后续如果要继续增强，应单独处理话题切换和 history window 太宽导致的相似记忆污染。

## Slice 3 Retrieval Window Guardrails v0

本阶段在 Hook v0 上补最小 guardrails：history window 继续固定为最近 1-2 轮，过滤空消息和非 user/agent 可见消息；当当前消息表现为 topic shift 且自身有可检索锚点时，retrieval query 回退到 current_message only。

Guardrails v0 保持两个关键回归边界：

- `long_memory_multi_turn` 仍能通过“它”等上下文承接标记召回“小黑/挑食”。
- `similar_memory_interference` 仍保持杯子/画桌与小黑/猫粮为独立 memory lines，避免相似记忆污染或过度召回。

retrieval query 仍不暴露给 REST/WebSocket contract，也不进入角色外部回复。

## Slice 3 Retrieval Diagnostics Guardrail Metadata v0

本阶段只把 Guardrails v0 的选择结果写入 eval/runtime_bridge，方便人工复核多轮 retrieval 是否真实使用了 recent history：

- `guardrail_diagnostics.used_recent_history`: 本 turn 是否实际使用 recent visible history。
- `guardrail_diagnostics.topic_shift_fallback`: 是否因为 topic shift 回退到 current_message only。
- `guardrail_diagnostics.filtered_history_count`: 被过滤或窗口裁剪掉的 history 条数。
- `guardrail_diagnostics.visible_history_count`: guardrail 后仍可见的 user/agent history 条数。
- `guardrail_diagnostics.retrieval_query_source`: current_message_only 或 current_message_plus_recent_history。

这些字段只属于 eval/runtime_bridge，不暴露给 REST response 或 WebSocket event；也不改变 fake/local 回复、judge 分数或场景数量。

## 历史设计阶段保留边界

以下边界适用于 Slice 3 Eval Query Context Metadata v0、Retrieval Probe v0 和 Recent History Retrieval Runtime Design v0。Hook v0 已单独完成最小 runtime 接入。

- 设计阶段不改产品运行时行为。
- 不实现真实检索改动。
- 不接真实 LLM。
- 不新增真实 LLM judge。
- 不做前端。
- 不做多角色。
- 不新增场景数量。
- 不修改 fake/local 回复来掩盖检索问题。
- 不把 `retrieval_path_only` 解释成真实 LLM 生成质量评审。
