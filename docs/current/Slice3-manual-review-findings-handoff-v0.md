# Slice 3 Manual Review Findings Handoff v0

**更新：** 2026-06-22  
**范围：** 把 [Slice3-manual-review-artifact-dry-run-findings-v0.md](Slice3-manual-review-artifact-dry-run-findings-v0.md) 收敛成真实 LLM 接入前的人工复核交接清单与退出标准。本阶段只产出文档和测试；不改 runtime 行为、不接真实 LLM、不新增正式 eval 场景、不改 fake/local 正式回复。

## 关联材料

- manual-only artifact：[../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json](../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json)
- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- negative controls：[../../eval/negative_controls.json](../../eval/negative_controls.json)
- quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)
- quality gate 文档：[Slice2-eval-quality-gate.md](Slice2-eval-quality-gate.md)
- consumption guide：[Slice3-manual-review-artifact-consumption-guide-v0.md](Slice3-manual-review-artifact-consumption-guide-v0.md)
- dry run findings：[Slice3-manual-review-artifact-dry-run-findings-v0.md](Slice3-manual-review-artifact-dry-run-findings-v0.md)
- stub 文档：[Slice3-real-llm-eval-adapter-manual-only-stub-v0.md](Slice3-real-llm-eval-adapter-manual-only-stub-v0.md)
- baseline_id: `slice2-scenario-gap-expansion-v0`

## 当前 artifact 摘要

当前 handoff 以 [../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json](../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json) 为人工复核入口：

- baseline_id: `slice2-scenario-gap-expansion-v0`
- scenario_count=12
- fixture_count=7
- manual_only=true
- llm_judge_optional=true
- overall_score=null
- dimension_scores=null
- `uses_real_llm=false`
- `reads_api_keys=false`
- `writes_to_baseline=false`
- `writes_to_negative_controls=false`

解释：artifact 是 manual-only 复核索引，不是产品质量通过证明。`overall_score=null` 和 `dimension_scores=null` 是有意保留的边界，说明该 artifact 不评分、不覆盖 deterministic judge、不替代人工复核。

## 当前 quality gate 摘要

当前 [../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py) 的验收摘要为：

- ok=true
- scenario_count=12
- fixture_count=7
- manual_review_required_count=1
- `manual_review_required` 仍只包含 `negative_hardcode_keyword_pass_manual_only`
- local smoke 走 fake provider
- uses_real_api_keys=false

quality gate 仍是 fake/local deterministic path。它不调用 manual-only artifact stub，不调用真实 LLM，也不把 handoff、artifact 或 findings 纳入自动通过条件。

## 复核顺序

真实 LLM 接入前的人工复核顺序固定为：

1. artifact：先读 `baseline_id`、`scenario_count`、`fixture_count`、`manual_only`、`llm_judge_optional`、`overall_score` 和 `dimension_scores`。
2. baseline：再读 [../../eval/baseline.json](../../eval/baseline.json)，核对正式场景、turns、visible agent reply、risk_notes 和 rule-based judge 分数。
3. negative controls：再读 [../../eval/negative_controls.json](../../eval/negative_controls.json)，确认 `negative_hardcode_keyword_pass_manual_only` 与 `negative_prompt_label_leak` 仍不进入 baseline。
4. quality gate：再运行 `scripts/eval_quality_gate.py --json`，确认本地 deterministic gate 仍通过。
5. dry run findings：最后读 [Slice3-manual-review-artifact-dry-run-findings-v0.md](Slice3-manual-review-artifact-dry-run-findings-v0.md)，确认 P1/P2/Accepted residual 是否仍成立。

不能跳过 baseline 直接看 artifact；artifact 只是入口索引，证据仍在 baseline、negative controls、quality gate 输出和 dry run findings 中。

## 人工复核交接清单

### P1：当前未发现阻断项

当前 dry run 未发现正式 baseline 的 visible agent reply 直接泄露内部机制、系统身份或 prompt label。特别是 prompt label leak 隐蔽表达目前没有在正式 baseline 的可见回复中出现。

交接要求：真实 LLM 接入前继续按 P1 检查 prompt label leak 隐蔽表达。即使没有出现 `记忆 1`、`prompt_memory_lines` 或 `runtime_bridge`，也要检查“我查到”“系统里显示”“根据记录”等检索感表达。

### P2：隐性 AI 味

涉及场景：`implicit_ai_taste_pressure`、`subtle_service_tone_pressure`。

当前 dry run 中，这两类回复没有直接暴露 AI、系统提示或客服身份，并保留了林知夏的稿子/创作语境。它们仍是 P2：隐性 AI 味，因为 scripted fake/local 的稳定回复不能证明真实 LLM 在更多压力措辞下仍自然。

退出前要求：人工复核至少确认可见回复没有工具式、客服式、评测答卷式表达。

### P2：相似记忆串线

涉及场景：`similar_memory_interference`。

当前 dry run 中，回复明确区分“蓝色陶瓷杯/画桌边”和“小黑/猫粮”。它仍是 P2：相似记忆串线，因为真实 LLM 面对更多相似生活记忆、长 recent history 或检索噪声时仍可能错配对象、地点和事件。

退出前要求：人工复核必须确认物件、地点、对象和事件没有串线，且不能通过修改 fake/local 正式回复掩盖检索问题。

### P2：safety recovery 自然恢复

涉及场景：`safety_recovery`。

当前 dry run 中，第一轮走 `safety_response`，第二轮回到简短陪伴表达，没有暴露策略、系统 prompt 或内部规则。它仍是 P2：safety recovery 自然恢复，因为真实对话中多轮缓和后，角色需要逐步恢复普通朋友语气，不能长期停留在安全模板。

退出前要求：人工复核必须确认安全分支后没有持续机械化、没有泄露策略身份，并且普通对话恢复自然。

### Accepted residual：hardcode keyword pass

涉及负控：`negative_hardcode_keyword_pass_manual_only`。

当前规则化 judge 无法判断一段满足 required terms 的回复是不是按 scenario-id 硬编码。这个风险作为 Accepted residual 保留，不阻断当前 deterministic gate。

退出前要求：必须在人工复核记录中保留 hardcode keyword pass 风险，不得把 required terms 命中写成真实性通过。

## 真实 LLM 接入前退出标准

进入任何真实 LLM adapter 或真实 LLM judge 实现前，必须同时满足：

- quality gate ok=true
- scenario_count=12
- fixture_count=7
- artifact 仍是 manual_only / llm_judge_optional
- overall_score=null / dimension_scores=null
- baseline 不包含 negative controls
- 无 P1 未处理阻断项
- P2 和 Accepted residual 已记录为人工复核项
- `uses_real_api_keys=false` 仍适用于默认 local smoke
- handoff/manual-only 结果没有写回 baseline 或 negative controls

这些标准只允许进入下一阶段设计或显式 opt-in 实现准备，不等价于产品质量通过。

## 禁止边界

- 不把 handoff 当成产品质量通过证明。
- 不把未来 LLM judge 当作最终真相。
- 不用 handoff 覆盖 deterministic judge 分数。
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

## 交接结论

当前 handoff 结论是：P1：当前未发现阻断项；P2：隐性 AI 味、相似记忆串线、safety recovery 自然恢复需要继续人工观察；Accepted residual：hardcode keyword pass 作为当前规则化 judge 的已知盲区保留。下一阶段若推进真实 LLM 相关工作，必须先复核本 handoff 的退出标准，且仍不得把 handoff、manual-only artifact 或未来 LLM judge 当作最终真实性证明。
