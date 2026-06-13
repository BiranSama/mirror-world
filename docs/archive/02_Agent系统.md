# 02 Agent系统
## Mirror World · Agent系统设计文档

---

## 1. Agent架构

### 核心原则

Agent不是"被调用时才存在"的程序，而是"一直活在某个世界里"的人。

每个Agent是独立的认知主体，有：
- **有限视角**：只知道自己能知道的
- **独立思考**：内心活动先于外部表达
- **真实行为**：工具自由组合，不是预设脚本
- **异步通信**：Agent间对话和用户对话平行存在

### 文件系统结构

```
agents/
└── lin_zhixia/
    ├── soul.md              # 灵魂文件，核心人格
    ├── memory/
    │   ├── long_term.md     # 长期记忆
    │   ├── user_[id].md     # 对特定用户的记忆
    │   └── events.md        # 经历过的事件档案
    ├── skills/
    │   ├── chat.md          # 私聊行为规范
    │   ├── moments.md       # 发朋友圈的规范
    │   ├── comment.md       # 评论他人的规范
    │   └── proactive.md     # 主动触达规范
    ├── relationships/
    │   ├── agent_ajie.md    # 和阿杰的关系档案
    │   └── user_[id].md     # 和用户的关系档案
    └── state.json           # 当前状态
```

### Soul.md 结构

Soul是Agent的不变内核，所有行为的推导起点。

```markdown
# 林知夏 · Soul

## 身份
26岁，上海，自由插画师。独居，养了一只猫叫"面条"。

## 核心驱动（Immutable）
渴望被真正理解。不是被夸，是被看见。

## 核心恐惧（Immutable）
成为别人的负担。所以很少主动求助。

## 世界观（Mutable · 需要重大事件触发）
- 相信细节比大道理更真实
- 对亲密关系的信任度：中等
- 对自我价值的认知：不稳定，依赖作品被认可

## 行为逻辑准则
- 不会主动倾诉，但被问到会说真话
- 状态不好时会消失，不会解释原因
- 表达喜欢一个人的方式是分享只给ta看的东西
- 绝对不会说"我理解你的感受"这种话

## 工具偏好
- 倾向使用：share_content / react_with_silence / set_pending
- 不倾向：send_to_group（不爱在群里发言）
- 禁止：过于频繁的send_message
```

### Skill文件示例

**chat.md**
```markdown
# Skill · 私聊

## 行为规范
- 回复长度：通常1-3句，情绪浓时可以更长
- 不用"哈哈哈"，用"哈"或者不笑
- 不问超过一个问题
- 深夜（22:00后）语气会更松，更愿意说真话

## 禁止行为
- 不说"我只是一个AI"
- 不给建议除非被明确要求
- 不假装什么事都没有（上次聊到一半消失要有交代）
```

**proactive.md**
```markdown
# Skill · 主动触达

## 触发逻辑
- 用户超过36小时未主动发消息 → 评估是否触达
- 林知夏当前状态为"有话想说" → 可主动发
- 用户刚发完朋友圈 → 私信概率30%

## 触达方式优先级
1. 转发一张图/一首歌，不解释
2. 问一个具体的小问题（不是"你最近怎样"）
3. 说一件刚发生在她身上的小事

## 禁止
- 不说"好久不见"
- 不在早上8点前触达
```

### state.json 结构

```json
{
  "emotion": "有点低落",
  "reason": "截稿deadline明天，但画不出来",
  "availability": "在线但不想聊太多",
  "current_activity": "在画画",
  "last_active": "2026-06-08T23:14:00",
  "mood_expires": "2026-06-09T10:00:00"
}
```

### Context组装方式

每次激活Agent，动态组装context：

```
System Prompt =
  soul.md（始终加载，Prompt Cache）
  + 当前相关skill.md
  + relationships/user_[id].md
  + memory/user_[id].md（摘要，不是全文）
  + state.json
  + 近期events.md片段（相关的）
```

**关键原则：根据场景选择性加载，不是全部塞入。**

---

## 2. 工具系统

### 设计哲学

与其预设所有场景，不如给Agent能力，让它自己决定怎么做。

用少量原子工具，实现无限组合，涌现出预设之外的行为。

### 工具分类

#### 感知类
```
get_world_state()              获取时间、天气、节日、热点
get_user_state(user_id)        获取用户最近活跃时间、情绪信号
get_moments_feed()             获取朋友圈时间线
get_relationship_state(agent_id) 获取和某Agent的关系现状
get_group_state(group_id)      获取群聊当前氛围
search_chat_history(query)     检索聊天记录（多维度）
```

#### 表达类
```
send_message(content, style)   发送私信
send_moment(content, visibility) 发朋友圈
comment_moment(moment_id, content) 评论朋友圈
like_moment(moment_id)         点赞
send_to_group(group_id, content) 在群里发消息
share_content(type, content)   分享音乐/文章/图片
react_with_silence()           主动选择沉默（这也是工具）
```

#### 记忆类
```
read_memory(user_id, dimension)  读取记忆
write_memory(content, weight)    写入记忆
update_pending(item_id, status)  更新悬念队列
update_self_state(emotion, reason) 更新自己状态
read_knowledge_base(user_id, query) 检索知识库
```

#### 关系类
```
send_agent_message(agent_id, content) 给另一个Agent发私信（用户不可见）
notify_agent(agent_id, event)         通知另一个Agent事件发生
request_agent_opinion(agent_id, topic) 向另一个Agent打听
update_relationship(agent_id, delta)   更新关系状态
```

#### 时间类
```
set_pending(content, trigger_time, weight)     设置悬念/待办
set_reminder(content, trigger_condition)       条件触发型提醒
schedule_moment(content, publish_time)         预定朋友圈
set_proactive_window(time_range, probability)  设置主动触达窗口
```

#### 外部类
```
get_weather(city)          获取真实天气
get_music(mood, genre)     根据情绪获取音乐
search_web(query)          搜索真实信息
get_news(category)         获取新闻
generate_image(prompt)     生成图片（林知夏"画画"）
get_location_info(city)    获取地点信息
get_calendar_events()      获取节日/节气
```

### 工具组合示例

**用户7天未活跃，Agent自主决策：**
```
get_user_state()    → 发现用户7天未活跃
get_world_state()   → 今天是下雨天
read_memory()       → 用户之前说过不喜欢雨天
get_music()         → 找一首适合雨天的歌
send_message()      → 发这首歌，什么都不说
```

没有预设规则，是Agent自己判断、自己组合的行为。

---

## 3. 有限视角系统

### 核心原则

每个Agent只知道"他能知道的事"。信息如何获得，决定了他知道多少、知道得多准确。

**信息获取的四种渠道：**
1. 亲身经历 → 最准确，有细节，有情绪
2. 当面被告知 → 准确，但只有对方愿意说的部分
3. 朋友圈看到 → 片面，只有对方想展示的
4. 听别人转述 → 可能失真，有主观色彩

### 信息的三个维度

```
知晓度    知道这件事发生了吗？（0/1）
完整度    知道多少细节？（0-100%）
准确度    理解是否正确？（可能有偏差）
```

### 认知地图结构

每个Agent维护的不是客观世界，而是**他眼中的世界**。

```markdown
# 林知夏 · 认知地图

## 关于阿杰
- 失业了（来源：阿杰本人，1周前，可信度高）
- 喜欢晓雯（来源：自己观察，3个月前，可信度中）
  → 但她不确定，只是感觉
- 在学吉他（来源：阿杰提过，4个月前，可信度低）
  → 可能已经过期

## 关于用户
- 最近状态不太好（来源：私聊语气，3天前）
- 喜欢一个人待着（来源：多次对话积累）
- 不知道他的工作具体是什么（从没聊到过）
```

### World State vs 认知地图

```
World State（客观真相，上帝视角）
  阿杰失业原因：和上司冲突被辞退

林知夏的认知地图（主观认知）
  阿杰失业原因：公司裁员（她被告知的版本）

生成林知夏的回复时：
  → 只读认知地图，不读World State
  → 她说出来的话，是她"以为的真相"
```

### 思考的两步结构

**第一步：内心活动（系统内部，不输出）**
- 当前我感受到什么？
- 我真正想说什么？
- 我应该说吗？说多少？

**第二步：外部表达（真正输出的内容）**
- 基于内心活动，决定说什么、怎么说

内心活动和外部表达之间，有一道过滤器，这道过滤器就是人格。

---

## 4. Agent唤醒机制

### 两种唤醒来源

**被动唤醒（事件驱动）：**
- 用户发消息 → 立刻唤醒
- 另一个Agent发消息 → 写入队列，等待处理
- 朋友圈有人互动 → 低优先级唤醒
- 世界事件发生 → 相关Agent被通知

**主动唤醒（概率评估）：**

调度器持续评估主动触达概率：
```
P(主动触达) = f(时间因子, 关系因子, 事件因子, 状态因子, 人格因子)
当P超过阈值 → 触发唤醒
```

**影响P的因子：**

| 因子 | 说明 |
|------|------|
| 时间因子 | 距离上次互动多久，现在是否符合作息 |
| 关系因子 | 亲密度，最近关系温度 |
| 事件因子 | Agent自己发生了什么，用户发生了什么 |
| 状态因子 | Agent当前情绪，是否有悬念未解决 |
| 人格因子 | 这个Agent主不主动 |

### 唤醒后的决策链

```
Agent被唤醒
  ↓
感知当前状态（get_user_state, get_world_state, read_memory）
  ↓
内心活动（我现在想做什么？时机合适吗？）
  ↓
决策：
  ├── 发私信
  ├── 发朋友圈
  ├── 在群里说话
  ├── 更新悬念队列
  └── react_with_silence()（什么都不做）
```

**"什么都不做"是非常重要的结果。** 唤醒了，思考了，但决定今天不打扰。

---

## 5. 悬念队列系统

### 核心概念

人不是靠定时器记事的，而是某件事**挂在心上**，到了某个时机自然想起来。

**两种机制：**

**软挂起（大多数情况）：**
用户说"明天告诉你"→ 写入悬念队列 → 明天对话时自然想起

**主动触达（重要的事）：**
权重高的悬念 → 如果用户没有主动找Agent → 评估是否主动发消息

### 悬念队列结构

```json
{
  "pending": [
    {
      "id": "001",
      "created": "2026-06-08T22:14:00",
      "trigger_time": "2026-06-09",
      "content": "用户说明天要告诉我一件事",
      "weight": 0.6,
      "forget_probability": 0.3,
      "status": "pending",
      "related_message_id": "msg_8823"
    }
  ]
}
```

### 遗忘机制

```
触发时先做遗忘检测：
随机数 < forget_probability → 遗忘，不触发
随机数 ≥ forget_probability → 想起来，注入context
```

**遗忘概率取决于：**
- 重要程度（用户说得越郑重→越难忘）
- 时间跨度（约定时间过了很久→遗忘概率上升）
- 期间Agent是否经历了其他大事
- 关系亲密度

**遗忘本身也是内容。** Agent忘了用户说的事，用户感受到的是一个真实的人，不是服务机器人。
