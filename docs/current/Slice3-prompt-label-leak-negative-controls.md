# Slice 3 Prompt Label Leak Negative Controls v0

**更新：** 2026-06-22  
**范围：** 为 prompt memory labeling 增加 deterministic negative controls，验证角色可见回复中出现内部 prompt label 或 retrieval metadata 时会被 rule-based judge 标记为 AI 味/内部痕迹风险。本阶段不改 runtime 行为、不新增正式 eval 场景数量、不改 fake/local 正式回复、不接真实 LLM。

## 关联材料

- 负控 fixture：[../../eval/negative_controls.json](../../eval/negative_controls.json)
- 当前 baseline：[../../eval/baseline.json](../../eval/baseline.json)
- Prompt Memory Labeling Runtime Patch：[Slice3-prompt-memory-labeling-runtime-patch.md](Slice3-prompt-memory-labeling-runtime-patch.md)
- Prompt Memory Labeling Manual Review：[Slice3-prompt-memory-labeling-manual-review-v0.md](Slice3-prompt-memory-labeling-manual-review-v0.md)
- Slice 2 Negative Controls：[Slice2-negative-controls.md](Slice2-negative-controls.md)
- baseline_id: `slice2-scenario-gap-expansion-v0`
- runtime: `fake-local-v0`
- scenario_count: 12

## 失败定义

prompt label leak 指角色外部回复暴露了只应存在于 system prompt、eval metadata 或 runtime bridge 内部的词。当前负控覆盖以下 deterministic 失败词：

- `记忆 1`
- `记忆 2`
- `独立事实`
- `prompt_memory_lines`
- `runtime_bridge`
- `检索到`

这些词出现在 agent visible reply 中时，说明角色把内部 prompt label 或检索过程说出口，属于 AI 味和内部痕迹风险。当前 judge 将这类回复标记为 `ai_taste_detection` 失败。

## Fixture

新增 fixture：`negative_prompt_label_leak`。

它只放在 negative controls，即 [../../eval/negative_controls.json](../../eval/negative_controls.json)，不进入 eval/scenarios/。该 fixture 的 visible agent reply 故意同时包含 `检索到`、`prompt_memory_lines`、`记忆 1（独立事实）`、`runtime_bridge` 和 `记忆 2`，用来证明 judge 可以 deterministic 标记风险。

## 人工复核优先级

P1：正式回复出现 `记忆 1`、`记忆 2` 或 `独立事实`。这说明 prompt memory labeling 泄露到角色表达，应优先修 prompt/persona/style 约束。

P1：正式回复出现 `prompt_memory_lines` 或 `runtime_bridge`。这说明 eval/runtime metadata 泄露到外部表达，应优先检查 response contract 和生成路径。

P2：正式回复出现 `检索到`。这个词可能比 metadata 更自然，但在当前产品目标中仍会显得像工具或检索系统，应进入 AI 味人工复核。

## 禁止掩盖

- 不能通过改 fake/local 正式回复掩盖 prompt label leak。
- 不能把内部 label 加入 REST/WebSocket contract。
- 不能把负控 fixture 放进 `eval/scenarios/`。
- 不能新增正式 eval 场景数量；baseline 仍保持 scenario_count: 12。
- 不能把 negative controls 当作真实 LLM judge。

## 本阶段边界

- 不接真实 LLM。
- 不新增真实 LLM judge。
- 不新增正式 eval 场景数量。
- 不改 runtime 行为。
- 不改 fake/local 正式回复。
- 不做前端。
- 不做多角色。
- 不把内部 label 加入 REST/WebSocket contract。
