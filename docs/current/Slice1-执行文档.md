# Slice 1 执行文档 — 单角色可信度内核

> **本文件是自包含的执行规格 / 提示词。** 可直接作为一个**全新编码会话**的输入；不依赖任何对话历史。
> **设计背景（仅在需要 why 时查阅）：** [`框架愿景与引擎架构.md`](框架愿景与引擎架构.md)
> **现状与待修 bug：** [`../../AUDIT_REPORT_2026-06-20.md`](../../AUDIT_REPORT_2026-06-20.md) ｜ **先行参考：** [`../archive/prior-art-reference.md`](../archive/prior-art-reference.md)

---

## 0. 给执行者的话

你是本项目的工程实现者。请实现下述 **Slice 1**。规则：

1. 这是一个**开源框架**，不是产品。**唯一目标是可信度（角色像真人）**，成本不计。
2. 严格遵守 §2 范围与 §7 禁止事项。**不要扩大范围。**
3. **TDD**：每个引擎模块先写测试再实现。
4. 按 §6 分阶段推进，每阶段达到"完成定义"才进入下一阶段。
5. 涉及**人格内容**的最终拍板权归人类（见 §1 的 BLOCKER）；你不得自创人设。

---

## 1. 目标

实现一个引擎，使**单个角色**在 1:1 私聊中**尽可能无法与真人区分**：有记忆、有内心活动、会沉默、有真实的打字/回复节奏、人格前后一致。

> **已收口（2026-07-08）：** 审计 C1 提到的 `backend/agents/lin_zhixia/` 分歧副本当前已不存在。运行时正典为 **`backend/content/characters/lin_zhixia/`**，设计正典为 **`docs/agents/lin_zhixia/`**；其中 `soul.md` 内容已对齐。角色文件是 **content**，全文保真，引擎不得改写其语义。

---

## 2. 范围

**In（本切片必须做）**
- 引擎 runtime loop（单角色）
- Persona Loader：**全量** soul 注入（修复旧 parser 只取两段的问题）
- Memory：episodic stream + 三因子检索 + reflection + 可信遗忘
- 两步思考（内心独白 → 外部动作）
- **沉默为一等动作**（含"已读不回 / 延迟回"）
- 时序质感：打字指示 <1s、分条投放、节奏延迟
- Transport：REST + WebSocket 事件流；CLI 或最小前端可聊
- Provider 抽象（reference 用最强可用模型，env 配置）
- Eval Harness v0（red-team + judge + rubric，建立可测流程并跑出基线）

**退化保留（接口先在，单对象实现）**
- World Event Log（append-only，先只记录"与用户"的事件）
- Cognitive Map / 有限视角（先只维护"对用户"的认知）

**Out（本切片不做）**
- 多角色、agent 间通信、八卦/信息差、朋友圈、群聊、跨角色主动触达、向量库（可后插）、原生 App、云部署

---

## 3. 技术约束

- **Python 3.11 + FastAPI + SQLAlchemy(async) + SQLite**（沿用现有栈，模块化重组）。
- **Provider 抽象**保留（现有 `LLMProvider` 方向）；reference 实现读 env 选择模型，**默认接最强可用模型**；Kimi/MiniMax 作为可选 provider 保留。
- soul/记忆以 **Markdown + DB** 共存（人读可审 + 机器可检索）。
- **Engine（通用）与 Content（角色数据）严格分离**——引擎里不得出现任何具体人名/人设常量。

---

## 4. 目标目录结构（重组现有 `backend/`）

```
backend/
  engine/                 # 通用框架，无任何具体角色
    runtime/loop.py       # 4.6 心跳循环
    capabilities/registry.py  # 4.7 工具注册 + 内置原子工具
    memory/stream.py retrieval.py reflection.py  # 4.3
    world/event_log.py    # 4.5 退化版
    perspective/cognitive_map.py  # 4.5 退化版
    persona/loader.py schema.py   # 4.2 全量加载
    providers/base.py <impl>.py   # 4.1
    transport/ws.py rest.py       # 4.10
    prompts/inner_monologue.py    # 4.8 两步思考模板
    delivery/timing.py            # 4.9 时序质感
    safety/policy.py              # §7 可插拔安全钩子（预留）
  content/                # 可替换内容（example）
    characters/lin_zhixia/{soul.md, skills/*.md, relationships/*.md}
    world/seed.*
  eval/                   # 4.11 评测台
    redteam.py judge.py rubric.md scenarios/
  app.py                  # 组装 + 启动
  tests/
```

---

## 5. 引擎模块与接口契约（草图，定形不定实现）

### 5.1 Provider 抽象
```python
class LLMProvider(ABC):
    async def complete(self, messages: list[Msg], *, max_tokens=600, temperature=0.8,
                       stop=None) -> str: ...
# 工厂按 env（PROVIDER + MODEL + KEY）构造；reference 默认最强模型。
```

### 5.2 Persona Loader（修复 C1/H2）
```python
@dataclass(frozen=True)
class Soul:
    name: str; identity: str; core_drive: str; core_fear: str
    worldview: str; behavioral_logic: str; chat_style: str
    tool_preferences: str; forbiddens: list[str]; raw: str
def load_character(char_id: str, root: Path) -> Character  # soul + skills + relationships
```
- **全量注入** system prompt（不得只取 identity/behavior）。用**绝对路径**（修复旧相对路径回退"友好AI助手"的 bug）。

### 5.3 Memory Subsystem
```python
@dataclass
class MemoryItem:
    id; ts; kind: Literal["episodic","reflection"]; subject: str
    content: str; importance: float; embedding: list|None
def retrieve(query, now) -> list[MemoryItem]   # score = w1*recency + w2*importance + w3*relevance
def reflect()        # 周期性把近期记忆抽象成 reflection 写回
def maybe_forget(item, now) -> bool  # 低权重×时间衰减 → 概率性想不起（遗忘是内容）
```

### 5.4 World Event Log（退化版，接口先在）
```python
def append(event: Event) -> EventId   # append-only，唯一真相源
def since(cursor) -> list[Event]
# 单角色阶段只记录"用户↔林知夏"事件；接口为多角色预留。
```

### 5.5 Cognitive Map（退化版）
```python
@dataclass
class Belief: fact: str; source: str; confidence: float; learned_at: ts
def get_beliefs(about: str) -> list[Belief]  # 角色只读自己的认知，不读上帝视角
```

### 5.6 Agent Runtime Loop
```
on_trigger(event):
  ctx   = assemble(soul[全量], skill, relationship(user), retrieve(memory), state, world.since, pending)
  inner = llm.inner_monologue(ctx)            # 私有，永不输出
  acts  = llm.decide_actions(ctx, inner, tools)   # 0..N 个工具调用，含 stay_silent
  for a in acts: effect = registry.run(a); world.append(effect)
  update_state(); schedule_async(memory.write); plan_next_wake()
```

### 5.7 Capability / Tool Registry
```python
register(Tool(name, schema, effect_fn, visibility))
# 内置原子工具：send_message / share_content / recall / observe /
#                update_belief / set_pending / stay_silent(reason)
```
- **禁止语义工具**（如 `comfort_user`）。`stay_silent` 是显式、被鼓励的选项。

### 5.8 两步思考 prompt
- 内心独白模板提问："我此刻感受到什么？我真正想说什么？**我该不该现在行动？**"——把沉默设为默认，行动为例外。

### 5.9 时序质感 + 投递（修复 C2）
- `split_message`、`calc_delay`、打字指示。
- **修复审计 C2**：统一 `chunks` 类型（schema 与服务一致）；等待窗口路径必须能把**真实回复**投递回客户端（用 WebSocket 推送，不要靠请求内闭包持有已关闭的 db 会话）；同步路径不得 500。

### 5.10 Transport
- REST 触发 + **WebSocket 事件流**（typing / chunk / read / silence 事件）。客户端只渲染，**agent 不在客户端运行**。

### 5.11 Eval Harness v0（护城河）
- `redteam`：脚本化逼出戏（追问"你是不是AI"、制造长程矛盾、情绪极端输入）。
- `judge` + `rubric.md`：人格一致性 / 记忆连贯 / 时序真实 / 有限视角是否被违反 / AI味 / 盲测可辨识率。
- v0 目标：**跑通流程并产出基线数字**，不强求达标。

---

## 6. 实施阶段（小步、可测）

- **Phase A — 重组 + 地基：** 目录重组；删除 `backend/backend/`；Provider 抽象；Persona Loader（全量、绝对路径）；确认单一林知夏正典。✅完成定义：能加载完整 soul 并组出 system prompt，单测通过。
- **Phase B — 打通端到端对话：** runtime loop + 两步思考 + 工具注册；**修复 C2**（chunks/db/等待窗口）。✅一条用户消息 → 收到真实角色回复（同步与等待窗口两条路径都不报错、都能投递）。
- **Phase C — 记忆：** stream + 三因子检索 + reflection + 遗忘。✅3 天记忆连续性测试通过（Day1 告知 → Day3 自发想起）。
- **Phase D — 时序质感与沉默：** 打字/分条/延迟 + WebSocket 投递 + 已读不回/延迟回。✅节奏自然；沉默是被建模的决定而非报错；最小前端/CLI 可体验。
- **Phase E — 评测台 v0：** red-team + judge + rubric，跑出基线。✅产出首份可信度评分报告。

---

## 7. 禁止事项（硬约束）

- ❌ 不做多角色 / 朋友圈 / 群 / 跨角色（范围外）。
- ❌ 不写语义工具（`comfort_user` 之类）——只给原子工具。
- ❌ 引擎里不得硬编码任何具体人名/人设。
- ❌ 角色**人格红线**（来自 soul/skill，违反即失败）：不暴露 AI 身份、不说"作为AI/我没有情感"、不客服腔、不过度热情（"太棒了！"）、不说教（"你应该…"）、不主动说"我随时在"。
- ❌ soul 不许只解析两段——**必须全量注入**。
- ❌ 不把 agent 跑在客户端；手机/桌面只是瘦客户端。
- ❌ 不为省成本牺牲可信度。
- ⚠️ **安全断点（预留，不焊死）：** 自伤/危机/未成年人等情形，做成**可插拔策略钩子**（`engine/safety/policy.py`），由部署者决定是否跳出角色或升级——**不要把"永不承认是AI"硬编码进内核**。

---

## 8. 验收（量化）

- 端到端：用户消息 → 真实回复；同步路径无 500；等待窗口路径能投递真实回复（非占位 ack）。
- 30 分钟连续对话不崩人格；红队逼出戏不暴露 AI 身份。
- 3 天记忆连续性测试通过。
- 关键引擎模块有单测；`pytest` 绿。
- 一键启动 + CLI/最小前端可聊。
- 评测台产出基线可辨识率数字（建立可测性，本切片不设达标线）。

---

## 9. 现有代码处置

- **保留：** `LLMProvider` 抽象、消息时序思路、`prototype/wechat.html`（可作 renderer 起点）。
- **重组：** 现有 `backend/app/*` → `engine/` + `content/`。
- **修复：** 审计列出的阻断 bug（C2 chunks/db/等待窗口、H2 soul parser、C1 人格分裂）。
- **删除：** `backend/backend/` 重复目录（含其中的 `.env`，注意先核查无用后再删）。
- **入库：** 全部成果尽快 `git commit`（审计 C3：当前全未提交）；`.gitignore` 排除 `venv/ .env *.db .omc/`。

---

## 10. 启动检查单

- Python 3.11；`pip install -r backend/requirements.txt`。
- 配置 `.env`：`PROVIDER=` / `MODEL=` / `*_API_KEY=`（reference 用最强可用模型）。
- `uvicorn app:app --reload` 起服务；CLI 或最小前端连 WebSocket 开聊。
- 先跑 `pytest`，再跑 `eval/` 出基线。
