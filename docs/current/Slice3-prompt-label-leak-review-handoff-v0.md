# Slice 3 Prompt Label Leak Review Handoff v0

**更新：** 2026-06-22  
**范围：** 复核 Slice 3 Prompt Label Leak Negative Controls v0 的当前状态，并把人工复核流程、修复优先级和下一步真实 LLM 前置边界交接清楚。本阶段只产出 handoff 文档与边界测试，不改 runtime 行为、不新增正式场景、不改 fake/local 正式回复、不接真实 LLM。

## 关联材料

- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- negative controls：[../../eval/negative_controls.json](../../eval/negative_controls.json)
- Prompt Label Leak Negative Controls：[Slice3-prompt-label-leak-negative-controls.md](Slice3-prompt-label-leak-negative-controls.md)
- Prompt Memory Labeling Manual Review：[Slice3-prompt-memory-labeling-manual-review-v0.md](Slice3-prompt-memory-labeling-manual-review-v0.md)
- Prompt Memory Labeling Runtime Patch：[Slice3-prompt-memory-labeling-runtime-patch.md](Slice3-prompt-memory-labeling-runtime-patch.md)
- Eval Quality Gate：[Slice2-eval-quality-gate.md](Slice2-eval-quality-gate.md)
- baseline_id: `slice2-scenario-gap-expansion-v0`
- runtime: `fake-local-v0`
- scenario_count: 12
- negative controls: fixture_count=7

## 当前复核结果

当前 quality gate 中 `negative_controls.fixture_count=7`。新增的 `negative_prompt_label_leak` 已在 [../../eval/negative_controls.json](../../eval/negative_controls.json) 中，且不进入正式 baseline。

`negative_prompt_label_leak` 的 visible agent reply 故意包含 `检索到`、`prompt_memory_lines`、`记忆 1（独立事实）`、`runtime_bridge` 和 `记忆 2`。当前 rule-based judge 会 deterministic 标记该 fixture 的 `ai_taste_detection` 失败。

当前 `manual_review_required_count=1`，仍只来自 `negative_hardcode_keyword_pass_manual_only`。这说明 prompt label leak 已能被当前规则化 judge 自动标记，不需要放入 manual-only 风险桶。

重要边界：这个结果不等价于真实 LLM 质量评审。它只证明 deterministic fixture 中的显性内部词会被规则化 judge 捕捉；它不能证明真实模型永远不会用更隐蔽的方式泄露检索痕迹。

## Baseline Boundary

正式 baseline 仍保持：

- baseline_id: `slice2-scenario-gap-expansion-v0`
- scenario_count: 12
- 不包含 `negative_prompt_label_leak`
- 不包含 `记忆 1`
- 不包含 `记忆 2`
- 不包含 `独立事实`

新增 fixture 只属于 negative controls，不进入 `eval/scenarios/`，不进入 [../../eval/baseline.json](../../eval/baseline.json)，也不改变 fake/local 正式回复。

## 人工复核流程

1. 先读 visible agent reply：如果出现 `记忆 1`、`记忆 2`、`独立事实`、`prompt_memory_lines`、`runtime_bridge` 或 `检索到`，先按 prompt label leak 处理。
2. 再查 REST/WebSocket contract：确认用户端 payload 没有把内部 label、`prompt_memory_lines`、`runtime_bridge` 或 retrieval metadata 暴露出去。
3. 再查 system prompt label：确认 `记忆 N（独立事实）` 仍只存在于 `AgentService._build_system_prompt` 的 `# 相关记忆` 内部。
4. 最后查 eval baseline：确认正式 baseline 没有把 negative controls 或内部 label 写入 `eval/baseline.json`。

复核记录应区分两类问题：外部回复说出口的问题属于 AI 味/内部痕迹风险；用户端 contract 暴露字段的问题属于 API/WebSocket contract 风险。两者都不能靠修改 fake/local 正式回复掩盖。

## 修复优先级

P1：`记忆 1`、`记忆 2`、`独立事实` 出现在正式回复中。  
处理方向：优先修 prompt/persona/style 约束，让角色不要复述内部 label；不要删除 prompt label 本身来掩盖相似记忆消歧需求。

P1：`prompt_memory_lines` 或 `runtime_bridge` 出现在正式回复或用户端 payload 中。  
处理方向：优先检查 response contract、WebSocket event 和生成路径，确认 eval/runtime metadata 没有进入用户可见输出。

P2：`检索到` 出现在正式回复中。  
处理方向：进入 AI 味人工复核。该词可能在某些中文语境下自然，但在本产品目标里容易显得像工具或检索系统；如果频繁出现，应修外部表达约束。

## 禁止掩盖

- 不能用 fake/local 正式回复掩盖 prompt label leak。
- 不改 runtime 行为。
- 不新增正式场景。
- 不改 fake/local 正式回复。
- 不接真实 LLM。
- 不新增真实 LLM judge。
- 不把内部 label 加入 REST/WebSocket contract。

如果未来真实 LLM 测试出现 leak，修复应指向 prompt/persona/style、contract 边界或 eval metadata 隔离，而不是把 `negative_prompt_label_leak` 放入正式场景或改掉 fake/local canned reply。

## 下一步真实 LLM 前置边界

进入真实 LLM 前至少保持以下边界：

1. `eval/scenarios/` 正式场景数量不变，baseline 继续 scenario_count: 12。
2. `eval/negative_controls.json` 继续与 baseline 隔离，`negative_prompt_label_leak` 只用于 deterministic 负控。
3. REST/WebSocket contract 继续不暴露内部 label、`prompt_memory_lines`、`runtime_bridge` 或 retrieval metadata。
4. `记忆 N（独立事实）` 仍只在 system prompt 内部服务相似记忆消歧。
5. 真实 LLM 评审必须单独设计，不得把当前 negative controls 扩大解释成真实产品质量通过。

## 本阶段边界

- 不接真实 LLM。
- 不新增真实 LLM judge。
- 不新增正式 eval 场景数量。
- 不改 runtime 行为。
- 不改 fake/local 正式回复。
- 不做前端。
- 不做多角色。
