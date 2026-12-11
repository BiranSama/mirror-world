# Mirror World 实现审计报告

**审计时间：** 2026-06-20
**审计范围：** 全量设计文档 + 全量后端代码 + Agent 人格文件 + git 状态
**审计方式：** 文档通读 + 后端代码逐文件静态走查 + 客户端↔服务端路径追踪 + git 核验
**审计性质：** 只读审计，未改动任何代码或配置
**关联文档：** 本报告聚焦**实现层与一致性**；商业模型/战略层问题见早期 [`AUDIT_REPORT.md`](AUDIT_REPORT.md)（2026-06-10，仍未解决，互补阅读）

> **2026-07-08 状态说明：** 本报告保留 2026-06-20 当时的只读审计结论，以下多项阻断问题已经在后续 Slice1/Slice2/Slice3 工作中解决或重定位：运行时人格已迁移到 `backend/content/characters/lin_zhixia/`，`soul.md` 与 `docs/agents/lin_zhixia/soul.md` 对齐；等待窗口、WebSocket、chunk contract、memory、safety、eval、dogfood review 与 provider opt-in/readiness gates 已落地；当前主线已从产品 MVP 路线调整为单角色可信度内核与开源框架路线。新的状态入口以 `.project/CURRENT_TASK.md`、`docs/README.md`、`docs/current/框架愿景与引擎架构.md` 和 `docs/current/Dogfood-authenticity-loop-v0.md` 为准。

---

## 执行摘要（TL;DR）

| 维度 | 评价 |
|------|------|
| 设计文档 | 🟢 成熟、自洽、足以驱动开发——项目最强资产 |
| 后端代码 | 🟡 结构干净的合理骨架，但存在 **3 个阻断级缺陷，导致"第一次对话"目前端到端跑不通** |
| 工程纪律 | 🔴 全部成果**未提交 git**；首个 Agent 人格**分裂成两个互相矛盾的版本**；存在混入真实 `.env` 的**重复目录** |
| 战略前提 | 🔴 早期审计判定的"商业模型不盈利 / 状态一致性是头号风险"等"做不做级"决策**仍悬空**，但编码已推进 |
| 实际进度 | 约 **Week 1 Day 2**（12 周 MVP 计划的最早期，仍在第一个里程碑内） |

**一句话结论：** 想法和设计很扎实，骨架也已搭起，但当前磁盘上的代码**没有任何一条路径能返回真正的 Agent 回复**，且工程卫生（提交、人格正典唯一性、密钥）存在需要立刻处理的风险。

---

## 一、项目概述

**Mirror World** 是一个用微信 UI 包裹、完全由自治 AI Agent 驱动的"平行社交世界"。核心命题不是"使用 AI 工具"，而是"生活在一个有人在乎你的地方"——联系人、朋友圈、群聊全部是拥有持久人格、记忆、关系网络的 Agent。

**最高原则**（来自 `docs/current/00_北极星宪章_v2.md`）：
- 真实感高于功能性——任何"假"的东西都是产品失败
- 世界不为用户表演；关系需要时间积累；有限胜于完美
- 状态一致性优先于速度——Agent **绝不能**在私聊和朋友圈自相矛盾（`docs/current/05_技术架构_v2.md`）

---

## 二、仓库结构地图

| 区域 | 内容 | 状态 |
|------|------|------|
| `docs/current/` | 宪章 / 产品设计 / Agent系统 / 技术架构 / MVP执行计划 | 🟢 成熟、详尽 |
| `docs/specs/` | 数据模型规范、API 规范 | 🟢 存在（实现远未对齐） |
| `docs/guides/` | TESTING / DEPLOYMENT / MONITORING | 🟢 存在 |
| `docs/agents/lin_zhixia/` | soul.md + chat.md + proactive.md（**设计正典**） | ⚠️ 与代码加载版本冲突 |
| `docs/superpowers/specs/` | P0 实施计划（12 周路线图 v1.1） | 🟢 当前路线图 |
| `docs/archive/` | 旧版文档归档 | — |
| `backend/app/` | FastAPI 单体：main/config/api/services/db/models/utils | ⚠️ 可启动骨架，含阻断级 bug |
| `backend/agents/lin_zhixia/soul.md` | **代码实际加载的人格** | 🔴 与正典是两个人 |
| `backend/backend/` | 整个 app 的 Day1 旧副本 **+ 真实 `.env`** | 🔴 异常目录 |
| `scripts/` | cli_chat.py / cli_chat_v2.py 测试客户端 | ⚠️ 见第四节运行时结论 |
| `prototype/` | `wechat.html` 单文件微信 UI 原型（零依赖） | 🟢 静态原型 |
| 根目录 | `AUDIT_REPORT.md`（旧）/ NEXT_STEPS / TEST_SCENARIOS / start.* | — |

---

## 三、文档层审计：成熟，但已与代码脱节

设计文档质量高、内部自洽，关键机制完整且互相支撑：人格四层模型、有限视角/认知地图、思考两步结构（内心活动 vs 外部表达）、悬念遗忘队列、分级模型成本策略。**足以驱动实现。**

主要问题是**文档与实现的漂移**：

1. **LLM 供应商漂移。** 所有设计文档写的是 Anthropic Claude（Sonnet/Haiku 分级）；代码实际走 **Kimi / MiniMax**（`backend/app/config.py:26` 默认 `kimi`），Anthropic 仅留接口桩。这是一次合理的成本替换，但**未回写到任何设计文档**，会误导后续开发与成本估算。
2. **数据模型差距（计划内）。** `docs/specs/09_数据模型规范.md` 定义了 relationships / cognitive_maps / memories / moments 等完整 schema；`backend/app/db/models.py` 只实现了 `conversations / messages / agent_states` 三张表。差距属正常早期状态（P0 计划把这些排到 Week 3-7）。
3. **状态文档自相矛盾。** `backend/QUICKSTART.md` 称"Week 1 Day 1 ✅、等待窗口待做"，而 `backend/README.md`、`backend/FEATURES.md`、`NEXT_STEPS.md`、`.project/CURRENT_TASK.md` 均称"Day 1-2 ✅、等待窗口已完成"。QUICKSTART 已陈旧。

---

## 四、实现层审计：骨架是真的，但端到端跑不通

> **自我修正声明：** 审计初期，`glob backend/**` 被 `venv/` 占满并截断，一度让我误判 `message_queue.py` 等"声称已完成的代码不存在"。改用精确 glob 后证实：`main.py / message_queue.py / message_delivery.py / agent_service.py / llm_provider.py / soul_parser.py / schemas.py / messages.py` **全部真实存在**。"Week 1 代码不存在"系误报，特此更正。

把 `scripts/` 两个客户端对照服务端代码逐路径追踪后，结论是：**当前磁盘代码没有任何一条路径能向客户端返回真正的 Agent 回复。**

### 路径 A：等待窗口模式（cli_chat.py 默认 + cli_chat_v2.py 默认"等待模式"）

- `agent_service.process_message` 在 `enable_waiting_window=True` 时把回调入队后**立即返回** `{"status":"queued","message":"消息已接收，等待处理..."}`；端点据此回包占位文本（`backend/app/api/messages.py:31-37`）。客户端只会打印这句 ack。
- 3 秒后定时器触发回调 `_generate_response(... db ...)`，但回调闭包持有的 `db` 会话**早已被 `get_db` 依赖在请求结束时 commit + close**（`backend/app/db/database.py:10-19`）。此时再用该会话会抛异常。
- 即使会话可用，回调的返回值被 `asyncio.create_task` **丢弃**，且**没有 WebSocket / SSE / 轮询**把真实回复送回客户端。
- **净效果：用户永远只看到"消息已接收，等待处理..."，拿不到真实回复。**

### 路径 B：快速/同步模式（cli_chat_v2.py 输入 `fast`）

- `_generate_response` **始终**把 `chunks` 设为 `List[str]`（`backend/app/services/agent_service.py:117` 与 `:120`，无论是否分条）。
- 但 `MessageResponse.chunks` 要求 `List[MessageChunk]`（带 `chunk_index/total_chunks/is_final` 的对象，`backend/app/models/schemas.py:31`）。
- `MessageResponse(**result)` 触发 Pydantic 校验失败 → 端点 `except` 抛 **HTTP 500** → 客户端报 HTTP 错误。

> ⚠️ 以上为**静态走查结论**（无 API key、未实跑服务）。代码层面置信度很高，但建议补一次真实运行确认。

### 其他代码质量观察

- **`soul_parser.py` 丢弃大半人格。** 只抽取 `identity` 与 `behavior` 两段（`backend/app/utils/soul_parser.py:28-33`），**丢弃了核心驱动、核心恐惧、世界观、聊天风格、禁忌语**。人格丰富度大幅流失。
- **相对路径回退到"客服腔"。** soul 路径写死为相对路径 `agents/{id}/soul.md`（`soul_parser.py:7`）。一旦工作目录不是 `backend/`，加载失败并回退成 `"一个友好的AI助手"`——正是项目明令禁止的客服式人格。
- **成本上限是死配置。** `config.py:28-30` 定义了日/月成本上限，但代码中**全程未引用**。
- **CORS 通配。** `main.py` 使用 `allow_origins=["*"]`（开发期可接受，上线前需收紧）。
- **无任何测试。** `requirements.txt` 装了 pytest，但 `glob test_*.py` 结果为 0。

---

## 五、问题清单（按严重程度）

### 🔴 CRITICAL

**C1. 同名两个人——首个 Agent 人格分裂。**
`docs/agents/lin_zhixia/soul.md` =「**上海**·自由插画师·猫叫**面条**·渴望被理解·怕成为负担」（与设计正典 `02_Agent系统` 完全一致）。
`backend/agents/lin_zhixia/soul.md` =「**杭州**·产品经理·猫叫**豆包**·渴望真实连接·怕被当工具人」。
代码实际加载后者，`TEST_SCENARIOS.md`（场景10「豆包」）也按后者写，但设计正典是前者。**首个 Agent 存在两个互相矛盾的"正典"**，直接违反项目第一原则"Agent 绝不能自相矛盾"。
**建议（待讨论后再动手）：** 二选一定稿，三处（docs / backend / backend/backend）统一为单一来源。

**C2. 对话端到端不通。**
见第四节路径 A / B。等待窗口路径丢失回复，同步路径 500。
**建议：** 统一 `chunks` 类型；为等待窗口补真正的回复投递通道（WebSocket 或先用同步返回）；修复 db 会话生命周期。

**C3. 全部成果未入库。**
`git ls-files backend/` = **0**；全仓仅 **2** 个 commit；`backend/`、`scripts/`、新文档全部 untracked。**Week 1 成果只存在于工作区，随时可能丢失。**
**建议：** 尽快 `git add` + commit 固化（含 `.gitignore` 排除 `venv/`、`.env`、`.db`、`.omc/`）。

### 🟠 HIGH

**H1. `backend/backend/` 重复目录。** 整个 app 的 Day1 旧快照（缺 message_queue/delivery），内含真实 `.env`（可能含实 key）与 `.omc` 会话状态。易被误编辑/误加载，且是密钥卫生隐患。**建议：** 删除整个 `backend/backend/`。
**H2. soul 解析丢弃大半人格 + 相对路径回退通用助手。** 见第四节。
**H3. 旧审计 Top-4 未决就开工。** `AUDIT_REPORT.md`(06-10) 判定**商业模型在任何现实规模都亏损**，并要求"写任何代码前先解决成本模型/定价/状态一致性/冷启动"。这些"做不做级"决策仍悬空。

### 🟡 MEDIUM

- M1. 设计文档 LLM 供应商未回写（Claude vs 实际 Kimi/MiniMax）。
- M2. `config.py` 成本上限字段定义但全程未使用。
- M3. `FEATURES.md` 称 `memories` 表已建，实际 `models.py` 无此表。
- M4. 无任何测试（pytest 已装，0 测试文件）。

### 🟢 LOW

- L1. `datetime.utcnow` 已弃用（Py3.12+）。
- L2. `messages.py:36` 等待分支硬编码 `created_at`。
- L3. `backend/agents/lin_zhixia/` 只有 soul.md，缺 chat.md / proactive.md（docs 版有）。
- L4. 选择 `anthropic` provider 会直接 `raise`（未实现）。
- L5. CORS 通配 `*`（上线前收紧）。

---

## 六、路线图对照

`docs/superpowers/specs/2026-06-12-p0-implementation-plan.md`（v1.1）= 12 周完整 MVP：

```
Week 2  单 Agent 可对话        Week 8  朋友圈 + 主动触达
Week 4  记忆 + 时间感           Week 10 成本/状态一致性加固
Week 6  3 Agent + 认知地图      Week 12 前端 + 软启动（10-20 真实用户）
```

明确砍掉（延后到 Week 13+）：群聊、Agent 间实时通信、悬念队列、成本自动降级、向量检索、原生 App。

**当前实际进度 ≈ Week 1 Day 2**，仍在第一个里程碑（Week 2 "能对话的单 Agent"）之内。

---

## 七、总体结论

- **设计**是项目最强资产：成熟、自洽、有产品观点。
- **代码**是干净的合理骨架，但 3 个阻断级缺陷使核心体验"第一次对话"当前跑不通。
- **工程纪律**是最大即时风险：成果未提交、人格正典不唯一、重复目录混入 `.env`。
- **战略前提**（盈利模型、状态一致性）尚未拍板，却已开始堆代码——存在"在错误地基上加速"的风险。

---

## 八、待讨论的决策点（开放问题）

> 用户已明确"先不急着改，还需继续讨论"。以下为需要拍板的决策，供后续讨论使用：

1. **林知夏定稿（C1）：** 上海·自由插画师·面条 vs 杭州·产品经理·豆包——选哪个？是否需要更彻底地重写以贴合"渴望被理解/怕成为负担"的内核？
2. **对话投递架构（C2）：** 等待窗口的回复用 WebSocket 推送，还是 MVP 先退化为"前端轮询 / 同步返回"？这会决定前端与消息服务的接口形态。
3. **LLM 供应商正典（M1）：** 确认主力是 Kimi/MiniMax 而非 Claude？若是，成本模型、分级策略、Prompt Cache 假设都需重算（旧审计的成本结论基于 Claude 定价）。
4. **战略前提（H3）：** 是否在继续 Week 2-3 编码前，先解决旧审计的盈利/定价/冷启动决策？
5. **soul 加载契约（H2）：** soul.md 用全文注入 system prompt（成本高、人格全）还是结构化解析（省 token、易丢细节）？这影响 `<1000 tokens` 的成本目标。
6. **提交与目录卫生（C3/H1）：** 何时 commit、`.gitignore` 范围、是否删除 `backend/backend/`。

---

## 附录：审计方法与范围

- **已通读：** `docs/current/` 4 篇核心设计、`docs/superpowers/specs/` P0 计划、3 个 soul/skill 文件（含两个 soul 版本对比）、`NEXT_STEPS.md`、`TEST_SCENARIOS.md`、`prototype/README.md`、旧 `AUDIT_REPORT.md`、`docs/README.md`。
- **逐文件走查的后端代码：** `main.py`、`config.py`、`db/database.py`、`db/models.py`、`models/schemas.py`、`services/llm_provider.py`、`services/message_queue.py`、`services/message_delivery.py`、`services/agent_service.py`、`api/messages.py`、`utils/soul_parser.py`、`scripts/cli_chat.py`、`scripts/cli_chat_v2.py`。
- **未深入：** `docs/specs/` 完整 schema/API 规范全文、`docs/guides/` 三篇、`docs/archive/`、`prototype/*.html` 源码——已确认存在并定位其与实现的关系，但未逐行读。
- **未执行：** 未实跑后端（无 API key），路径 A/B 的失败结论为静态走查推断，建议补一次真实运行确认。
- **未改动：** 全程只读，未修改任何代码、配置或文档（本报告除外）。
