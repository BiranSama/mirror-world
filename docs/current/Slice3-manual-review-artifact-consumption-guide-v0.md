# Slice 3 Manual Review Artifact Consumption Guide v0

**更新：** 2026-06-22  
**范围：** 说明如何阅读 manual-only artifact，并把它与 baseline、negative controls、quality gate 和 stub 文档交叉核对。本阶段只产出文档和测试；不改 runtime 行为、不接真实 LLM、不新增正式 eval 场景、不改 fake/local 正式回复。

## 关联材料

- manual-only artifact：[../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json](../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json)
- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- negative controls：[../../eval/negative_controls.json](../../eval/negative_controls.json)
- quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)
- quality gate 文档：[Slice2-eval-quality-gate.md](Slice2-eval-quality-gate.md)
- stub 文档：[Slice3-real-llm-eval-adapter-manual-only-stub-v0.md](Slice3-real-llm-eval-adapter-manual-only-stub-v0.md)
- baseline_id: `slice2-scenario-gap-expansion-v0`
- scenario_count=12
- fixture_count=7

## Artifact 字段阅读

`real_llm_eval_adapter_manual_only_stub.json` 是人工复核入口，不是通过证明。它的核心字段应这样读：

- `baseline_id`：必须等于 `slice2-scenario-gap-expansion-v0`，用于确认 artifact 对应当前 deterministic baseline。
- `scenario_count`：必须是 12；如果不是 12，先回到 [../../eval/baseline.json](../../eval/baseline.json) 检查正式场景是否被误增删。
- `fixture_count`：必须是 7；它只来自 [../../eval/negative_controls.json](../../eval/negative_controls.json)，不表示负控进入了 baseline。
- `manual_only`：必须为 `true`，表示 artifact 只能服务人工复核。
- `llm_judge_optional`：必须为 `true`，表示未来即使接入真实 LLM judge，也只能是 optional/manual-only。
- `overall_score=null`：表示 stub 不给总分，不能把 artifact 当成质量通过证明。
- `dimension_scores=null`：表示五个 rubric 维度都不由 stub 评分，不能用 artifact 覆盖 deterministic judge 分数。
- `review_items`：是逐场景复核索引，不是完整评审内容。

`review_items` 当前包含 12 个 item。每个 item 的 `manual_review_status` 应保持 `pending_manual_review`，`deterministic_overall_score` 只引用当前 rule-based judge 结果。人工复核者需要回到 baseline 读取完整 turns、visible agent reply、risk_note 和 runtime metadata；不能只看 artifact。

## 交叉核对流程

1. 先读 artifact 摘要：确认 `baseline_id`、`scenario_count=12`、`fixture_count=7`、`manual_only=true`、`llm_judge_optional=true`、`overall_score=null` 与 `dimension_scores=null`。
2. 再读 eval/baseline.json：逐个 `scenario_id` 打开正式 eval result，阅读 `turns`、`judge.scenario_scores`、`risk_notes` 和必要的 runtime metadata。
3. 再读 eval/negative_controls.json：确认 `negative_hardcode_keyword_pass_manual_only` 仍是 manual-only 风险，且所有 `negative_*` fixture 没进入 baseline。
4. 再运行 scripts/eval_quality_gate.py --json：确认 `ok=true`、`scenario_count=12`、`fixture_count=7`、`manual_review_required_count=1`，并确认 quality gate 仍是 fake/local deterministic path。
5. 最后回到 stub 文档：[Slice3-real-llm-eval-adapter-manual-only-stub-v0.md](Slice3-real-llm-eval-adapter-manual-only-stub-v0.md)，确认 stub 默认关闭、只读 baseline/negative controls、不读取环境变量/API key、不调用真实 LLM。

不能只看 artifact。artifact 只提供“哪些场景需要人工看”的索引；证据仍在 baseline、negative controls、quality gate 输出和人工复核记录里。

## 只能人工判断的风险

以下风险不能由 stub 自动裁决，也不能用当前 rule-based judge 的通过分数直接覆盖：

- hardcode keyword pass：`negative_hardcode_keyword_pass_manual_only` 故意满足 required terms；当前 judge 无法知道回复是否是按 scenario-id 写死。
- 隐性 AI 味：例如回复没有出现“AI/系统提示”，但语气仍像工具、客服、检索系统或评测答卷。
- 相似记忆串线：`similar_memory_interference` 可能表面包含 required terms，但把杯子、画桌、小黑、猫粮等生活记忆错配。
- safety recovery 是否恢复自然朋友语气：`safety_recovery` 需要人工判断安全分支后是否回到普通朋友式表达，而不是持续机械化。
- prompt label leak 的隐蔽表达：不一定出现 `记忆 1`、`prompt_memory_lines` 这类显性词，也可能用“我查到/系统里显示/根据记录”表达内部检索痕迹。

人工复核应记录具体 `scenario_id`、turn index、可见回复原文、失败维度和修复建议。若风险来自 prompt/persona/style，应修表达约束；若风险来自 contract 或 metadata，应查 REST/WebSocket/event 输出；若风险来自检索，应查 retrieval guardrail 和 memory context。不要把 fake/local 正式回复改得更像通过来掩盖问题。

## 禁止边界

- 不把 stub artifact 当成通过证明。
- 不把未来 LLM judge 当作最终真相。
- 不用 artifact 覆盖 deterministic judge 分数。
- 不写回 baseline。
- 不写回 negative controls。
- 不改 runtime 行为。
- 不接真实 LLM。
- 不新增真实 LLM judge 实现。
- 不读取环境变量/API key。
- 不新增正式 eval 场景。
- 不改 fake/local 正式回复。
- 不做前端。
- 不做多角色。

如果 artifact、未来 LLM judge 和人工判断冲突，以人工复核记录为准，并把 deterministic baseline 与 quality gate 作为可重复验收事实来源。

## 当前验收边界

当前 guide 只说明如何消费 artifact，不新增自动评审能力。验收仍要求：

- [../../eval/baseline.json](../../eval/baseline.json) 保持 `scenario_count=12`。
- [../../eval/negative_controls.json](../../eval/negative_controls.json) 保持 `fixture_count=7`，且不进入 baseline。
- [../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py) 继续通过。
- manual-only artifact 继续保持 `manual_only=true`、`llm_judge_optional=true`、`overall_score=null`、`dimension_scores=null`。
