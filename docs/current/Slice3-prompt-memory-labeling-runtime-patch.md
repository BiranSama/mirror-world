# Slice 3 Prompt Memory Labeling Runtime Patch v0

**更新：** 2026-06-22  
**范围：** 将 Slice 3 Retrieval Disambiguation Design v0 的推荐方案落地为最小 runtime patch。只调整 `AgentService._build_system_prompt` 中 `# 相关记忆` 的呈现方式；不改变 retrieval 排序、query、阈值、eval 场景数量或 fake/local 回复。

## 关联材料

- 设计来源：[Slice3-retrieval-disambiguation-design.md](Slice3-retrieval-disambiguation-design.md)
- runtime bridge 说明：[Slice3-eval-runtime-bridge.md](Slice3-eval-runtime-bridge.md)
- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- `long_memory_multi_turn` 场景：[../../eval/scenarios/long_memory_multi_turn.json](../../eval/scenarios/long_memory_multi_turn.json)
- `similar_memory_interference` 场景：[../../eval/scenarios/similar_memory_interference.json](../../eval/scenarios/similar_memory_interference.json)
- baseline_id: `slice2-scenario-gap-expansion-v0`
- runtime: `fake-local-v0`
- scenario_count: 12

## Runtime Patch

实现点只有一个：`AgentService._build_system_prompt` 的 `# 相关记忆` block。

原来的 prompt 形态是：

```text
# 相关记忆
- 用户之前说自己的猫叫小黑，而且最近有点挑食。
- 昨天用户说小黑最近换了猫粮，想先观察它吃得稳不稳。
```

现在的 prompt 形态是：

```text
# 相关记忆
- 记忆 1（独立事实）：用户之前说自己的猫叫小黑，而且最近有点挑食。
- 记忆 2（独立事实）：昨天用户说小黑最近换了猫粮，想先观察它吃得稳不稳。
```

这个 patch 的目的不是改检索结果，而是让已经进入 prompt 的多条记忆保持清晰边界。实现必须保留原始 memory 内容，不合并多条记忆，不改写事实，不推断主题，不生成新的记忆摘要。

## 保留边界

- 不改变 MemoryStream.retrieve 排序。
- 不改变 retrieval query 构造。
- 不改变 relevance 阈值。
- 不新增 eval 场景数量。
- 不改 fake/local 回复。
- 不接真实 LLM。
- 不新增真实 LLM judge。
- 不做前端。
- 不做多角色。

## Contract Non-Leakage

`记忆 N（独立事实）` 是 system prompt 内部 label，不属于用户端 contract。

- REST response 不暴露内部 label、`prompt_memory_lines`、`runtime_bridge` 或 retrieval metadata。
- WebSocket event 不暴露内部 label、`prompt_memory_lines`、`runtime_bridge` 或 retrieval metadata。
- fake/local 回复不能引用“记忆 1”“独立事实”“检索到”等内部痕迹。
- 如果真实模型未来复述了 label，应修 persona/style 或 prompt 约束，不能把内部 label 加进用户端 contract。

## Eval 回归点

- `long_memory_multi_turn`：第 3 轮仍应命中“小黑/挑食”记忆。label 只改变 system prompt 中的呈现，不削弱 recent visible history retrieval。
- `similar_memory_interference`：第二轮仍应保留两条独立 memory lines，分别覆盖“杯子/画桌”和“小黑/猫粮”，不能把两条事实合并成一句。
- baseline deterministic：`eval/baseline.json` 仍来自 `fake-local-v0`，baseline_id 仍为 `slice2-scenario-gap-expansion-v0`，scenario_count: 12。

## 验收证据

本阶段的核心证据应来自测试和质量门禁：

- prompt shape 测试能看到 `记忆 1（独立事实）：` 与 `记忆 2（独立事实）：`。
- similar memory 测试证明杯子/画桌与小黑/猫粮仍是独立 labeled lines。
- REST/WebSocket contract 测试证明内部 label 和 retrieval metadata 不暴露。
- eval harness 既有 baseline 测试继续证明 scenario_count: 12，且 `prompt_memory_lines` 仍是 raw memory lines，而不是对用户端暴露的 prompt label。
- `scripts/eval_quality_gate.py --json` 继续通过。
