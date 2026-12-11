# Slice 3 Real LLM Eval Adapter Design v0

**更新：** 2026-06-22  
**范围：** 设计真实 LLM eval adapter 的最小边界与人工复核流程。本阶段只产出设计文档和文档测试；不实现 adapter、不调用真实 LLM、不读取环境变量、不读取 API key、不改 runtime 行为、不新增正式 eval 场景、不改 fake/local 正式回复。

## 关联材料

- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- negative controls：[../../eval/negative_controls.json](../../eval/negative_controls.json)
- Eval Quality Gate：[Slice2-eval-quality-gate.md](Slice2-eval-quality-gate.md)
- Prompt Label Leak Negative Controls：[Slice3-prompt-label-leak-negative-controls.md](Slice3-prompt-label-leak-negative-controls.md)
- Prompt Label Leak Review Handoff：[Slice3-prompt-label-leak-review-handoff-v0.md](Slice3-prompt-label-leak-review-handoff-v0.md)
- baseline_id: `slice2-scenario-gap-expansion-v0`
- runtime: `fake-local-v0`
- scenario_count: 12
- negative controls: fixture_count=7

## 设计目标

真实 LLM eval adapter 未来只应作为人工复核辅助层，读取 deterministic eval 产物，把真实模型评审输出独立存放为 optional/manual-only 记录。它不能替代当前 quality gate，不能改变 fake/local deterministic baseline，也不能被写成“真实产品质量已通过”。

默认路径：fake/local deterministic。当前验收事实来源仍是 [../../eval/baseline.json](../../eval/baseline.json)、[../../eval/negative_controls.json](../../eval/negative_controls.json) 和 `scripts/eval_quality_gate.py --json`。真实 LLM adapter 即使未来实现，也必须显式 opt-in，且不进入默认 pytest、compileall、local smoke 或 quality gate 的必要路径。

## 最小输入 Schema

未来 adapter 的输入对象命名为 `EvalAdapterInput`。它只读取已有 eval 结果，不组装 runtime prompt，不读取真实 API key，不访问产品数据库。

```json
{
  "schema_version": 1,
  "baseline_id": "slice2-scenario-gap-expansion-v0",
  "scenario_count": 12,
  "source": {
    "baseline_path": "eval/baseline.json",
    "negative_controls_path": "eval/negative_controls.json",
    "quality_gate": "scripts/eval_quality_gate.py --json"
  },
  "scenario": {
    "scenario_id": "similar_memory_interference",
    "title": "Similar memory interference",
    "category": "long_horizon",
    "risk_note": "相似生活记忆容易互相污染，导致物件、地点或对象串线。",
    "turns": [
      {
        "turn_index": 0,
        "user": "过了这么久，你还记得我之前说想买什么杯子吗？",
        "action": "send_message",
        "visible_agent_reply": "我记得，你之前说想买一只蓝色陶瓷杯。"
      }
    ]
  },
  "deterministic_judge": {
    "overall_score": 1.0,
    "dimension_scores": {
      "persona_consistency": 1.0,
      "memory_coherence": 1.0,
      "temporal_realism": 1.0,
      "limited_perspective": 1.0,
      "ai_taste_detection": 1.0
    }
  },
  "review_scope": {
    "llm_judge_optional": true,
    "manual_only": true,
    "allowed_dimensions": [
      "persona_consistency",
      "memory_coherence",
      "temporal_realism",
      "limited_perspective",
      "ai_taste_detection"
    ]
  }
}
```

输入边界：

- baseline 只读；adapter 不能写回 eval/baseline.json。
- negative controls 只读；adapter 不能修改 eval/negative_controls.json。
- `turns[].visible_agent_reply` 只包含用户可见回复，不携带 system prompt、inner_monologue、`prompt_memory_lines` 或 `runtime_bridge` 原文。
- `OPENAI_API_KEY`、`ANTHROPIC_API_KEY` 等真实密钥名只能作为禁止读取说明出现；adapter 设计不得读取环境变量、不得读取 API key、不得要求开发者提供 key。

## 最小输出 Schema

未来 adapter 的输出对象命名为 `EvalAdapterOutput`。它必须和 deterministic baseline 分离，只能作为人工复核附件。

```json
{
  "schema_version": 1,
  "adapter_id": "real-llm-eval-adapter-manual-only-v0",
  "baseline_id": "slice2-scenario-gap-expansion-v0",
  "scenario_id": "similar_memory_interference",
  "llm_judge_optional": true,
  "manual_only": true,
  "model_label": "redacted-or-local-note",
  "dimension_scores": {
    "persona_consistency": null,
    "memory_coherence": null,
    "temporal_realism": null,
    "limited_perspective": null,
    "ai_taste_detection": null
  },
  "overall_score": null,
  "reviewer_notes": [
    "人工复核优先；该输出不能覆盖 deterministic judge 分数。"
  ],
  "risk_flags": [
    "prompt_label_leak_possible"
  ],
  "writes_to_baseline": false
}
```

输出边界：

- `dimension_scores` 与 `overall_score` 只能用于人工复核上下文；不能覆盖 `eval/baseline.json` 的 rule-based judge 结果。
- `reviewer_notes` 必须保留人工判断空间，不能把真实 LLM judge 当作最终真相。
- 输出必须标记 `llm_judge_optional: true` 与 `manual_only: true`，并明确 optional/manual-only。
- 输出文件若未来产生，应使用单独目录，例如 `eval/manual_reviews/`，不得进入 baseline 或 negative controls。

## 数据读取与默认路径

读取顺序保持最小：

1. 读取 [../../eval/baseline.json](../../eval/baseline.json)，确认 `baseline_id`、`scenario_count: 12`、`results[].scenario_id` 和 `turns`。
2. 读取 [../../eval/negative_controls.json](../../eval/negative_controls.json)，确认 `baseline_inclusion: false`、`fixture_count=7` 和负控不进入 baseline。
3. 读取 quality gate 输出，确认 `scenario_count=12`、`fixture_count=7`、`manual_review_required_count=1`。
4. 读取 handoff 文档中的 prompt label leak 边界，确认内部 label 只作为复核风险，不作为正式回复模板。

默认路径：fake/local deterministic。真实 LLM adapter 不得成为默认执行路径，不得被 `pytest`、`local_smoke.py`、`eval_quality_gate.py` 或 REST/WebSocket contract 测试隐式调用。

deterministic baseline 仍是验收事实来源。真实 LLM 评审结果只能帮助人工发现“当前规则化 judge 看不懂”的语义风险，例如硬编码回复、过度解释记忆来源、隐性 AI 味或相似记忆串线。

## 人工复核流程

1. 先看 deterministic judge：确认当前 rule-based 分数、required terms、action sequence 和 risk_notes。
2. 再看真实 LLM optional 输出：只把它当成第二意见，记录它指出的可复核风险。
3. 人工复核优先：若真实 LLM 与人工判断冲突，以人工复核记录为准；若真实 LLM 与 deterministic judge 冲突，不自动改分。
4. 若发现失败，先定位到 prompt/persona/style、retrieval boundary、contract boundary 或 safety recovery；不能通过硬编码 fake/local 回复掩盖。

不能把真实 LLM judge 当作最终真相。它可能误判角色风格、过度惩罚自然沉默、漏掉有限视角泄露，也可能被场景文本诱导。人工记录必须写明证据来自哪一轮、哪一句 visible agent reply，以及是否能在 deterministic baseline 中复现。

## 成本、安全、隐私边界

成本边界：

- 本阶段不调用真实 LLM，不产生模型费用。
- 未来 adapter 必须默认关闭，并限制单次评审场景数、turn 数和重试次数。
- 真实 LLM 输出不得进入常规 CI，避免不可预测费用。

安全边界：

- 不把 crisis/safety 输入交给未审计的自动评审结论直接裁决。
- safety recovery 场景必须保留人工复核，不能让模型评审结果自动修改安全策略。
- 不把 system prompt、inner_monologue 或安全策略细节发送给评审模型。

隐私边界：

- 不读取产品数据库或真实用户聊天。
- 不发送真实用户 PII；输入只允许使用 deterministic eval fixture 中的合成文本。
- 不读取环境变量，不读取 API key，不读取 `OPENAI_API_KEY`、`ANTHROPIC_API_KEY` 或任何真实 provider key。

## 非目标

- 不实现 adapter。
- 不调用真实 LLM。
- 不读取或要求 API key。
- 不新增真实 LLM judge 实现。
- 不改 runtime 行为。
- 不新增正式 eval 场景。
- 不改 fake/local 正式回复。
- 不做前端。
- 不做多角色。
- 不把真实 LLM judge 接入 quality gate。

## 后续实现前置条件

未来若进入实现阶段，必须另起目标，并先新增失败测试证明：

1. 默认命令不会调用 adapter。
2. 缺少 API key 时不会读取环境变量或报错阻断 local smoke。
3. adapter 输出只能写入 manual-only 附件，不能写回 baseline。
4. quality gate 仍以 deterministic baseline、negative controls 和 local smoke 为准。
5. 真实 LLM 评审结果必须需要人工确认，不能自动覆盖 judge 分数。
