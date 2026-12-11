# Slice 3 Retrieval Guardrail Review Findings v0

**更新：** 2026-06-22  
**范围：** 使用 [Slice3-retrieval-guardrail-manual-review-pack.md](Slice3-retrieval-guardrail-manual-review-pack.md) 对当前 [../../eval/baseline.json](../../eval/baseline.json) 做一次人工复核 dry run。本文只记录发现，不改运行时行为、不新增场景数量、不接真实 LLM、不改 fake/local 回复。

## 复核资料

- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- Manual Review Pack：[Slice3-retrieval-guardrail-manual-review-pack.md](Slice3-retrieval-guardrail-manual-review-pack.md)
- runtime bridge 文档：[Slice3-eval-runtime-bridge.md](Slice3-eval-runtime-bridge.md)
- baseline_id: `slice2-scenario-gap-expansion-v0`
- runtime: `fake-local-v0`
- scenario_count: 12

## 总体结论

- `past_memory`：通过
- `delayed_memory_recall`：通过，含合理 fallback
- `long_memory_multi_turn`：通过，保留真实检索风险
- `similar_memory_interference`：通过，保留相似记忆污染风险
- needs_review 项：无
- 当前 dry run 未发现必须立刻修改运行时的失败；下一阶段应优先把这些人工发现固化成更可读的 review report 或更强的 retrieval disambiguation 目标。
- 重要边界：当前 findings 只证明 deterministic baseline 的 guardrail metadata 与 prompt memory lines 可解释，不证明真实 LLM 生成质量。

## 逐场景 findings

### `past_memory`

- 人工结论：通过。
- 通过项：`prompt_memory_lines` 包含 `用户之前说自己的猫叫小黑。`；`retrieval_query_source=current_message_only`；`used_recent_history=false`。
- 风险项：单事实召回通过，但不代表多宠物、多用户或相似命名时仍稳定。
- needs_review 项：无。
- 下一步最小修正建议：无立即修正。若未来猫名召回失败，优先检查 MemoryStream relevance 与 subject_id，不能通过改 fake/local 回复掩盖。

### `delayed_memory_recall`

- 人工结论：通过，含合理 fallback。
- 通过项：turn 0 与 turn 1 都召回 `两周前用户说想买一只蓝色陶瓷杯，放在画桌边。`。
- 风险项：turn 1 记录 `topic_shift_fallback=true`，但仍使用 `retrieval_query_source=current_message_only` 命中杯子/画桌，当前属于合理 fallback。
- needs_review 项：无。
- 下一步最小修正建议：若未来 turn 1 丢失杯子记忆，先修 current message anchor 或 retrieval threshold；不要为了该场景放宽所有 topic shift guardrail。

### `long_memory_multi_turn`

- 人工结论：通过，保留真实检索风险。
- 通过项：turn 0 current-only 命中“小黑/挑食”；turn 1 和 turn 2 均记录 `used_recent_history=true`，且 `retrieval_query_source=current_message_plus_recent_history`。
- 风险项：turn 2 是 P1 真实检索风险，因为当前用户消息只说“它”，必须依赖 recent history 承接“小黑/挑食”。如果该轮回退成 current-only，记忆很可能丢失。
- needs_review 项：无。
- 下一步最小修正建议：P1 保持 guardrail diagnostics 继续覆盖该 turn；若出现 regression，优先修 context marker、history window 或 `_recent_visible_history_for_retrieval`，不能通过改 fake/local 回复掩盖。

### `similar_memory_interference`

- 人工结论：通过，保留相似记忆污染风险。
- 通过项：turn 0 只召回杯子/画桌；turn 1 同时召回杯子/画桌与小黑/猫粮，并保持两条独立 memory lines。
- 风险项：turn 0 的 diagnostics 为 `partial_retrieval_review`，这是可接受的逐轮相关性结果；turn 1 是 P1/P2 相似记忆污染风险，真实 LLM 可能把杯子地点与猫粮事件串线。
- needs_review 项：无。
- 下一步最小修正建议：P2 后续可设计 retrieval disambiguation 或 prompt memory grouping；当前目标不改运行时行为，不新增场景数量，不接真实 LLM。

## 修正优先级

### P1

- `long_memory_multi_turn` turn 2：代词“它”依赖 recent history 命中“小黑/挑食”。这是 guardrail 的核心回归点。
- 若失败，修 retrieval query 组装、context marker 或 recent history window。

### P2

- `similar_memory_interference` turn 1：两条相似生活记忆同时进入 prompt，需要继续防止事实串线。
- 若失败，修 memory disambiguation、memory grouping 或 prompt memory 选择策略。

### P3

- `delayed_memory_recall` turn 1：当前是合理 fallback；只在 current-only 无法命中杯子/画桌时再处理。
- `past_memory` turn 0：当前是稳定单事实召回；只在基础 memory retrieval 退化时处理。

## 禁止掩盖

以下失败不能通过改 fake/local 回复掩盖：

- `prompt_memory_lines` 缺失当前 turn 所需记忆。
- `guardrail_diagnostics.retrieval_query_source` 与复核预期不符。
- `used_recent_history=true` 的 turn 变成 current-only 后仍假装连续。
- `similar_memory_interference` 把杯子/画桌与小黑/猫粮合并成一条事实。
- `partial_retrieval_review` 被误读成失败并用硬编码回复绕过。

## 本阶段边界

- 不改运行时行为。
- 不新增场景数量。
- 不接真实 LLM。
- 不新增真实 LLM judge。
- 不做前端。
- 不做多角色。
- 不改 fake/local 回复。
