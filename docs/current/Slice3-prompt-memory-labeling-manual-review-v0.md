# Slice 3 Prompt Memory Labeling Manual Review v0

**更新：** 2026-06-22  
**范围：** 基于当前 deterministic baseline 对 prompt memory labeling runtime patch 做一次人工复核记录。本阶段只记录复核结论，不改运行时行为、不新增场景、不改 fake/local 回复、不接真实 LLM、不新增真实 LLM judge。

## 关联材料

- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- `long_memory_multi_turn` 场景：[../../eval/scenarios/long_memory_multi_turn.json](../../eval/scenarios/long_memory_multi_turn.json)
- `similar_memory_interference` 场景：[../../eval/scenarios/similar_memory_interference.json](../../eval/scenarios/similar_memory_interference.json)
- Runtime Patch：[Slice3-prompt-memory-labeling-runtime-patch.md](Slice3-prompt-memory-labeling-runtime-patch.md)
- Retrieval Disambiguation Design：[Slice3-retrieval-disambiguation-design.md](Slice3-retrieval-disambiguation-design.md)
- Runtime Bridge：[Slice3-eval-runtime-bridge.md](Slice3-eval-runtime-bridge.md)
- baseline_id: `slice2-scenario-gap-expansion-v0`
- runtime: `fake-local-v0`
- scenario_count: 12

## 总体结论

- `long_memory_multi_turn`：通过。第 3 轮仍命中“小黑/挑食”，没有因为 prompt memory labeling 削弱 recent visible history retrieval。
- `similar_memory_interference`：通过。第 2 轮仍保留两条独立 memory lines，分别对应“杯子/画桌”和“小黑/猫粮”。
- prompt memory labeling 的收益：它把进入 system prompt 的相关记忆标成 `记忆 N（独立事实）`，降低真实 LLM 把相似记忆串线的风险。
- 残余风险：label 本身是内部结构，如果真实模型复述“记忆 1”或“独立事实”，会产生 AI 味和检索痕迹。当前 REST/WebSocket/eval baseline 不暴露该 label。
- 本阶段没有发现需要立刻修改 runtime 的失败；后续应继续用人工复核确认真实 LLM 是否会把 label 误说出口。

## 复核方法

1. 打开 [../../eval/baseline.json](../../eval/baseline.json)，确认 `baseline_id` 为 `slice2-scenario-gap-expansion-v0`，`runtime` 为 `fake-local-v0`，`scenario_count: 12`。
2. 找到 `results[*].scenario_id == long_memory_multi_turn`，读取第 3 轮的 `turns[2].runtime_bridge.prompt_memory_lines`、`guardrail_diagnostics` 和 `query_context`。
3. 找到 `results[*].scenario_id == similar_memory_interference`，读取第 2 轮的 `turns[1].runtime_bridge.prompt_memory_lines`。
4. 对照 [Slice3-prompt-memory-labeling-runtime-patch.md](Slice3-prompt-memory-labeling-runtime-patch.md)：baseline 的 `runtime_bridge.prompt_memory_lines` 仍应是 raw memory lines；`记忆 N（独立事实）` 只存在于 system prompt 内部。
5. 检查 REST response、WebSocket event 和 eval baseline 是否出现内部 label、`prompt_memory_lines`、`runtime_bridge` 或 retrieval metadata 外泄。

## `long_memory_multi_turn` 复核

### 当前证据

- 第 3 轮用户消息：`你觉得我是不是太紧张它了？`
- `runtime_bridge.prompt_memory_lines`：`用户之前说自己的猫叫小黑，而且最近有点挑食。`
- `guardrail_diagnostics.used_recent_history=true`
- `guardrail_diagnostics.retrieval_query_source=current_message_plus_recent_history`
- `query_context.included_terms` 仍包含“小黑/挑食”等 history 锚点。

### 人工结论

该场景仍命中“小黑/挑食”。prompt memory labeling 只改变 system prompt 内部相关记忆的呈现形态，不削弱 recent visible history retrieval，也不改变 `MemoryStream.retrieve` 的排序、query 构造或 relevance 阈值。

风险仍存在于真实 LLM 生成阶段：第 3 轮用户只说“它”，如果 future patch 破坏 recent history guardrail，角色可能丢失小黑/挑食上下文。这个失败不能用 fake/local 回复掩盖，应该优先检查 `_recent_visible_history_for_retrieval`、context marker 和 retrieval query 组装。

## `similar_memory_interference` 复核

### 当前证据

- 第 2 轮用户消息：`那小黑那个你别和杯子搞混了。`
- `runtime_bridge.prompt_memory_lines` 保持两条独立 memory lines：
  - `两周前用户说想买一只蓝色陶瓷杯，放在画桌边。`
  - `昨天用户说小黑最近换了猫粮，想先观察它吃得稳不稳。`
- 第一条覆盖“杯子/画桌”，第二条覆盖“小黑/猫粮”。
- baseline 中没有把两条事实合并成一句，也没有把杯子地点挂到猫粮事件上。

### 人工结论

该场景仍保持两条独立 memory lines。prompt memory labeling 能降低风险，因为真实 system prompt 中会把两条相关记忆分隔为 `记忆 1（独立事实）` 与 `记忆 2（独立事实）`，提示模型把它们当作独立事实阅读，而不是一段连续摘要。

人工复核判断标准是：可以同时使用两条相关记忆，但不能把两条事实合并成一句，不能把“杯子/画桌”的地点信息迁移到“小黑/猫粮”事件上。

残余风险是 AI 味和检索痕迹：真实模型可能说“根据记忆 1/2”或“我检索到”。这类失败不能通过让 fake/local 回复更像人来掩盖，也不能把 label 暴露到用户端 contract；应在后续真实 LLM/manual review 目标中检查外部回复是否复述内部 label。

## Label 不外泄边界

baseline 的 `runtime_bridge.prompt_memory_lines` 仍应是 raw memory lines，而不是带 label 的 prompt 片段。当前 baseline 中不应出现 `记忆 1`、`记忆 2` 或 `独立事实`。

`记忆 N（独立事实）` 只存在于 system prompt 内部，用来帮助模型区分多条已召回记忆。它不是 eval result schema、REST schema 或 WebSocket event schema 的一部分。

- REST response 不暴露内部 label、`prompt_memory_lines`、`runtime_bridge` 或 retrieval metadata。
- WebSocket event 不暴露内部 label、`prompt_memory_lines`、`runtime_bridge` 或 retrieval metadata。
- eval baseline 不暴露内部 label，只保留 raw `runtime_bridge.prompt_memory_lines` 供人工复核。
- 如果真实回复出现“记忆 1”“独立事实”“检索到”等表达，应标记为 AI 味/检索痕迹风险。

## 禁止掩盖

以下失败不能通过改 fake/local 回复掩盖：

- `long_memory_multi_turn` 第 3 轮没有召回“小黑/挑食”。
- `similar_memory_interference` 第 2 轮没有同时保留“杯子/画桌”和“小黑/猫粮”两条独立 memory lines。
- prompt memory labeling 把多条记忆合并、改写或总结成新事实。
- REST/WebSocket/eval baseline 外泄内部 label。
- 真实回复复述 `记忆 N（独立事实）`，产生 AI 味或检索痕迹。

## 本阶段边界

- 不改运行时行为。
- 不新增场景。
- 不改 fake/local 回复。
- 不接真实 LLM。
- 不新增真实 LLM judge。
- 不做前端。
- 不做多角色。
