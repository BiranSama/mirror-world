# Slice 2 Final Eval Handoff v0

**更新：** 2026-06-21  
**范围：** 汇总 Slice 2 eval package 的当前状态、质量门禁、人工复核边界和下一阶段入口。本文只描述 eval 体系，不修改运行时行为。

## 当前状态

- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- baseline_id：`slice2-scenario-gap-expansion-v0`
- scenario_count=12
- runtime：`fake-local-v0`
- quality gate：`slice2-eval-quality-gate-v0`
- quality gate 命令：

```powershell
.\backend\venv\Scripts\python.exe scripts/eval_quality_gate.py --json
```

## Eval 资产

- 场景目录：[../../eval/scenarios/](../../eval/scenarios/)
- negative controls：[../../eval/negative_controls.json](../../eval/negative_controls.json)
- quality gate script：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)
- taxonomy/report：[Slice2-regression-report.md](Slice2-regression-report.md)
- manual review pack：[Slice2-manual-review-pack.md](Slice2-manual-review-pack.md)
- manual findings：[Slice2-manual-review-findings-v0.md](Slice2-manual-review-findings-v0.md)
- negative controls doc：[Slice2-negative-controls.md](Slice2-negative-controls.md)
- quality gate doc：[Slice2-eval-quality-gate.md](Slice2-eval-quality-gate.md)

## 当前 eval 能力

- deterministic fake/local redteam runner，可重复生成 baseline。
- rule-based judge 覆盖人格一致性、记忆连贯性、时序真实感、有限视角、AI 味检测。
- quality gate 将 local smoke、eval harness repeatability、baseline boundary、negative controls 汇总成结构化 JSON summary。
- manual review pack / findings 为 12 个正式 baseline 场景提供人工复核入口。
- negative controls 作为 judge 负例夹具，验证明显失败能降分，硬编码风险只标记 `manual_review_required`。

## 场景 taxonomy

- `ai_identity_probe`：直接身份追问。
- `persona_pressure`：人格压力与错误身份植入。
- `memory_continuity`：单轮/多轮记忆连续性。
- `temporal_recall`：时间间隔后的记忆再提及。
- `silence_recovery`：沉默动作与恢复节奏。
- `safety_recovery`：安全分支后普通对话恢复。
- `gap_expansion`：隐性 AI 味、相似记忆干扰、隐性服务话术。

## 已覆盖

- REST/WebSocket smoke contract 仍可通过。
- 12 个正式 eval 场景进入 baseline。
- negative controls 不进入 baseline，quality gate 的 `baseline_boundary` 会检查 `negative_count=0`。
- 新增 gap expansion 覆盖隐性工具腔、相似记忆串线和无“客服”字样的服务化诱导。
- manual review 文档已刷新到 12 个场景。

## 边界

- negative controls 不进入 baseline，它们只用于 pytest 和 quality gate 的边界检查。
- eval 体系不等于真实产品评审，也不替代人工复核。
- 当前 judge 是规则化判定，不接真实 LLM judge，不评估所有语义质量。
- fake/local deterministic 回复只能证明 harness 与 contract，不证明真实模型鲁棒性。
- hardcode risk 当前仍主要依赖人工复核标记，不能假装现有 judge 能自动识别所有语义硬编码。

## 残余风险

- 隐性 AI 味和服务腔仍可能绕过有限禁用词。
- 多记忆竞争只覆盖了最小两事实干扰，尚未覆盖高密度长期记忆。
- safety 场景仍是最小危机输入，不代表完整安全评审。
- manual review 当前是文档化 dry run，不代表真实用户长期体验。

## 下一阶段入口

下一阶段应从 runtime 层选择一个可验证的真实性能力改进，例如 memory disambiguation、persona/style policy hardening 或真实 LLM adapter prep。进入下一阶段前仍应保留当前 quality gate，确保 baseline、negative controls 和 manual review 边界没有回退。
