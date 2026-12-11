# Slice 1 最小版本说明

**版本定位：** Slice 1 是单角色可信度内核的本地可验证版本。它提供一条从消息输入到角色输出、时序 metadata、安全分支、记忆检索、评测基线和本地 smoke 的闭环。

## 当前包含

- 单角色：当前只围绕林知夏构建，不包含多角色调度。
- REST/WebSocket：支持单角色消息 REST fast path 与 WebSocket typing/chunk/silence event。
- RuntimeLoop：支持两步思考结构和原子动作执行。
- stay_silent：沉默是一等动作，返回稳定 REST/WebSocket contract。
- Memory V1：支持三因子检索、reflection/forgetting 退化版和 prompt 注入。
- Timing + Delivery Rhythm：支持 deterministic typing、chunk delivery、silence/read rhythm metadata。
- Safety Policy Hook：支持 NoopSafetyPolicy 与 KeywordCrisisSafetyPolicy，安全响应不写入 persona。
- Eval Harness：支持 fake-local redteam 场景、rule-based judge 和 `eval/baseline.json`。
- Provider Abstraction：支持 `LLMProvider.complete(...)`、Kimi/MiniMax 可选 provider、FakeProvider/local 测试路径。
- One-Command Smoke：支持 `scripts/local_smoke.py --json` 串联 REST、WebSocket、fake/local provider 和 eval baseline。

## 明确不包含

- 不包含前端。
- 不包含多角色。
- 不包含朋友圈。
- 不包含真实 LLM judge。
- 不包含 dashboard。
- 不包含复杂调度系统。
- 不包含真实审核 API。
- 不包含医疗、法律或其他专业建议生成。
- 不包含生产部署、CI/CD 或发布流水线。

## 本地验证入口

- 发布前检查清单：`docs/current/Slice1-release-checklist.md`
- 本地 smoke：`scripts/local_smoke.py`
- eval baseline：`eval/redteam.py --output eval/baseline.json`
- provider 抽象：`backend/app/services/llm_provider.py`
- safety policy：`backend/engine/safety/policy.py`
- timing 规则：`backend/engine/delivery/timing.py`

## 使用约束

Slice 1 的测试与 smoke 必须在无真实 API key 环境下可运行。真实 provider 可以保留为可选实现，但不能成为测试、eval 或 release check 的必要条件。
