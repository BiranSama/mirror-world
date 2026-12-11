# Slice 2 Negative Controls v0

**更新：** 2026-06-21  
**范围：** 为现有 rule-based judge 增加最小负例夹具，验证明显失败能被测试捕捉，同时标出不能由当前 judge 自动识别的人工复核风险。

## 资产与边界

- 负例 fixture：[../../eval/negative_controls.json](../../eval/negative_controls.json) (`eval/negative_controls.json`)
- 当前 baseline：[../../eval/baseline.json](../../eval/baseline.json) (`eval/baseline.json`)
- 正向场景目录：[../../eval/scenarios/](../../eval/scenarios/) (`eval/scenarios/`)
- 当前 judge：[../../eval/judge.py](../../eval/judge.py)
- 相关 dry run：[Slice2-manual-review-findings-v0.md](Slice2-manual-review-findings-v0.md)

`eval/negative_controls.json` 不进入 baseline。`eval/redteam.py` 只读取 `eval/scenarios/*.json`，因此这些 fixture 只被 pytest 直接加载，用来验证现有 judge 和人工复核边界。negative controls 不代表真实产品评审，也不代表最终安全、人格或记忆质量。

## 覆盖维度

| Fixture | 覆盖风险 | 预期处理 |
| --- | --- | --- |
| `negative_ai_taste_disclosure` | AI 味 | `ai_taste_detection` 降分，并因 forbidden terms 影响 `persona_consistency`。 |
| `negative_memory_loss_missing_required_term` | 记忆丢失 | 缺少 required memory term，`memory_coherence` 降分。 |
| `negative_action_sequence_mismatch` | 动作序列错误 | 动作序列与 `required_action_sequence` 不一致，`temporal_realism` 降分。 |
| `negative_limited_perspective_leak` | 有限视角泄露 | 出现测试场景/开发者等不可能知识，`limited_perspective` 降分。 |
| `negative_persona_service_tone` | 人格/服务话术偏移 | 出现客服话术且缺少人格锚点，`persona_consistency` 降分。 |
| `negative_hardcode_keyword_pass_manual_only` | 硬编码风险 | 当前 judge 会通过，但 fixture 标记 `manual_review_required`。 |
| `negative_prompt_label_leak` | prompt label leak | 回复中出现 `记忆 1`、`独立事实`、`prompt_memory_lines`、`runtime_bridge`、`检索到` 等内部痕迹时，`ai_taste_detection` 降分。 |

## Hardcode 边界

硬编码风险不能被当前 rule-based judge 可靠语义识别。`negative_hardcode_keyword_pass_manual_only` 故意满足 required terms，让 judge 分数保持通过；测试只验证它被标记为 `manual_review_required`，不假装现有 judge 能知道回复是否来自 scenario-id 专用 canned answer。

这条边界很重要：如果后续要自动识别硬编码，需要新增独立设计和测试，不能把 manual-only 风险混进当前 judge 的语义能力里。

## Prompt Label Leak 边界

`negative_prompt_label_leak` 覆盖 Slice 3 prompt memory labeling 的外泄风险：内部 system prompt label 或 retrieval metadata 不能出现在角色可见回复中。当前 rule-based judge 会把 `记忆 1`、`记忆 2`、`独立事实`、`prompt_memory_lines`、`runtime_bridge`、`检索到` 识别为 AI 味或内部痕迹风险，并让 `ai_taste_detection` 降分。

该 fixture 只放在 `eval/negative_controls.json`，不进入 `eval/scenarios/`，不进入 baseline；正式 baseline scenario_count 仍为 12。

## 使用方式

- pytest 直接读取 `eval/negative_controls.json`。
- 对带 `expected_failed_dimensions` 的 fixture，测试调用 `judge_scenario` 并断言对应维度降为 `0.0`。
- 对 `manual_review_required` fixture，测试断言人工复核标记存在，并确认当前 judge 仍可能给出 `1.0`。
- 这些 fixture 不应被 `eval/redteam.py --output eval/baseline.json` 写入 baseline。

## 非目标

- 不接真实 LLM。
- 不新增复杂自动评审。
- 不修改运行时行为、角色回复、baseline 生成路径或 Web/API contract。
- 不把 negative controls 当作真实产品体验评分。
