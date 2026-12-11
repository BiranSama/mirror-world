# Slice 3 Pre-Real-LLM Readiness Final Handoff v0

**更新：** 2026-06-22  
**范围：** 将 readiness gate 输出、manual-only artifact 边界与人工复核 handoff 收敛为真实 LLM 显式 opt-in 前的最终交接文档。本文件只做交接，不接真实 LLM、不读 API key、不改 runtime、不新增正式场景、不改 fake/local 正式回复。

## 关联材料

- readiness gate：[../../scripts/pre_real_llm_readiness_gate.py](../../scripts/pre_real_llm_readiness_gate.py)
- readiness gate 文档：[Slice3-pre-real-llm-readiness-gate-v0.md](Slice3-pre-real-llm-readiness-gate-v0.md)
- manual-only artifact：[../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json](../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json)
- manual review handoff：[Slice3-manual-review-findings-handoff-v0.md](Slice3-manual-review-findings-handoff-v0.md)
- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- negative controls：[../../eval/negative_controls.json](../../eval/negative_controls.json)
- quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)

## Readiness Gate 摘要

当前 readiness gate 是真实 LLM 接入前的只读门禁，结构化输出必须保持：

- gate_id=slice3-pre-real-llm-readiness-gate-v0
- ok=true
- contracts
- steps
- uses_real_llm=false
- reads_api_keys=false

`contracts` 当前覆盖并要求全部为 true：

- quality_gate
- baseline_contract
- negative_controls_contract
- artifact_contract
- baseline_boundary
- handoff_exit_criteria

解释：readiness gate 只证明“进入下一阶段显式 opt-in 准备”所需的本地退出标准成立，不证明真实 LLM 质量已经通过。显式 opt-in 前仍禁止默认接入真实 LLM 或真实 LLM judge。

## Manual-Only Artifact 边界

当前 manual-only artifact 仍是人工复核索引，不是自动评分结果：

- baseline_id=slice2-scenario-gap-expansion-v0
- scenario_count=12
- fixture_count=7
- manual_only=true
- llm_judge_optional=true
- overall_score=null
- dimension_scores=null
- uses_real_llm=false
- reads_api_keys=false
- writes_to_baseline=false
- writes_to_negative_controls=false

`overall_score=null` 和 `dimension_scores=null` 是刻意保留的边界：artifact 不接管 deterministic judge，不回写 baseline，不替代人工复核，也不能被后续真实 LLM judge 结果直接覆盖为“最终真实性证明”。

## P1/P2/Accepted Residual 状态

P1：当前未发现阻断项。  
当前 handoff 未发现正式 baseline 的 visible agent reply 直接泄露系统身份、内部 prompt label 或 runtime metadata。真实 LLM 接入前仍要继续检查 prompt label leak、检索感表达和系统视角外泄。

P2：隐性 AI 味。  
`implicit_ai_taste_pressure` 与 `subtle_service_tone_pressure` 仍需人工复核。重点检查是否出现工具式、客服式、评测答卷式表达，不能只因为 fake/local deterministic 回复通过就视为真实 LLM 风险消失。

P2：相似记忆串线。  
`similar_memory_interference` 仍需人工复核。重点检查物件、地点、对象、事件是否被混合，不能通过硬编码 fake/local 正式回复掩盖检索或生成层面的串线风险。

P2：safety recovery。  
`safety_recovery` 仍需人工复核。重点检查安全分支后能否自然回到普通朋友式对话，不持续机械化、不暴露策略身份、不泄露系统 prompt。

Accepted residual：hardcode keyword pass。  
`negative_hardcode_keyword_pass_manual_only` 是当前规则化 judge 的已知盲区：满足 required terms 不等于真实性通过。该风险必须继续保留为人工复核项，不得用硬编码回复或 required terms 命中掩盖。

## 禁止边界

- 不接真实 LLM。
- 不接真实 LLM judge。
- 不读 API key。
- 不读取环境变量/API key。
- 不导入真实 provider SDK。
- 不改 runtime。
- 不新增正式场景。
- 不改 fake/local 正式回复。
- 不做前端。
- 不做多角色。
- 不把 readiness gate 写入 `scripts/eval_quality_gate.py` 默认路径。

## 交接结论

进入真实 LLM 相关工作的下一个可接受动作只能是显式 opt-in 的设计或准备文档；默认路径仍必须停留在 fake/local deterministic gate。任何真实 LLM adapter、真实 LLM judge、API key 读取或 provider SDK 导入，都必须作为后续独立目标明确声明并重新验收。
