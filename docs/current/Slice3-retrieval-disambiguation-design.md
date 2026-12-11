# Slice 3 Retrieval Disambiguation Design v0

**更新：** 2026-06-22  
**范围：** 基于 guardrail findings 设计相似记忆消歧与 prompt memory 分组方案。本阶段只产出设计文档和文档测试；不改运行时行为、不新增场景数量、不接真实 LLM、不新增真实 LLM judge、不改 fake/local 回复。

## 关联材料

- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- `long_memory_multi_turn` 场景：[../../eval/scenarios/long_memory_multi_turn.json](../../eval/scenarios/long_memory_multi_turn.json)
- `similar_memory_interference` 场景：[../../eval/scenarios/similar_memory_interference.json](../../eval/scenarios/similar_memory_interference.json)
- Guardrail Review Findings：[Slice3-retrieval-guardrail-review-findings-v0.md](Slice3-retrieval-guardrail-review-findings-v0.md)
- Manual Review Pack：[Slice3-retrieval-guardrail-manual-review-pack.md](Slice3-retrieval-guardrail-manual-review-pack.md)
- Runtime bridge 文档：[Slice3-eval-runtime-bridge.md](Slice3-eval-runtime-bridge.md)
- baseline_id: `slice2-scenario-gap-expansion-v0`
- runtime: `fake-local-v0`
- scenario_count: 12

## 目标风险

### `long_memory_multi_turn`

真实检索风险：第 3 轮用户只说“它”，需要 recent visible history 把“它”接回“小黑/挑食”。当前 baseline 已通过，但这个风险应保持 P1 级别，因为任何 current-only 回退都会让记忆召回变弱。

设计目标：

- 继续让“小黑/挑食”从 recent history 中进入 retrieval query。
- 不把 recent history query 或检索说明暴露给角色外部回复。
- 仍保持有限视角，只读取林知夏参与过的 user/agent 可见消息。

### `similar_memory_interference`

相似记忆污染风险：第 2 轮同时召回“杯子/画桌”和“小黑/猫粮”。当前 prompt_memory_lines 保持两条独立 memory lines，但真实 LLM 可能把杯子地点与猫粮事件串线。

设计目标：

- 允许相关相似记忆同时进入 prompt，但必须保持边界清晰。
- 避免把“杯子/画桌”和“小黑/猫粮”合并成一条事实。
- 避免 AI 味：不让角色说“我检索到两条记忆”或解释内部匹配。

## 方案比较

| 方案 | 机制 | 有限视角 | 避免相似记忆串线 | AI 味 | 可测试性 | 运行时风险 |
| --- | --- | --- | --- | --- | --- | --- |
| 方案 A：memory grouping | 在 prompt 组装前按主题把 memory lines 分组，例如 `cup_purchase`、`cat_food`。 | 中高：只分组已召回的可见记忆。 | 高：主题边界清晰。 | 中：如果主题名进 prompt，可能像系统标签。 | 中：需要稳定分类规则。 | 中高：中文主题归类容易错分，且可能需要更多规则。 |
| 方案 B：query-term disambiguation | 根据 current message 和 recent history 的锚点调整 retrieval query 或过滤结果，例如杯子词优先杯子记忆，小黑词优先猫粮记忆。 | 中高：输入仍来自可见 history。 | 中：能减少无关召回，但可能过度过滤。 | 低：只影响内部 query。 | 中：需要负例覆盖误过滤。 | 中高：规则错判会丢失相关记忆，尤其是同一 turn 需要两条记忆时。 |
| 方案 C：prompt memory labeling | 不改变 MemoryStream.retrieve 排序，只在 system prompt 的相关记忆区给每条 memory 添加轻量、不可外显的边界 label，例如 `记忆 1` / `记忆 2` 和简短主题标签。 | 高：只标注已召回记忆，不读取额外信息。 | 中高：帮助 LLM 区分独立事实，避免合并。 | 中低：label 留在 system prompt，不能让角色复述。 | 高：可直接检查 prompt memory block。 | 低：最小 patch，不改 retrieval 排序和阈值。 |

## 推荐方案

推荐方案：方案 C，prompt memory labeling。

推荐理由：

- 它是最小 runtime patch：只改 `AgentService._build_system_prompt` 的 memory block 呈现方式，不改变 MemoryStream.retrieve 排序、不改变 query guardrail、不改变 eval 场景。
- 它针对 `similar_memory_interference` 的核心问题：两条记忆同时进入 prompt 时，边界要更清楚。
- 它不会削弱 `long_memory_multi_turn`：小黑/挑食仍按现有 retrieval path 进入 prompt，只是被更清楚地标注为独立记忆。
- 它保持有限视角：label 只作用于当前 agent 已召回的 memory lines，不引入全局状态、多角色信息或用户未告诉林知夏的内容。
- 它比 query-term disambiguation 更稳，因为当前风险不是“召不召回”，而是“召回后会不会串线”。

## 最小 runtime patch

下一阶段最小 runtime patch 建议：

1. 在 `AgentService._build_system_prompt` 的 `# 相关记忆` block 中，把当前：

```text
- 用户之前说...
- 两周前用户说...
```

改成类似：

```text
- 记忆 1（独立事实）：用户之前说...
- 记忆 2（独立事实）：两周前用户说...
```

2. 不改变 MemoryStream.retrieve 排序、limit、min_relevance 或 scoring。
3. 不改变 `_build_memory_retrieval_query`、recent history window 或 topic shift guardrails。
4. 不把 label 暴露给 REST response。
5. 不把 label 暴露给 WebSocket event。
6. 不让 fake/local 回复引用 label，不改 fake/local 回复。

可选的第二步：如果需要更强 disambiguation，再设计稳定的 topic label，例如 `杯子/画桌`、`小黑/猫粮`。但首个 runtime patch 应先使用通用 `独立事实` label，避免规则分类带来新错误。

## 边界要求

### 有限视角

- 只标注 `MemoryStream.retrieve` 已经返回的 memory lines。
- 不读取其他 agent 的记忆、全局 world state 或用户没有告诉林知夏的内容。
- label 不包含推断出的隐私、动机或未确认事件。

### 避免相似记忆串线

- 每条 memory line 保持原文，不把多条记忆拼成一句总结。
- label 的作用是分隔事实，不是生成新事实。
- `similar_memory_interference` 中“杯子/画桌”和“小黑/猫粮”必须仍是两条独立 lines。

### 避免 AI 味

- label 只在 system prompt 中服务生成，不进入角色外部表达。
- 角色不能说“根据记忆 1/2”或“我检索到”。
- 如果真实回复出现检索痕迹，应修 style/persona guidance，而不是把 label 暴露给用户端。

### REST/WebSocket contract

- REST/WebSocket contract 不暴露内部 metadata、retrieval query、prompt_memory_lines 或 label。
- 现有 REST/WebSocket smoke 测试应继续断言这些内部字段不出现。
- 若新增测试，只检查服务端 prompt 构造，不扩展用户端 contract。

## 不推荐方案说明

### 方案 A：memory grouping

暂不推荐首选。它最终可能需要，但在当前阶段会引入主题分类规则；分类一旦错误，会比不分类更假。它适合在 prompt memory labeling 证明不足后再做。

### 方案 B：query-term disambiguation

暂不推荐首选。它能减少相似记忆进入 prompt，但当前 `similar_memory_interference` turn 1 的预期就是同时保留杯子和小黑两条记忆。过早过滤可能让角色无法对“别和杯子搞混了”做完整回应。

## 验收建议

下一阶段实现 prompt memory labeling 时，至少补以下测试：

- `AgentService._build_prompt` 中 `# 相关记忆` 仍包含原始 memory lines。
- 多条相关记忆以独立条目呈现，例如 `记忆 1（独立事实）`、`记忆 2（独立事实）`。
- `similar_memory_interference` 仍保持两条独立 memory lines，不把杯子/画桌与小黑/猫粮合并。
- REST response 不暴露 label、prompt_memory_lines 或 runtime_bridge。
- WebSocket event 不暴露 label、prompt_memory_lines 或 runtime_bridge。
- eval baseline deterministic 且 scenario_count: 12。

## 本阶段保留边界

- 不改运行时行为。
- 不新增场景数量。
- 不接真实 LLM。
- 不新增真实 LLM judge。
- 不做前端。
- 不做多角色。
- 不改 fake/local 回复。
- 不改变 REST/WebSocket contract。
