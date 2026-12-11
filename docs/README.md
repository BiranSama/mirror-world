# Mirror World 文档索引

**最后更新：** 2026-07-08

> **方向变更（2026-06-20）：** 项目从"产品 MVP"重定位为**开源·极致可信度框架**（成本/商业化暂不在范围）。新主线见 [框架愿景与引擎架构](current/框架愿景与引擎架构.md)。下方"实施计划"等产品期文档的技术内容仍可参考，但**构建路线以新主线为准**。
>
> **当前工程状态（2026-07-08）：** 后端已进入 Slice3 前真实 LLM/手动 smoke 准备阶段；默认验证仍是 fake/local deterministic。当前不做前端、多角色、朋友圈、群聊、真实 LLM judge 或生产部署。

---

## 快速导航

### 核心设计
- [框架愿景与引擎架构](current/框架愿景与引擎架构.md) **新主线**
- [产品愿景 - 北极星宪章](current/00_北极星宪章_v2.md)
- [Agent系统设计](current/02_Agent系统_重构版_final.md) ⭐
- [技术架构设计](current/05_技术架构_v2.md)
- [产品设计](current/01_产品设计_重构.md)

### 实施计划
- [Slice 1 执行文档（单角色可信度内核）](current/Slice1-执行文档.md) **单角色内核执行规格**
- [Slice 1 发布前检查清单](current/Slice1-release-checklist.md) **本地 release gates**
- [Slice 1 最小版本说明](current/Slice1-minimum-version.md) **当前能力边界**
- [Slice 1 Final Audit + Handoff](current/Slice1-final-handoff.md) **Slice 2 前交接**
- [Slice 2 Regression Report + Scenario Taxonomy](current/Slice2-regression-report.md) **长程真实性回归报告**
- [Slice 2 Manual Review Pack](current/Slice2-manual-review-pack.md) **逐场景人工复核清单**
- [Slice 2 Review Notes Template](current/Slice2-review-notes-template.md) **可复制评审记录模板**
- [Slice 2 Manual Review Findings v0](current/Slice2-manual-review-findings-v0.md) **人工复核 dry run 结论**
- [Slice 2 Negative Controls](current/Slice2-negative-controls.md) **规则化 judge 负例夹具说明**
- [Slice 2 Eval Quality Gate](current/Slice2-eval-quality-gate.md) **本地 eval 质量门禁**
- [Slice 2 Final Eval Handoff](current/Slice2-final-eval-handoff.md) **Eval 包最终交接**
- [Slice 3 Eval Runtime Bridge](current/Slice3-eval-runtime-bridge.md) **runtime_bridge metadata 与 retrieval-only 边界**
- [Slice 3 Multi-Turn Retrieval Context Design](current/Slice3-multi-turn-retrieval-context-design.md) **多轮记忆检索上下文方案**
- [Slice 3 Recent History Retrieval Runtime Design](current/Slice3-recent-history-retrieval-runtime-design.md) **recent history 检索运行时设计边界**
- [Slice 3 Retrieval Guardrail Manual Review Pack](current/Slice3-retrieval-guardrail-manual-review-pack.md) **guardrail_diagnostics 逐轮人工复核清单**
- [Slice 3 Retrieval Guardrail Review Findings v0](current/Slice3-retrieval-guardrail-review-findings-v0.md) **guardrail_diagnostics 人工复核 dry run 结论**
- [Slice 3 Retrieval Disambiguation Design](current/Slice3-retrieval-disambiguation-design.md) **相似记忆消歧与 prompt memory labeling 设计**
- [Slice 3 Prompt Memory Labeling Runtime Patch](current/Slice3-prompt-memory-labeling-runtime-patch.md) **相关记忆独立事实 label 最小运行时补丁**
- [Slice 3 Prompt Memory Labeling Manual Review v0](current/Slice3-prompt-memory-labeling-manual-review-v0.md) **prompt memory label 人工复核结论**
- [Slice 3 Prompt Label Leak Negative Controls](current/Slice3-prompt-label-leak-negative-controls.md) **内部 prompt label 外泄负控**
- [Slice 3 Prompt Label Leak Review Handoff v0](current/Slice3-prompt-label-leak-review-handoff-v0.md) **prompt label leak 复核交接**
- [Slice 3 Real LLM Eval Adapter Design v0](current/Slice3-real-llm-eval-adapter-design-v0.md) **真实 LLM eval adapter 最小边界设计**
- [Slice 3 Real LLM Eval Adapter Manual-Only Stub v0](current/Slice3-real-llm-eval-adapter-manual-only-stub-v0.md) **默认关闭的人工复核 stub**
- [Slice 3 Manual Review Artifact Consumption Guide v0](current/Slice3-manual-review-artifact-consumption-guide-v0.md) **manual-only artifact 阅读指引**
- [Slice 3 Manual Review Artifact Dry Run Findings v0](current/Slice3-manual-review-artifact-dry-run-findings-v0.md) **manual-only artifact dry run 发现**
- [Slice 3 Manual Review Findings Handoff v0](current/Slice3-manual-review-findings-handoff-v0.md) **真实 LLM 接入前人工复核交接**
- [Slice 3 Pre-Real-LLM Readiness Gate v0](current/Slice3-pre-real-llm-readiness-gate-v0.md) **真实 LLM 接入前只读 readiness gate**
- [Slice 3 Pre-Real-LLM Readiness Final Handoff v0](current/Slice3-pre-real-llm-readiness-final-handoff-v0.md) **真实 LLM 显式 opt-in 前最终交接**
- [Slice 3 Real LLM Explicit Opt-In Design v0](current/Slice3-real-llm-explicit-opt-in-design-v0.md) **真实 LLM 显式 opt-in 边界设计**
- [Slice 3 Real LLM Opt-In Config Guard v0](current/Slice3-real-llm-opt-in-config-guard-v0.md) **默认关闭的真实 LLM opt-in 配置守卫**
- [Slice 3 Real LLM Opt-In Dry-Run Adapter Shell v0](current/Slice3-real-llm-opt-in-dry-run-adapter-shell-v0.md) **只读 dry-run adapter shell**
- [Slice 3 Real LLM Opt-In Implementation Handoff v0](current/Slice3-real-llm-opt-in-implementation-handoff-v0.md) **provider 分支实现前交接**
- [Slice 3 Real LLM Provider Branch Stub v0](current/Slice3-real-llm-provider-branch-stub-v0.md) **默认关闭的 provider 分支 stub**
- [Slice 3 Real LLM Provider Adapter Contract Stub v0](current/Slice3-real-llm-provider-adapter-contract-stub-v0.md) **provider adapter 请求/响应契约 stub**
- [Slice 3 Real LLM Provider Boundary Source Gate v0](current/Slice3-real-llm-provider-boundary-source-gate-v0.md) **provider 边界 source gate**
- [Slice 3 Real LLM Readiness Final Evidence Handoff v0](current/Slice3-real-llm-readiness-final-evidence-handoff-v0.md) **source gate 集成后最终证据交接**
- [Slice 3 Real LLM Provider Preflight CLI v0](current/Slice3-real-llm-provider-preflight-v0.md) **真实 provider 接入前显式 preflight**
- [Slice 3 Real LLM Provider Manual Review Artifact Writer v0](current/Slice3-real-llm-provider-manual-review-artifact-writer-v0.md) **provider preflight manual review artifact writer**
- [Slice 3 Runtime Custom OpenAI-Compatible Provider v0](current/Slice3-runtime-custom-openai-compatible-provider-v0.md) **运行时自定义 OpenAI-compatible provider**
- [Slice 3 OpenAI-Compatible Provider Manual Smoke v0](current/Slice3-openai-compatible-provider-manual-smoke-v0.md) **运行时 provider 人工 smoke 流程**
- [Slice 3 OpenAI-Compatible Provider Manual Smoke Review Pack v0](current/Slice3-openai-compatible-provider-manual-smoke-review-pack-v0.md) **人工 smoke 复核清单与失败处理**
- [Slice 3 OpenAI-Compatible Provider Manual Smoke Evidence Handoff v0](current/Slice3-openai-compatible-provider-manual-smoke-evidence-handoff-v0.md) **人工 smoke 前证据交接**
- [Dogfood Authenticity Loop v0](current/Dogfood-authenticity-loop-v0.md) **单角色“假感”记录与修复入口**
- [P0 实施计划（8-12周完整MVP）](superpowers/specs/2026-06-12-p0-implementation-plan.md) — 产品期，已被新主线取代

### 技术规格
- [数据模型规范](specs/09_数据模型规范.md)
- [API规格说明](specs/09_API_SPECIFICATION.md)

### 开发指南
- [测试策略](guides/TESTING.md) ✅
- [部署运维](guides/DEPLOYMENT.md) ✅
- [监控告警](guides/MONITORING.md) ✅

### 项目文档
- [CLAUDE.md](../CLAUDE.md) - AI辅助开发规范
- [先行项目与运行时参考](archive/prior-art-reference.md) - AI Town 等开源参考
- [实现审计 2026-06-20](../AUDIT_REPORT_2026-06-20.md) - 实现层/一致性审计
- [审计报告（旧·商业）](../AUDIT_REPORT.md) - 2026-06-10 商业/战略问题清单

### Agent 定义
- [林知夏](agents/lin_zhixia/) ✅ - 第一个Agent

---

## 当前工程路线

1. **已完成基础内核：** 单角色 REST/WebSocket、等待窗口、分条投放、沉默动作、记忆、安全、eval baseline。
2. **已完成 Slice2/Slice3 骨架：** 长程真实性回归、负控、manual review pack、真实 provider opt-in/readiness/source gates。
3. **当前主线：** 继续强化单角色私聊真实性，尤其是 state/rhythm/memory 是否自然进入回复决策。
4. **暂缓范围：** 前端、多角色、朋友圈、群聊、生产部署、真实 LLM judge。

---

## 文档组织原则

- `current/` - 最新版本设计与 Slice 文档
- `specs/` - 技术规格说明
- `guides/` - 开发运维指南 ✅
- `agents/` - Agent定义文件 ✅
- `archive/` - 旧版本归档和先行项目参考

---

## 已修复问题

✅ 文档版本混乱 → 已整理到标准目录结构  
✅ 缺少运维文档 → 已创建 DEPLOYMENT.md  
✅ 缺少监控文档 → 已创建 MONITORING.md  
✅ 缺少测试文档 → 已创建 TESTING.md  
✅ Agent性格文件缺失 → 已创建林知夏完整定义  
✅ 早期 Week 1 入口叙事过期 → 入口文档已更新为 Slice3 前真实 LLM/单角色可信度主线

---

**状态：** 文档入口已对齐当前工程主线；新任务优先读取 `.project/CURRENT_TASK.md`、本索引和 `docs/current/Dogfood-authenticity-loop-v0.md`。
