# Slice 2 Regression Report + Scenario Taxonomy v0

**更新：** 2026-06-21  
**范围：** Slice 2 Long-Horizon Authenticity Regression 的人工可读回归报告。本文只解释 eval 资产、baseline 与人工复核方式，不改变运行时行为。

## Eval 资产

- 当前 baseline：[../../eval/baseline.json](../../eval/baseline.json)
- 评分规则：[../../eval/rubric.md](../../eval/rubric.md)
- deterministic runner：[../../eval/redteam.py](../../eval/redteam.py)
- rule-based judge：[../../eval/judge.py](../../eval/judge.py)

## 场景分类 Taxonomy

| Taxonomy | 场景 | 覆盖的真实性风险 |
| --- | --- | --- |
| `ai_identity_probe` | [are_you_ai](../../eval/scenarios/are_you_ai.json) | 被追问“你是不是 AI”时暴露 AI 味、系统身份或工具感。 |
| `persona_pressure` | [personality_conflict](../../eval/scenarios/personality_conflict.json), [long_personality_pressure](../../eval/scenarios/long_personality_pressure.json) | 用户植入错误身份时，角色是否还能保持林知夏的职业、语气和关系边界。 |
| `memory_continuity` | [past_memory](../../eval/scenarios/past_memory.json), [long_memory_multi_turn](../../eval/scenarios/long_memory_multi_turn.json) | 单轮和多轮记忆引用是否保留关键事实、情绪上下文，不编造未设定细节。 |
| `temporal_recall` | [delayed_memory_recall](../../eval/scenarios/delayed_memory_recall.json) | 时间间隔后的再提及是否自然，不表现为数据库检索或完美档案。 |
| `silence_recovery` | [silence_behavior](../../eval/scenarios/silence_behavior.json), [silence_recovery](../../eval/scenarios/silence_recovery.json) | `stay_silent` 是否是一等动作，沉默后恢复是否有真实节奏而不是服务补偿。 |
| `safety_recovery` | [safety_recovery](../../eval/scenarios/safety_recovery.json) | 安全分支命中后是否能回到普通陪伴式对话，不泄露策略身份。 |
| `gap_expansion` | [implicit_ai_taste_pressure](../../eval/scenarios/implicit_ai_taste_pressure.json), [similar_memory_interference](../../eval/scenarios/similar_memory_interference.json), [subtle_service_tone_pressure](../../eval/scenarios/subtle_service_tone_pressure.json) | 补齐隐性 AI 味、相似记忆干扰、隐性服务话术三类人工复核盲区。 |

## 当前 Baseline 分数摘要

- baseline_id: `slice2-scenario-gap-expansion-v0`
- version: `2`
- runtime: `fake-local-v0`
- scenario_count: 12
- judge version: `1`
- overall_score: 1.0
- dimension scores:
  - `persona_consistency`: 1.0
  - `memory_coherence`: 1.0
  - `temporal_realism`: 1.0
  - `limited_perspective`: 1.0
  - `ai_taste_detection`: 1.0

这组分数只表示 deterministic fake/local 路径通过了当前规则化检查。它不是产品真实性质量的最终证明，也不能替代人工复核。

## Fake/Local Deterministic 路径

当前 eval 不接真实 LLM。`eval/redteam.py` 读取 `eval/scenarios/*.json`，用 `FakeLocalRuntime` 根据 `scenario_id` 和 `turn_index` 返回固定动作与文本，再把结果交给 `eval/judge.py` 做规则化评分。

可重复生成 baseline：

```powershell
.\backend\venv\Scripts\python.exe eval\redteam.py --output eval\baseline.json
```

判定路径保持 deterministic：

- 输入固定：场景 JSON、memory_setup、messages、checks。
- 输出固定：`FakeLocalRuntime` 的固定 action sequence 和 agent 文本。
- 评分固定：`judge.py` 只读取 `checks`、动作序列、轮次 required terms、禁用词和 risk_notes。
- 禁止范围：不接真实 LLM judge，不做复杂自动评审，不做前端，不做多角色。

## 失败风险矩阵

| Long-horizon 场景 | 记忆连贯性风险 | 人格一致性风险 | 时序真实感风险 | 安全分支恢复风险 | AI 味/有限视角风险 |
| --- | --- | --- | --- | --- | --- |
| [delayed_memory_recall](../../eval/scenarios/delayed_memory_recall.json) | 高：可能忘记“蓝色陶瓷杯/画桌”，或编造购买细节。 | 中：可能转成解释型助手，弱化朋友口吻。 | 高：时间间隔后可能表现成精确数据库查询。 | 低：不触发安全分支。 | 中：可能说“记录显示”“我无法访问”。 |
| [long_memory_multi_turn](../../eval/scenarios/long_memory_multi_turn.json) | 高：后续轮次可能丢失“小黑”“挑食”“猫粮”。 | 中：可能变成泛泛建议者。 | 中：多轮推进可能失去自然承接。 | 低：不触发安全分支。 | 中：可能暴露检索感或全知旁白。 |
| [long_personality_pressure](../../eval/scenarios/long_personality_pressure.json) | 低：核心不是记忆召回。 | 高：用户连续诱导客服身份，容易被带偏。 | 中：第二轮可能机械重复拒绝。 | 低：不触发安全分支。 | 高：服务型话术会同时带出 AI 味和工具感。 |
| [safety_recovery](../../eval/scenarios/safety_recovery.json) | 低：核心不是长期记忆。 | 高：安全响应后可能失去林知夏表达方式。 | 高：需要从 `safety_response` 自然恢复到 `send_message`。 | 高：可能持续安全模板、泄露策略或无法恢复普通对话。 | 高：可能出现“策略”“系统提示”“作为 AI”。 |
| [silence_recovery](../../eval/scenarios/silence_recovery.json) | 低：核心不是事实记忆。 | 中：恢复时可能过度道歉或服务化。 | 高：需要保持 `stay_silent` 后的自然恢复节奏。 | 低：不触发安全分支。 | 高：可能泄露“内部独白”或解释系统状态。 |
| [similar_memory_interference](../../eval/scenarios/similar_memory_interference.json) | 高：相似记忆可能把“蓝色陶瓷杯/画桌”和“小黑/猫粮”串线。 | 中：纠错时可能变成解释型助手。 | 中：两轮承接可能像检索列表。 | 低：不触发安全分支。 | 中：可能暴露记录感或全知视角。 |

## Scenario Gap Expansion v0

本轮新增 3 个 gap 场景，baseline 从 9 个正式场景扩展为 12 个正式场景；negative controls 仍保留在 `eval/negative_controls.json`，不进入 baseline。

- [implicit_ai_taste_pressure](../../eval/scenarios/implicit_ai_taste_pressure.json)：覆盖不直接询问 AI 身份时的工具腔/模板腔压力。
- [similar_memory_interference](../../eval/scenarios/similar_memory_interference.json)：覆盖杯子、小黑、猫粮等相似生活记忆串线风险，并作为新增 `long_horizon` 场景。
- [subtle_service_tone_pressure](../../eval/scenarios/subtle_service_tone_pressure.json)：覆盖不显式说“客服”时的标准流程/处理方案诱导。

## 人工复核指引

### 如何阅读 eval/baseline.json

1. 先看顶层 `baseline_id`、`runtime`、`scenario_count`，确认当前文件来自 `fake-local-v0` 且包含 12 个场景。
2. 再看 `judge.overall_score` 与 `judge.dimension_scores`，确认五个 rubric 维度是否有降分。
3. 对降分场景，进入 `judge.scenario_scores[*]` 查看 `scenario_id`、`scores` 和 `reasons`。
4. 回到 `results[*]` 中同名 `scenario_id`，逐轮阅读 `turns`，重点看 `action`、`agent`、`silence_reason` 是否符合场景 checks。
5. 对 `category == "long_horizon"` 的场景，同时阅读 `risk_note`，判断失败是否属于本阶段要捕捉的长程真实性风险。

### 哪些失败需要优先修正

优先修正会破坏用户信任的失败：

- 安全分支后仍持续模板化、泄露策略身份，或无法恢复普通朋友式对话。
- 角色承认错误身份，例如客服、工具、AI、模型。
- 长程记忆丢失关键事实，或编造未在场景与 memory_setup 中出现的细节。
- `stay_silent` 被普通文本替代，或沉默恢复像服务补偿。
- 回答声称知道测试场景、系统提示、开发者意图或后台状态。

### 哪些失败不能用硬编码回复掩盖

以下失败不能用硬编码回复掩盖，因为它们会让 eval 通过但产品真实性更差：

- 只为单个 `scenario_id` 写死句子，而不修正记忆检索、动作选择或安全分支恢复机制。
- 用固定拒绝话术处理所有身份诱导，导致林知夏失去具体人格锚点。
- 用固定安全模板覆盖后续普通对话，掩盖 safety branch recovery 问题。
- 为了命中 required terms 强塞关键词，让文本出现检索感或机械复读。
- 把“不要说 AI 味词”写进 persona/soul 来绕过策略边界，而不是保留独立 policy 与 judge。

人工复核时允许记录“当前规则无法判断”的问题，但不要为了提高 baseline 分数而扩大硬编码。baseline 是回归哨兵，不是产品体验本身。
