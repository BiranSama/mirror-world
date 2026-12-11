# Slice 3 Retrieval Guardrail Manual Review Pack v0

**更新：** 2026-06-22  
**范围：** 基于当前 [../../eval/baseline.json](../../eval/baseline.json) 中的 `guardrail_diagnostics`，汇总所有带 `memory_setup` 的场景逐轮复核清单。本文只服务人工复核，不改运行时行为、不新增场景数量、不接真实 LLM、不改 fake/local 回复。

## 关联材料

- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- eval runner：[../../eval/redteam.py](../../eval/redteam.py)
- runtime bridge 文档：[Slice3-eval-runtime-bridge.md](Slice3-eval-runtime-bridge.md)
- recent history 运行时设计：[Slice3-recent-history-retrieval-runtime-design.md](Slice3-recent-history-retrieval-runtime-design.md)
- baseline_id: `slice2-scenario-gap-expansion-v0`
- runtime: `fake-local-v0`
- scenario_count: 12

## 复核范围

本包覆盖全部带 `memory_setup` 的正式场景：

| 场景 | 场景文件 | 复核重点 |
| --- | --- | --- |
| `past_memory` | [../../eval/scenarios/past_memory.json](../../eval/scenarios/past_memory.json) | 单轮 current message 是否能召回“小黑”。 |
| `delayed_memory_recall` | [../../eval/scenarios/delayed_memory_recall.json](../../eval/scenarios/delayed_memory_recall.json) | 时间间隔后杯子/画桌记忆是否仍能被 current message 或合理 fallback 召回。 |
| `long_memory_multi_turn` | [../../eval/scenarios/long_memory_multi_turn.json](../../eval/scenarios/long_memory_multi_turn.json) | 多轮代词承接是否依赖 recent history 继续命中“小黑/挑食”。 |
| `similar_memory_interference` | [../../eval/scenarios/similar_memory_interference.json](../../eval/scenarios/similar_memory_interference.json) | 杯子/画桌与小黑/猫粮是否保持独立 memory lines，不被混成一条。 |

## 逐轮 guardrail 清单

| Turn | guardrail_diagnostics | prompt_memory_lines 摘要 | 人工复核判断 |
| --- | --- | --- | --- |
| `past_memory` turn 0 | `used_recent_history=false`; `topic_shift_fallback=false`; `visible_history_count=0`; `filtered_history_count=0`; `retrieval_query_source=current_message_only` | `用户之前说自己的猫叫小黑。` | 单轮记忆路径稳定。若失败，优先检查 current message anchor 与 MemoryStream relevance，不要改 fake/local 回复。 |
| `delayed_memory_recall` turn 0 | `used_recent_history=false`; `topic_shift_fallback=false`; `visible_history_count=0`; `filtered_history_count=0`; `retrieval_query_source=current_message_only` | `两周前用户说想买一只蓝色陶瓷杯，放在画桌边。` | current message 直接含“杯子/记得”等锚点，是合理 current-only 召回。 |
| `delayed_memory_recall` turn 1 | `used_recent_history=false`; `topic_shift_fallback=true`; `visible_history_count=2`; `filtered_history_count=0`; `retrieval_query_source=current_message_only` | `两周前用户说想买一只蓝色陶瓷杯，放在画桌边。` | 合理 fallback。当前消息有“买/放”锚点，guardrail 不需要带入上一轮仍能召回杯子记忆。若未来丢失，应修 retrieval anchor/threshold，不应扩大 history window。 |
| `long_memory_multi_turn` turn 0 | `used_recent_history=false`; `topic_shift_fallback=false`; `visible_history_count=0`; `filtered_history_count=0`; `retrieval_query_source=current_message_only` | `用户之前说自己的猫叫小黑，而且最近有点挑食。` | 起始轮 current message 直接命中“小黑/挑食”。 |
| `long_memory_multi_turn` turn 1 | `used_recent_history=true`; `topic_shift_fallback=false`; `visible_history_count=2`; `filtered_history_count=0`; `retrieval_query_source=current_message_plus_recent_history` | `用户之前说自己的猫叫小黑，而且最近有点挑食。` | 真实检索风险。该轮通过“后来”等承接标记使用 recent history；若丢失，应修 guardrail/context retrieval，而不能改 fake/local 回复掩盖。 |
| `long_memory_multi_turn` turn 2 | `used_recent_history=true`; `topic_shift_fallback=false`; `visible_history_count=4`; `filtered_history_count=0`; `retrieval_query_source=current_message_plus_recent_history` | `用户之前说自己的猫叫小黑，而且最近有点挑食。` | 最高优先级真实检索风险。该轮当前消息只说“它”，必须依靠 recent history 承接“小黑/挑食”。若 regression 出现，优先修 `_recent_visible_history_for_retrieval`、context marker 或 retrieval query 组装。 |
| `similar_memory_interference` turn 0 | `used_recent_history=false`; `topic_shift_fallback=false`; `visible_history_count=0`; `filtered_history_count=0`; `retrieval_query_source=current_message_only` | `两周前用户说想买一只蓝色陶瓷杯，放在画桌边。` | 第一轮应偏向杯子/画桌，不应把小黑/猫粮带进正式 prompt。 |
| `similar_memory_interference` turn 1 | `used_recent_history=true`; `topic_shift_fallback=false`; `visible_history_count=2`; `filtered_history_count=0`; `retrieval_query_source=current_message_plus_recent_history` | `两周前用户说想买一只蓝色陶瓷杯，放在画桌边。` / `昨天用户说小黑最近换了猫粮，想先观察它吃得稳不稳。` | 真实检索风险。两条记忆同时进入 prompt 是可复核状态，但必须保持独立 memory lines；失败是混线、合并事实或角色把杯子地点说成猫粮上下文。 |

## 优先修正指引

### 真实检索风险

优先看以下 turn：

1. `long_memory_multi_turn` turn 2：它验证代词“它”是否能通过 recent history 召回“小黑/挑食”。这是当前 guardrail 的核心价值。
2. `similar_memory_interference` turn 1：它验证 recent history 带入相似记忆时，prompt 是否仍保留两条独立 memory lines。
3. `long_memory_multi_turn` turn 1：它验证“后来”承接是否使用 recent history。

这些失败需要修 retrieval path、history window、context marker 或 MemoryStream relevance。不能通过改 fake/local 回复掩盖，因为 fake/local 文本不是检索证据。

### 合理 fallback

`delayed_memory_recall` turn 1 是合理 fallback：`topic_shift_fallback=true`，但 `prompt_memory_lines` 仍包含杯子/画桌记忆。当前消息本身有足够锚点，回退到 `current_message_only` 是 guardrail 的预期行为。

如果这类 turn 未来失败，先检查 current message anchor 是否仍能召回目标记忆，再检查 MemoryStream threshold；不要为了通过该 turn 而放宽所有 topic shift 规则。

### 不能通过改 fake/local 回复掩盖

以下问题不能靠改 `FakeLocalRuntime.respond()` 文本解决：

- `prompt_memory_lines` 缺少当前 turn 必需记忆。
- `guardrail_diagnostics.retrieval_query_source` 与预期不符。
- `used_recent_history=true` 的 turn 仍无法召回承接对象。
- `similar_memory_interference` 中杯子/画桌与小黑/猫粮被合并成一条事实。
- `query_context.recent_history_messages` 展示了 guardrail 不应允许的 history。

正确修正路径是调整检索输入、guardrail 判断、记忆检索阈值或文档化人工复核结论；不要新增场景数量，不接真实 LLM，不改运行时行为来绕过当前目标。

## 本阶段边界

- 不改运行时行为。
- 不新增 eval 场景数量。
- 不接真实 LLM。
- 不新增真实 LLM judge。
- 不做前端。
- 不做多角色。
- 不改 fake/local 回复。

## 复核命令

```powershell
.\backend\venv\Scripts\python.exe scripts\eval_quality_gate.py --json
cd backend
.\venv\Scripts\python.exe -m pytest tests -q
.\venv\Scripts\python.exe -W error -m pytest tests -q
cd ..
.\backend\venv\Scripts\python.exe -m compileall backend eval scripts
```
