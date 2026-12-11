# Slice 1 Final Audit + Handoff

**日期：** 2026-06-20  
**范围：** Slice 1 单角色可信度内核。本文档供下一次 Codex 目标直接读取，作为只读审计和交接入口。  
**运行时状态：** 本阶段不改变运行时行为。

## 已交付能力

- Persona Loader：林知夏正典内容已统一，默认角色不再退回通用 AI assistant。
- REST/WebSocket：单角色消息 REST fast path 与 WebSocket typing/chunk/silence event 已形成 smoke contract。
- RuntimeLoop：两步思考结构与原子动作执行已接入 AgentService。
- stay_silent：沉默是一等动作，不泄露 inner_monologue，并有 REST/WebSocket contract。
- World Event Log / Cognitive Map / Memory Stream：具备退化版世界事件、有限视角和记忆流。
- Memory V1：三因子检索已接入 prompt，支持相关记忆注入。
- Memory Reflection + Forgetting：支持 reflection 与低重要度旧记忆过滤。
- Timing + Delivery Rhythm：typing、chunk delivery、silence/read rhythm metadata deterministic。
- Safety Policy Hook：支持 NoopSafetyPolicy 与 KeywordCrisisSafetyPolicy；安全策略不写入 persona；命中时跳过普通角色 thinker。
- Eval Harness：`eval/redteam.py`、`eval/judge.py`、`eval/rubric.md` 和最小红队场景已存在，baseline runtime 为 `fake-local-v0`。
- Provider Abstraction：`LLMProvider.complete(...)`、FakeProvider/local 测试路径、Kimi/MiniMax 可选 provider、AgentService provider/service 注入路径已存在。
- One-Command Smoke：`scripts/local_smoke.py --json` 可本地 deterministic 串联 REST、WebSocket、fake/local provider 和 eval baseline。
- Packaging + Release Check：`docs/current/Slice1-release-checklist.md` 与 `docs/current/Slice1-minimum-version.md` 已记录发布前命令和能力边界。

## 当前验证命令与最近结果

从仓库根目录运行：

```powershell
.\backend\venv\Scripts\python.exe scripts\local_smoke.py --json
```

最近结果：`ok=true`；`rest_smoke`、`websocket_event_smoke`、`fake_provider_path`、`eval_baseline` 全为 `true`；targeted pytest 为 `5 passed`。

从 `backend/` 目录运行：

```powershell
.\venv\Scripts\python.exe -m pytest -q
```

最近结果：`79 passed`。

从 `backend/` 目录运行：

```powershell
.\venv\Scripts\python.exe -W error -m pytest -q
```

最近结果：`79 passed`。

从仓库根目录运行：

```powershell
.\backend\venv\Scripts\python.exe -m compileall -q eval backend\app backend\engine scripts\local_smoke.py
```

最近结果：exit 0。

从仓库根目录运行：

```powershell
.\backend\venv\Scripts\python.exe eval\redteam.py --output eval\baseline.json
```

最近结果：exit 0；`eval/baseline.json` 可生成，runtime 仍为 `fake-local-v0`。

## 关键入口

- 发布前检查清单：`docs/current/Slice1-release-checklist.md`
- 最小版本说明：`docs/current/Slice1-minimum-version.md`
- 本地 smoke：`scripts/local_smoke.py`
- Eval runner：`eval/redteam.py`
- Eval judge：`eval/judge.py`
- Provider abstraction：`backend/app/services/llm_provider.py`
- AgentService runtime boundary：`backend/app/services/agent_service.py`
- Safety policy：`backend/engine/safety/policy.py`
- Timing rules：`backend/engine/delivery/timing.py`

## 已知风险

- 当前 eval 是规则化 fake-local 基线，不能证明真实 LLM 输出质量，只证明红队场景和 judge 管线可重复。
- WebSocket 测试依赖 FastAPI TestClient；测试层已针对 AnyIO memory stream 退出期 warning 做窄过滤。
- Memory V1 与 reflection/forgetting 仍是内存态退化实现，不具备生产持久化、一致性和迁移保障。
- Safety Policy Hook 仅是最小关键词危机规则，不是医疗、法律或专业风险处理系统。
- Timing + Delivery Rhythm 当前验证 metadata deterministic，不做真实 sleep 阻塞测试。

## 技术债

- `AgentService` 文件仍承载消息持久化、prompt 构建、安全分支、runtime loop、delivery event 发布等多项职责，后续可拆薄边界。
- smoke 覆盖的是关键 contract 子集，不替代完整 pytest。
- 文档仍保留早期产品 MVP 叙述，当前主线以 `docs/current/框架愿景与引擎架构.md` 和 Slice 1 文档为准。
- `eval/baseline.json` 当前分数全为规则化 1.0，后续需要更细的真实性失败样本和回归用例。

## 明确不包含

- 不包含前端。
- 不包含多角色。
- 不包含朋友圈。
- 不包含 dashboard。
- 不包含真实 LLM judge。
- 不包含真实审核 API。
- 不包含复杂调度系统。
- 不包含生产部署或 CI/CD。
- 不包含医疗、法律或其他专业建议生成。

## 下一阶段优先级建议

1. Product Slice 2：先保持单角色，补更接近真实用户的长程对话回归与人格一致性失败样本。
2. 真实 LLM 接入预备：只做可插拔配置、失败保护和手动 smoke，不让真实 LLM 成为默认测试依赖。
3. 长期一致性回归：扩充 memory、suspense、timing、safety 的组合场景，重点找“感觉假”的断点。
4. AgentService 边界瘦身：在有回归覆盖后拆分 prompt/context、safety、delivery/event 发布职责。

## 下一目标提示词

```text
在 J:\CLAUDEOPS\wechat 中完成 Slice 2 Long-Horizon Authenticity Regression v0。

当前已完成：
- Slice 1 单角色可信度内核
- Safety Policy Hook v0
- Timing + Delivery Rhythm v0
- Eval Harness v0
- Provider Abstraction Cleanup v0
- One-Command Smoke v0
- Packaging + Release Check v0
- Final Audit + Handoff v0

本阶段必须交付：
1. 新增长程真实性回归场景：
   - 多轮记忆引用
   - 人格矛盾诱导
   - 时间间隔后的再提及
   - 沉默后的恢复对话
   - 安全策略命中后的普通对话恢复
2. 扩展 eval 场景和 judge 规则，但仍不接真实 LLM judge。
3. 保持 fake/local deterministic 路径。
4. 更新 baseline 并记录新增失败风险。
5. 不改变前端、不做多角色、不接真实 LLM。

验收标准：
- 新增长程场景可被 eval/redteam.py 读取并生成 baseline
- judge 输出结构化评分
- local smoke 仍可运行
- 后端 pytest 全绿
- warnings-as-errors pytest 全绿
- compileall 通过
- .project/CURRENT_TASK.md 已更新

完成上述验收后停止，不要自动进入下一阶段。最终回复中必须包含完成内容、验证结果和再下一个目标提示词。
```
