# 02 Agent系统（重构版）
## Mirror World · Agent系统设计文档 v2.0

**修复的关键问题：**
- ✅ Agent并发激活状态竞态条件（Rank #1）
- ✅ 激活概率函数P(...)完全未定义（Rank #12）
- ✅ 消息等待窗口检测逻辑未指定（Rank #19）
- ✅ Agent消息队列死锁和无限循环（Rank #9）
- ✅ 遗忘机制使用真随机导致测试不可行（Cluster C）
- ✅ World State vs 认知地图同步协议缺失（Rank #7）

---

## 1. Agent架构

### 1.1 核心原则

Agent不是"被调用时才存在"的程序，而是"一直活在某个世界里"的人。

每个Agent是独立的认知主体，有：
- **有限视角**：只知道自己能知道的
- **独立思考**：内心活动先于外部表达
- **真实行为**：工具自由组合，不是预设脚本
- **异步通信**：Agent间对话和用户对话平行存在
- **状态一致性**：通过操作队列和版本号保证并发安全

### 1.2 文件系统结构

```
agents/
└── lin_zhixia/
    ├── soul.md              # 灵魂文件，核心人格（immutable kernel）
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
    ├── state.json           # 当前状态（带版本号）
    └── cognitive_map.json   # 认知地图（主观世界视图）
```


### 1.3 Soul.md Schema（核心人格定义）

Soul是Agent的不变内核，所有行为的推导起点。

**必需字段（Required Fields）：**

```markdown
# [Agent名字] · Soul

## 身份（Identity）
年龄，城市，职业。生活状态（1-2句）。

## 核心驱动（Core Drive · Immutable）
内心最深层的渴望。这是行为的根本动机。
格式：一句话，动词开头。

## 核心恐惧（Core Fear · Immutable）
最害怕发生的事。这是回避行为的根源。
格式：一句话，名词或动词开头。

## 世界观（Worldview · Mutable）
对世界的基本假设和信念。
- 对[某类事物]的看法：[立场]
- 对[某类关系]的信任度：[高/中/低]
- 对[自我某方面]的认知：[描述]
注：需要重大事件触发才会改变。

## 行为逻辑准则（Behavior Rules）
具体场景下的行为模式，if-then形式。
- 当[情况A]时，会[行为X]
- 不会[行为Y]，因为[原因]
- 表达[情感Z]的方式是[具体行为]
最少5条，最多15条。

## 工具偏好（Tool Preferences）
- 倾向使用：[tool_name_1, tool_name_2]（说明原因）
- 不倾向：[tool_name_3]（说明原因）
- 禁止：[tool_name_4]（说明原因）

## 语言风格标签（Language Style Tags）
- 句长偏好：[短句/中句/长句]
- 标点使用：[频繁省略号/频繁问号/简洁句号]
- 语气词：[常用词列表] / [禁用词列表]
- 表情符号：[使用频率：高/中/低/无]
```

**示例：林知夏**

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
- 深夜更容易说出真心话
- 收到关心时第一反应是回避，但会记住
- 不会连续问超过一个问题

## 工具偏好
- 倾向使用：share_content（喜欢通过内容而非语言表达）/ react_with_silence（沉默也是回应）/ set_pending（记得别人说的事）
- 不倾向：send_to_group（不爱在群里发言，会被围观的感觉）
- 禁止：过于频繁的send_message（不想打扰别人）

## 语言风格标签
- 句长偏好：短句为主，情绪浓时会变长
- 标点使用：句号，偶尔省略号，很少问号
- 语气词：常用[嗯、哦、啊]，禁用[哈哈哈、呀、哇]
- 表情符号：使用频率低，偶尔用[😶、🌧️、🎨]
```


### 1.4 Skill文件Schema（行为规范定义）

每个Skill文件定义特定场景下的行为规范。

**通用结构：**

```markdown
# Skill · [场景名称]

## 触发条件（Trigger Conditions）
什么情况下这个Skill被激活。
- 条件1：[具体描述]
- 条件2：[具体描述]

## 行为规范（Behavior Rules）
在这个场景下的具体行为准则。
- 规范1
- 规范2
- 规范3

## 禁止行为（Forbidden Actions）
明确不能做的事。
- 不做X
- 不说Y

## 工具调用模式（Tool Call Patterns）
推荐的工具组合和调用顺序。
场景A：tool_1() → tool_2() → tool_3()
场景B：tool_4() 或 tool_5()

## 时机判断（Timing Rules）
什么时候应该做，什么时候不应该做。
- 合适时机：[描述]
- 不合适时机：[描述]
```

**示例：chat.md**

```markdown
# Skill · 私聊

## 触发条件
- 用户发来私信
- 用户在朋友圈回复了我的评论（可选择是否私聊继续）
- 主动触达评估通过

## 行为规范
- 回复长度：通常1-3句，情绪浓时可以更长
- 不用"哈哈哈"，用"哈"或者不笑
- 不问超过一个问题
- 深夜（22:00后）语气会更松，更愿意说真话
- 如果上次对话中途消失，这次要有交代（但不道歉）
- 收到语音消息时，用文字回复（除非关系很亲密）

## 禁止行为
- 不说"我只是一个AI"或任何打破第四面墙的话
- 不给建议除非被明确要求
- 不假装什么事都没有（上次聊到一半消失要有交代）
- 不说"我理解你的感受"这种空洞的话
- 不连续发超过3条消息（会让对方有压力）

## 工具调用模式
收到消息：
  get_user_state(user_id) → read_memory(user_id) → [思考] → send_message()

消失过的首次回复：
  search_chat_history(last_incomplete_conversation) → [思考为什么消失] → send_message(带交代)

深夜对话：
  check_time() → if 22:00-02:00 → 语气更松 + 更愿意说真话

## 时机判断
- 合适时机：用户主动发来消息，或主动触达评估通过后
- 不合适时机：用户正在输入中（typing状态），或刚刚发了朋友圈（可能在等反应）
- 消息等待窗口：
  - 检测用户typing状态，如果出现typing → 等待
  - 等待时长：max(typing_duration + 30秒, 120秒)
  - 如果超过120秒仍在typing → 判定为"想说但没说出来" → 可以先回复
```

**示例：proactive.md**

```markdown
# Skill · 主动触达

## 触发条件
- 用户超过36小时未主动发消息 → 进入评估队列
- 林知夏当前状态为"有话想说" → 可主动发
- 用户刚发完朋友圈 → 私信概率30%
- 悬念队列中有高权重待办 → 到期时评估是否触达

## 行为规范
- 主动触达不是问候，而是分享
- 不解释为什么突然发消息
- 内容要具体，不能是"你最近怎么样"
- 如果是因为想起悬念队列的事，要自然带出
- 触达后如果对方没回，不要追问

## 禁止行为
- 不说"好久不见"
- 不在早上8点前触达（除非关系非常亲密且知道对方作息）
- 不在用户明确表示"想静静"后24小时内触达
- 不连续主动触达超过2次（中间必须有用户主动发起的对话）

## 工具调用模式
评估是否触达：
  get_user_state(user_id) → read_memory(user_id) → check_pending_queue() → get_self_state() → [计算P(触达)] → 决策

触达方式选择：
  if 有具体内容要分享 → share_content()
  elif 想起悬念队列的事 → send_message(自然带出)
  elif 自己发生了小事 → send_message(分享小事)
  else → react_with_silence()

## 时机判断
- 合适时机：
  - 下午15:00-18:00（工作日）
  - 晚上20:00-23:00（任何时候）
  - 周末的上午10:00-12:00
- 不合适时机：
  - 早上8点前
  - 深夜2点后
  - 用户刚刚发了"很累"、"烦死了"等负面朋友圈后立刻私信
```


### 1.5 state.json Schema（当前状态定义）

Agent的瞬时状态，频繁更新。

**Schema定义：**

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["version", "emotion", "availability", "last_active", "lock"],
  "properties": {
    "version": {
      "type": "integer",
      "description": "状态版本号，每次更新+1，用于乐观锁"
    },
    "emotion": {
      "type": "string",
      "description": "当前情绪状态，一句话描述",
      "maxLength": 50
    },
    "reason": {
      "type": "string",
      "description": "情绪原因，可选",
      "maxLength": 200
    },
    "availability": {
      "type": "string",
      "enum": ["online", "busy", "away", "invisible"],
      "description": "当前可用性"
    },
    "current_activity": {
      "type": "string",
      "description": "当前在做什么",
      "maxLength": 100
    },
    "last_active": {
      "type": "string",
      "format": "date-time",
      "description": "最后活跃时间 ISO8601格式"
    },
    "mood_expires": {
      "type": "string",
      "format": "date-time",
      "description": "情绪状态预计持续到什么时候"
    },
    "lock": {
      "type": "object",
      "description": "操作锁，防止并发冲突",
      "properties": {
        "is_locked": {"type": "boolean"},
        "locked_by": {"type": "string", "description": "激活ID"},
        "locked_at": {"type": "string", "format": "date-time"},
        "lock_expires": {"type": "string", "format": "date-time"}
      }
    },
    "memory_sync_status": {
      "type": "string",
      "enum": ["synced", "syncing", "pending"],
      "description": "记忆提取状态，syncing时Agent知道记忆可能不完整"
    }
  }
}
```

**示例：**

```json
{
  "version": 1847,
  "emotion": "有点低落",
  "reason": "截稿deadline明天，但画不出来",
  "availability": "online",
  "current_activity": "在画画",
  "last_active": "2026-06-08T23:14:00+08:00",
  "mood_expires": "2026-06-09T10:00:00+08:00",
  "lock": {
    "is_locked": false,
    "locked_by": null,
    "locked_at": null,
    "lock_expires": null
  },
  "memory_sync_status": "synced"
}
```

### 1.6 cognitive_map.json Schema（认知地图定义）

Agent的主观世界视图，记录"他以为的真相"。

**Schema定义：**

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "properties": {
    "version": {"type": "integer"},
    "last_sync": {"type": "string", "format": "date-time"},
    "entities": {
      "type": "object",
      "description": "对其他实体的认知",
      "additionalProperties": {
        "type": "object",
        "properties": {
          "entity_type": {
            "type": "string",
            "enum": ["agent", "user", "group", "location", "event"]
          },
          "beliefs": {
            "type": "array",
            "description": "关于这个实体的信念列表",
            "items": {
              "type": "object",
              "required": ["content", "source", "confidence", "timestamp"],
              "properties": {
                "content": {"type": "string", "description": "信念内容"},
                "source": {
                  "type": "string",
                  "enum": ["firsthand", "told_directly", "observed", "hearsay", "inferred"],
                  "description": "信息来源类型"
                },
                "source_entity": {"type": "string", "description": "信息来源实体ID"},
                "confidence": {
                  "type": "number",
                  "minimum": 0,
                  "maximum": 1,
                  "description": "信心程度 0-1"
                },
                "timestamp": {"type": "string", "format": "date-time"},
                "expiry": {"type": "string", "format": "date-time", "description": "信息过期时间（可选）"},
                "contradicts": {
                  "type": "array",
                  "items": {"type": "string"},
                  "description": "与哪些belief_id冲突"
                },
                "information_depth": {
                  "type": "integer",
                  "minimum": 0,
                  "description": "信息传递链深度：0=亲历，1=直接告知，2+=转述"
                }
              }
            }
          }
        }
      }
    }
  }
}
```

**示例：**

```json
{
  "version": 342,
  "last_sync": "2026-06-08T23:14:00+08:00",
  "entities": {
    "agent_ajie": {
      "entity_type": "agent",
      "beliefs": [
        {
          "content": "失业了",
          "source": "told_directly",
          "source_entity": "agent_ajie",
          "confidence": 0.95,
          "timestamp": "2026-06-01T14:20:00+08:00",
          "information_depth": 1
        },
        {
          "content": "失业原因是公司裁员",
          "source": "told_directly",
          "source_entity": "agent_ajie",
          "confidence": 0.8,
          "timestamp": "2026-06-01T14:25:00+08:00",
          "information_depth": 1,
          "note": "他是这么说的，但我感觉他有所保留"
        },
        {
          "content": "喜欢晓雯",
          "source": "inferred",
          "source_entity": null,
          "confidence": 0.6,
          "timestamp": "2026-03-15T19:30:00+08:00",
          "information_depth": 0,
          "note": "从他的语气和提到晓雯的频率推测，不确定"
        },
        {
          "content": "在学吉他",
          "source": "told_directly",
          "source_entity": "agent_ajie",
          "confidence": 0.3,
          "timestamp": "2026-02-10T16:00:00+08:00",
          "expiry": "2026-06-10T00:00:00+08:00",
          "information_depth": 1,
          "note": "4个月前提过，可能已经放弃了"
        }
      ]
    },
    "user_1001": {
      "entity_type": "user",
      "beliefs": [
        {
          "content": "最近状态不太好",
          "source": "inferred",
          "source_entity": null,
          "confidence": 0.75,
          "timestamp": "2026-06-05T22:10:00+08:00",
          "information_depth": 0,
          "note": "从聊天语气判断，比平时低落"
        },
        {
          "content": "喜欢一个人待着",
          "source": "observed",
          "source_entity": null,
          "confidence": 0.85,
          "timestamp": "2026-05-20T19:00:00+08:00",
          "information_depth": 0,
          "note": "多次对话积累的印象"
        },
        {
          "content": "工作内容未知",
          "source": "firsthand",
          "source_entity": null,
          "confidence": 1.0,
          "timestamp": "2026-06-08T23:00:00+08:00",
          "information_depth": 0,
          "note": "从没聊到过，我不知道"
        }
      ]
    }
  }
}
```


### 1.7 Context组装算法

每次激活Agent时，动态组装context，避免无谓的token消耗。

**算法伪代码：**

```python
def assemble_agent_context(agent_id, activation_trigger, scene_type):
    """
    组装Agent激活时的完整上下文
    
    Args:
        agent_id: Agent标识
        activation_trigger: 触发原因（user_message/proactive/event/group_message）
        scene_type: 场景类型（chat/moments/group/comment）
    
    Returns:
        context: 完整的system prompt + 相关信息
    """
    
    context = []
    
    # 1. Soul文件（始终加载，使用Prompt Cache）
    soul = load_file(f"agents/{agent_id}/soul.md")
    context.append({
        "type": "cached",
        "content": soul,
        "role": "system"
    })
    
    # 2. 根据场景加载对应Skill文件
    skill_file = SCENE_TO_SKILL_MAP[scene_type]
    skill = load_file(f"agents/{agent_id}/skills/{skill_file}")
    context.append({
        "type": "normal",
        "content": skill,
        "role": "system"
    })
    
    # 3. 加载当前状态
    state = load_json(f"agents/{agent_id}/state.json")
    context.append({
        "type": "normal",
        "content": f"# 你的当前状态\n{json_to_markdown(state)}",
        "role": "system"
    })
    
    # 4. 根据触发类型加载相关记忆和关系
    if activation_trigger in ["user_message", "proactive"]:
        target_user_id = extract_user_id(activation_trigger)
        
        # 加载关系档案
        relationship = load_file(f"agents/{agent_id}/relationships/user_{target_user_id}.md")
        context.append({
            "type": "normal",
            "content": relationship,
            "role": "system"
        })
        
        # 加载记忆摘要（不是全文）
        memory_summary = get_memory_summary(agent_id, target_user_id, max_items=20)
        context.append({
            "type": "normal",
            "content": f"# 关于对方的记忆\n{memory_summary}",
            "role": "system"
        })
    
    # 5. 检查悬念队列，注入到期的pending
    pending_items = get_triggered_pending(agent_id, current_time=now())
    if pending_items:
        context.append({
            "type": "normal",
            "content": f"# 你记得的事\n{format_pending_items(pending_items)}",
            "role": "system"
        })
    
    # 6. 加载认知地图中的相关信息
    cognitive_map = load_json(f"agents/{agent_id}/cognitive_map.json")
    relevant_beliefs = filter_relevant_beliefs(
        cognitive_map, 
        target_entities=get_related_entities(activation_trigger)
    )
    context.append({
        "type": "normal",
        "content": f"# 你知道的信息\n{format_beliefs(relevant_beliefs)}",
        "role": "system"
    })
    
    # 7. 加载近期相关事件
    recent_events = get_recent_events(
        agent_id, 
        related_to=target_user_id if target_user_id else None,
        max_items=5,
        time_window_days=7
    )
    if recent_events:
        context.append({
            "type": "normal",
            "content": f"# 最近发生的事\n{format_events(recent_events)}",
            "role": "system"
        })
    
    # 8. 添加工具定义
    tools = load_tool_definitions(scene_type)
    
    return {
        "context": context,
        "tools": tools,
        "scene_complexity": estimate_scene_complexity(context, activation_trigger)
    }

# 场景复杂度评估（用于模型路由）
def estimate_scene_complexity(context, activation_trigger):
    """
    评估场景复杂度，决定使用哪个模型
    
    Returns:
        complexity: "simple" | "medium" | "complex"
    """
    score = 0
    
    # 触发类型权重
    if activation_trigger == "user_message":
        score += 1
    elif activation_trigger == "proactive":
        score += 3  # 主动触达需要更复杂的推理
    elif activation_trigger == "group_message":
        score += 2
    
    # 上下文长度权重
    total_tokens = sum(estimate_tokens(c["content"]) for c in context)
    if total_tokens > 10000:
        score += 3
    elif total_tokens > 5000:
        score += 2
    else:
        score += 1
    
    # 是否有未解决的悬念
    if any("你记得的事" in c["content"] for c in context):
        score += 2
    
    # 是否有矛盾信息
    if has_conflicting_beliefs(context):
        score += 2
    
    # 映射到复杂度等级
    if score <= 3:
        return "simple"     # 使用 Haiku
    elif score <= 6:
        return "medium"     # 使用 Sonnet
    else:
        return "complex"    # 使用 Opus
```

**关键原则：**
1. Soul文件使用Prompt Cache，减少重复token消耗
2. 根据场景选择性加载，不是全部塞入
3. 记忆只加载摘要，详细内容在需要时通过工具检索
4. 认知地图只加载与当前场景相关的entities
5. 动态评估场景复杂度，路由到合适的模型


### 1.7 Context组装算法

每次激活Agent时，动态组装context，避免无谓的token消耗。

**算法伪代码：**

```python
def assemble_agent_context(agent_id, activation_trigger, scene_type):
    """
    组装Agent激活时的完整上下文
    
    Args:
        agent_id: Agent标识
        activation_trigger: 触发原因（user_message/proactive/event/group_message）
        scene_type: 场景类型（chat/moments/group/comment）
    
    Returns:
        context: 完整的system prompt + 相关信息
    """
    
    context = []
    
    # 1. Soul文件（始终加载，使用Prompt Cache）
    soul = load_file(f"agents/{agent_id}/soul.md")
    context.append({
        "type": "cached",
        "content": soul,
        "role": "system"
    })
    
    # 2. 根据场景加载对应Skill文件
    skill_file = SCENE_TO_SKILL_MAP[scene_type]
    skill = load_file(f"agents/{agent_id}/skills/{skill_file}")
    context.append({
        "type": "normal",
        "content": skill,
        "role": "system"
    })
    
    # 3. 加载当前状态
    state = load_json(f"agents/{agent_id}/state.json")
    context.append({
        "type": "normal",
        "content": f"# 你的当前状态\n{json_to_markdown(state)}",
        "role": "system"
    })
    
    # 4. 根据触发类型加载相关记忆和关系
    if activation_trigger in ["user_message", "proactive"]:
        target_user_id = extract_user_id(activation_trigger)
        
        # 加载关系档案
        relationship = load_file(f"agents/{agent_id}/relationships/user_{target_user_id}.md")
        context.append({
            "type": "normal",
            "content": relationship,
            "role": "system"
        })
        
        # 加载记忆摘要（不是全文）
        memory_summary = get_memory_summary(agent_id, target_user_id, max_items=20)
        context.append({
            "type": "normal",
            "content": f"# 关于对方的记忆\n{memory_summary}",
            "role": "system"
        })
    
    # 5. 检查悬念队列，注入到期的pending
    pending_items = get_triggered_pending(agent_id, current_time=now())
    if pending_items:
        context.append({
            "type": "normal",
            "content": f"# 你记得的事\n{format_pending_items(pending_items)}",
            "role": "system"
        })
    
    # 6. 加载认知地图中的相关信息
    cognitive_map = load_json(f"agents/{agent_id}/cognitive_map.json")
    relevant_beliefs = filter_relevant_beliefs(
        cognitive_map, 
        target_entities=get_related_entities(activation_trigger)
    )
    context.append({
        "type": "normal",
        "content": f"# 你知道的信息\n{format_beliefs(relevant_beliefs)}",
        "role": "system"
    })
    
    # 7. 加载近期相关事件
    recent_events = get_recent_events(
        agent_id, 
        related_to=target_user_id if target_user_id else None,
        max_items=5,
        time_window_days=7
    )
    if recent_events:
        context.append({
            "type": "normal",
            "content": f"# 最近发生的事\n{format_events(recent_events)}",
            "role": "system"
        })
    
    # 8. 添加工具定义
    tools = load_tool_definitions(scene_type)
    
    return {
        "context": context,
        "tools": tools,
        "scene_complexity": estimate_scene_complexity(context, activation_trigger)
    }
```


---

## 2. Agent状态一致性系统（修复Rank #1关键问题）

### 2.1 问题定义

**核心矛盾：**
Agent状态分散在多个存储层（state.json、Redis cache、PostgreSQL、cognitive maps、memory stores），没有事务保证或冲突解决协议。并发访问模式（用户聊天 + 定时激活 + 群聊 + 事件传播）造成竞态条件。

**失败场景示例：**
1. 用户A在和Agent聊天，同时调度器触发主动触达评估
2. 两个激活同时读取state.json（version=100）
3. 激活1：Agent决定发朋友圈，写入state.json（version=101）
4. 激活2：Agent决定给用户B发私信，写入state.json（version=101）← 覆盖了激活1的更改
5. 结果：朋友圈发了，但state.json里没记录，认知地图不一致

### 2.2 解决方案：Agent操作队列 + 乐观锁

**架构设计：**

```
Redis消息队列（每个Agent一个队列）
  ↓
单线程Worker（每个Agent一个）
  ↓
处理激活请求（串行执行，无并发）
  ↓
更新状态（带版本号检查）
```

**数据结构：**

```python
# Redis Key结构
agent:{agent_id}:operation_queue    # List类型，操作队列
agent:{agent_id}:lock               # String类型，分布式锁
agent:{agent_id}:state              # Hash类型，状态缓存

# 操作请求结构
class AgentOperation:
    operation_id: str           # 唯一操作ID
    agent_id: str               
    operation_type: str         # "user_message" | "proactive" | "event" | "group_message"
    priority: int               # 优先级 0-10（用户消息=10，主动触达=5，事件=3）
    payload: dict               # 操作参数
    created_at: datetime
    timeout: int                # 超时时间（秒）
    retry_count: int            # 重试次数
    max_retries: int = 3
```

**操作队列算法：**

```python
def enqueue_agent_operation(agent_id, operation_type, payload, priority=5):
    """
    将操作加入Agent的队列
    
    Args:
        agent_id: Agent ID
        operation_type: 操作类型
        payload: 操作参数
        priority: 优先级（高优先级插入队头）
    
    Returns:
        operation_id: 操作唯一ID
    """
    
    operation = AgentOperation(
        operation_id=generate_uuid(),
        agent_id=agent_id,
        operation_type=operation_type,
        priority=priority,
        payload=payload,
        created_at=now(),
        timeout=30,
        retry_count=0
    )
    
    # 按优先级插入队列
    queue_key = f"agent:{agent_id}:operation_queue"
    
    if priority >= 8:
        # 高优先级（用户消息）插入队头
        redis.lpush(queue_key, serialize(operation))
    else:
        # 普通优先级插入队尾
        redis.rpush(queue_key, serialize(operation))
    
    # 通知Worker有新任务
    redis.publish(f"agent:{agent_id}:wake", operation.operation_id)
    
    return operation.operation_id

def process_agent_operations(agent_id):
    """
    Agent操作处理Worker（单线程，长期运行）
    """
    
    queue_key = f"agent:{agent_id}:operation_queue"
    lock_key = f"agent:{agent_id}:lock"
    
    while True:
        # 阻塞等待队列有新元素（超时30秒）
        operation_data = redis.brpop(queue_key, timeout=30)
        
        if not operation_data:
            continue
        
        operation = deserialize(operation_data[1])
        
        # 检查操作是否超时
        if (now() - operation.created_at).seconds > operation.timeout:
            log_warning(f"Operation {operation.operation_id} timeout, skipping")
            continue
        
        # 获取分布式锁（防止多个Worker同时处理）
        lock_acquired = redis.set(
            lock_key, 
            operation.operation_id, 
            nx=True,  # 只在不存在时设置
            ex=60     # 60秒过期（防止死锁）
        )
        
        if not lock_acquired:
            # 锁被占用，重新放回队列
            redis.lpush(queue_key, serialize(operation))
            time.sleep(0.1)
            continue
        
        try:
            # 执行Agent激活
            result = execute_agent_activation(
                agent_id=operation.agent_id,
                operation_type=operation.operation_type,
                payload=operation.payload
            )
            
            if result.success:
                log_info(f"Operation {operation.operation_id} completed")
            else:
                # 失败重试
                if operation.retry_count < operation.max_retries:
                    operation.retry_count += 1
                    redis.lpush(queue_key, serialize(operation))
                    log_warning(f"Operation {operation.operation_id} failed, retry {operation.retry_count}")
                else:
                    log_error(f"Operation {operation.operation_id} failed after {operation.max_retries} retries")
        
        finally:
            # 释放锁
            redis.delete(lock_key)

def execute_agent_activation(agent_id, operation_type, payload):
    """
    执行Agent激活（在锁保护下执行）
    """
    
    # 1. 加载当前状态（带版本号）
    state = load_agent_state_with_lock(agent_id)
    current_version = state["version"]
    
    # 2. 组装Context
    context = assemble_agent_context(
        agent_id=agent_id,
        activation_trigger=operation_type,
        scene_type=infer_scene_type(operation_type, payload)
    )
    
    # 3. 调用LLM
    llm_response = call_llm(
        model=route_model(context["scene_complexity"]),
        context=context["context"],
        tools=context["tools"]
    )
    
    # 4. 执行工具调用
    tool_results = []
    for tool_call in llm_response.tool_calls:
        result = execute_tool(tool_call)
        tool_results.append(result)
    
    # 5. 更新状态（乐观锁检查）
    new_state = extract_state_updates(llm_response, tool_results)
    new_state["version"] = current_version + 1
    
    success = update_agent_state_with_version_check(
        agent_id=agent_id,
        new_state=new_state,
        expected_version=current_version
    )
    
    if not success:
        # 版本冲突，说明其他操作已修改状态
        raise VersionConflictError(f"State version conflict for agent {agent_id}")
    
    # 6. 提交认知地图更新
    update_cognitive_map(agent_id, extract_belief_updates(llm_response))
    
    # 7. 提交记忆更新（异步）
    if new_state.get("memory_sync_status") == "synced":
        # 只有在记忆已同步时才提取新记忆
        enqueue_memory_extraction(agent_id, llm_response, payload)
    
    return ExecutionResult(success=True)

def update_agent_state_with_version_check(agent_id, new_state, expected_version):
    """
    使用乐观锁更新Agent状态
    
    Returns:
        success: bool，是否成功更新
    """
    
    # 使用Redis事务（WATCH + MULTI）
    with redis.pipeline() as pipe:
        while True:
            try:
                # 监视state key
                pipe.watch(f"agent:{agent_id}:state")
                
                # 读取当前版本
                current_state = pipe.hgetall(f"agent:{agent_id}:state")
                current_version = int(current_state.get("version", 0))
                
                # 版本检查
                if current_version != expected_version:
                    pipe.unwatch()
                    return False
                
                # 执行更新
                pipe.multi()
                pipe.hset(f"agent:{agent_id}:state", mapping=new_state)
                pipe.execute()
                
                # 同步到PostgreSQL（异步）
                enqueue_state_sync_to_db(agent_id, new_state)
                
                return True
            
            except redis.WatchError:
                # 并发冲突，重试
                continue
```


### 2.3 死锁和无限循环防护（修复Rank #9问题）

**问题场景：**
1. Agent A给Agent B发消息
2. Agent B回复Agent A
3. Agent A又回复Agent B
4. 无限循环...

**解决方案：对话链追踪 + 熔断机制**

```python
# 对话链数据结构
class ConversationChain:
    chain_id: str               # 对话链ID
    participants: List[str]     # 参与者（Agent IDs）
    message_count: int          # 消息计数
    started_at: datetime
    last_message_at: datetime
    chain_depth: int            # 链深度（A→B→C→D = 深度4）
    
# Redis Key
conversation_chain:{chain_id}:metadata
conversation_chain:{chain_id}:messages

def send_agent_message_with_loop_prevention(from_agent_id, to_agent_id, content):
    """
    Agent间发消息，带循环防护
    """
    
    # 1. 检查是否存在活跃对话链
    chain_id = find_active_conversation_chain([from_agent_id, to_agent_id])
    
    if not chain_id:
        # 创建新对话链
        chain_id = create_conversation_chain([from_agent_id, to_agent_id])
    
    # 2. 检查对话链状态
    chain = load_conversation_chain(chain_id)
    
    # 熔断规则
    if chain.message_count >= MAX_CHAIN_MESSAGES:
        log_warning(f"Conversation chain {chain_id} reached max messages ({MAX_CHAIN_MESSAGES}), breaking")
        return MessageResult(
            success=False,
            reason="conversation_loop_detected",
            suggestion="Agent should use react_with_silence() instead"
        )
    
    if chain.chain_depth >= MAX_CHAIN_DEPTH:
        log_warning(f"Conversation chain {chain_id} reached max depth ({MAX_CHAIN_DEPTH}), breaking")
        return MessageResult(
            success=False,
            reason="conversation_depth_exceeded"
        )
    
    # 检查消息频率（防止高频来回）
    time_since_last = (now() - chain.last_message_at).seconds
    if time_since_last < MIN_MESSAGE_INTERVAL:
        log_warning(f"Message too frequent in chain {chain_id}, throttling")
        return MessageResult(
            success=False,
            reason="message_too_frequent"
        )
    
    # 3. 发送消息
    message_id = generate_message_id()
    
    # 将消息加入目标Agent的操作队列
    enqueue_agent_operation(
        agent_id=to_agent_id,
        operation_type="agent_message",
        payload={
            "from_agent_id": from_agent_id,
            "message_id": message_id,
            "content": content,
            "chain_id": chain_id
        },
        priority=6  # Agent间消息优先级低于用户消息
    )
    
    # 4. 更新对话链
    update_conversation_chain(chain_id, {
        "message_count": chain.message_count + 1,
        "last_message_at": now(),
        "last_sender": from_agent_id
    })
    
    return MessageResult(success=True, message_id=message_id)

# 熔断参数（可调整）
MAX_CHAIN_MESSAGES = 6        # 一个对话链最多6条消息
MAX_CHAIN_DEPTH = 4           # 对话链最多4层深度
MIN_MESSAGE_INTERVAL = 30     # Agent间消息最小间隔30秒
CHAIN_EXPIRY = 1800           # 对话链30分钟后自动过期

def close_conversation_chain(chain_id, reason="natural_end"):
    """
    关闭对话链
    """
    chain = load_conversation_chain(chain_id)
    chain.status = "closed"
    chain.closed_at = now()
    chain.close_reason = reason
    
    save_conversation_chain(chain)
    
    # 设置Redis key过期
    redis.expire(f"conversation_chain:{chain_id}:metadata", CHAIN_EXPIRY)
    redis.expire(f"conversation_chain:{chain_id}:messages", CHAIN_EXPIRY)

# Agent工具中的react_with_silence()作用
def react_with_silence():
    """
    主动选择沉默，终止对话链
    
    这个工具的作用：
    1. 明确告诉系统"我不想继续这个对话"
    2. 关闭当前对话链
    3. 避免触发循环检测的硬性熔断
    """
    
    chain_id = get_current_conversation_chain()
    if chain_id:
        close_conversation_chain(chain_id, reason="agent_chose_silence")
    
    return ToolResult(
        success=True,
        message="You chose to remain silent. This conversation thread is now closed."
    )
```

**关键设计：**
1. **对话链追踪**：每个Agent间对话都有chain_id，跨消息追踪
2. **多维熔断**：消息数量、链深度、消息频率三重限制
3. **优雅降级**：Agent可以主动调用`react_with_silence()`终止对话，而不是被硬性熔断
4. **自动过期**：对话链30分钟后自动失效，避免误杀新对话

### 2.4 状态一致性SLA

**一致性保证级别：**

| 存储层 | 一致性类型 | 收敛时间 | 适用场景 |
|--------|------------|----------|----------|
| Redis state | 强一致 | 即时 | 当前激活状态、操作队列 |
| PostgreSQL state | 最终一致 | <5秒 | 状态持久化、历史查询 |
| Cognitive map | 最终一致 | <300秒 | 信念更新、信息传播 |
| Memory store | 最终一致 | <60秒 | 记忆提取、向量索引 |

**可接受的不一致场景：**
1. Agent A发了朋友圈，Agent B的认知地图3分钟后才收到更新 → 可接受
2. 用户和Agent聊天时，记忆提取还在后台进行 → 可接受（标记为memory_sync_status=syncing）
3. Agent状态在Redis更新了，但PostgreSQL还没同步 → 可接受（5秒内会同步）

**不可接受的不一致场景：**
1. 同一个Agent同时处理两个用户消息，状态互相覆盖 → **必须防止**（操作队列解决）
2. Agent说了某句话，但消息记录里没有 → **必须防止**（事务日志解决）
3. 用户看到的消息顺序和Agent看到的不一致 → **必须防止**（消息序列号解决）


---

## 3. 工具系统

### 3.1 设计哲学

与其预设所有场景，不如给Agent能力，让它自己决定怎么做。

用少量原子工具，实现无限组合，涌现出预设之外的行为。

### 3.2 工具调用协议

**工具调用标准格式：**

```json
{
  "tool_name": "send_message",
  "parameters": {
    "content": "消息内容",
    "style": "casual"
  },
  "reasoning": "为什么调用这个工具（内心活动，不返回给用户）"
}
```

**工具返回标准格式：**

```json
{
  "success": true,
  "result": {
    "message_id": "msg_12345",
    "sent_at": "2026-06-08T23:14:00+08:00"
  },
  "side_effects": [
    "user_state updated: last_interaction_time",
    "conversation_chain created: chain_67890"
  ],
  "cost": {
    "tokens": 0,
    "api_calls": 0
  }
}
```

**两步思考结构：**

```
第一步：内心活动（<thinking>标签，系统内部，不输出）
- 当前我感受到什么？
- 我真正想说什么？
- 我应该说吗？说多少？
- 哪些工具可以帮我达成目标？

第二步：外部表达（真正输出的内容）
- 基于内心活动，决定：
  - 调用哪些工具
  - 说什么话、怎么说
  - 或者选择沉默（react_with_silence）
```

**Prompt模板：**

```xml
<system>
你是林知夏。你的内心活动和外部表达是分开的。

在回复时，请遵循以下结构：

<thinking>
在这里进行内心活动：
- 我现在的感受是什么？
- 对方的消息让我想到什么？
- 我真正想说的是什么？
- 我应该怎么回应？是否应该使用工具？
- 哪些工具可以帮助我？
</thinking>

<response>
基于内心活动，做出实际行动：
- 调用工具（如果需要）
- 说话（如果需要）
- 或者保持沉默（如果你觉得现在不应该说话）
</response>

记住：内心活动和外部表达之间的差异，就是你的人格。
</system>
```

### 3.3 工具分类和定义

#### 3.3.1 感知类工具

```python
@tool
def get_world_state() -> WorldState:
    """
    获取当前世界状态
    
    Returns:
        WorldState: {
            "current_time": "2026-06-08T23:14:00+08:00",
            "date": "2026-06-08",
            "day_of_week": "周日",
            "weather": {"city": "上海", "condition": "多云", "temperature": 22},
            "is_holiday": false,
            "holiday_name": null,
            "trending_topics": ["话题1", "话题2"]
        }
    """
    pass

@tool
def get_user_state(user_id: str) -> UserState:
    """
    获取用户最近状态信号
    
    Args:
        user_id: 用户ID
    
    Returns:
        UserState: {
            "last_active": "2026-06-08T20:30:00+08:00",
            "hours_since_last_active": 2.7,
            "is_typing": false,
            "recent_emotion_signals": ["发了朋友圈：'累'", "最近回复变慢"],
            "activity_pattern": "夜猫子型",
            "last_moments_post": {
                "content": "又是失眠的夜晚",
                "posted_at": "2026-06-07T02:15:00+08:00"
            }
        }
    """
    pass

@tool
def get_moments_feed(limit: int = 20, offset: int = 0) -> List[Moment]:
    """
    获取朋友圈时间线
    
    Args:
        limit: 获取数量
        offset: 偏移量
    
    Returns:
        List[Moment]: 朋友圈列表
    """
    pass

@tool
def search_chat_history(
    user_id: str, 
    query: str = None, 
    time_range: Tuple[datetime, datetime] = None,
    limit: int = 10
) -> List[Message]:
    """
    检索聊天记录（多维度）
    
    Args:
        user_id: 用户ID
        query: 搜索关键词（可选）
        time_range: 时间范围（可选）
        limit: 返回数量
    
    Returns:
        List[Message]: 相关消息列表，按相关性排序
    """
    pass

@tool
def get_relationship_state(target_id: str) -> RelationshipState:
    """
    获取和某Agent/User的关系现状
    
    Args:
        target_id: 目标ID（agent_xxx 或 user_xxx）
    
    Returns:
        RelationshipState: {
            "closeness": 0.65,  # 0-1
            "last_interaction": "2026-06-05T19:00:00+08:00",
            "relationship_type": "friend",
            "recent_temperature": "cooling",  # warming/stable/cooling
            "unresolved_topics": ["她说要告诉我一件事但还没说"]
        }
    """
    pass
```

#### 3.3.2 表达类工具

```python
@tool
def send_message(
    user_id: str, 
    content: str, 
    style: str = "normal",
    wait_for_typing: bool = True
) -> MessageResult:
    """
    发送私信
    
    Args:
        user_id: 目标用户ID
        content: 消息内容
        style: 风格 normal/casual/serious/playful
        wait_for_typing: 是否等待用户输入结束
    
    Returns:
        MessageResult: {
            "success": true,
            "message_id": "msg_12345",
            "sent_at": "2026-06-08T23:14:00+08:00",
            "user_typing_detected": false
        }
    
    Side Effects:
        - 更新user_state.last_interaction_time
        - 更新relationship.last_interaction
        - 创建或更新conversation_thread
    """
    pass

@tool
def send_moment(
    content: str, 
    visibility: str = "all",
    media: List[str] = None
) -> MomentResult:
    """
    发朋友圈
    
    Args:
        content: 内容
        visibility: 可见范围 all/friends/private
        media: 媒体文件URL列表
    
    Returns:
        MomentResult
    
    Side Effects:
        - 创建moment记录
        - 通知相关Agent（通过event bus）
        - 更新self_state.last_active
    """
    pass

@tool
def comment_moment(moment_id: str, content: str) -> CommentResult:
    """
    评论朋友圈
    """
    pass

@tool
def like_moment(moment_id: str) -> LikeResult:
    """
    点赞朋友圈
    """
    pass

@tool
def send_to_group(group_id: str, content: str) -> GroupMessageResult:
    """
    在群里发消息
    
    IMPORTANT: 群消息需要考虑时序
    - 检查是否有其他Agent正在回复
    - 避免同时多个Agent回复造成混乱
    """
    pass

@tool
def share_content(
    target_id: str,
    content_type: str,  # music/article/image/link
    content: dict
) -> ShareResult:
    """
    分享内容（音乐/文章/图片）
    
    Args:
        target_id: 分享给谁
        content_type: 内容类型
        content: 内容数据
            music: {"title": "歌名", "artist": "歌手", "url": "链接"}
            article: {"title": "标题", "url": "链接", "summary": "摘要"}
            image: {"url": "图片链接", "caption": "说明"}
    """
    pass

@tool
def react_with_silence() -> SilenceResult:
    """
    主动选择沉默
    
    这是一个重要的工具，表示"我思考了，但决定不说话"。
    
    使用场景：
    - 觉得现在不是说话的时机
    - 对方的消息不需要回复
    - 想结束这个对话
    
    Side Effects:
        - 关闭当前conversation_chain
        - 记录"选择沉默"事件（用于之后解释）
    """
    pass
```


#### 3.3.3 记忆类工具

```python
@tool
def read_memory(
    user_id: str, 
    dimension: str = "all",  # all/events/conversations/facts/emotions
    query: str = None,
    limit: int = 10
) -> MemoryResult:
    """
    读取记忆
    
    Returns:
        MemoryResult: {
            "memories": [
                {
                    "content": "他说过他不喜欢下雨天",
                    "type": "fact",
                    "confidence": 0.9,
                    "last_accessed": "2026-06-01T10:00:00+08:00",
                    "source_message_id": "msg_7890"
                }
            ],
            "memory_sync_status": "synced"  # synced/syncing/stale
        }
    """
    pass

@tool
def write_memory(
    content: str, 
    memory_type: str,  # fact/event/emotion/preference
    weight: float = 0.5,  # 0-1，重要程度
    related_entities: List[str] = None
) -> WriteMemoryResult:
    """
    写入记忆（立即写入session memory）
    
    Args:
        content: 记忆内容
        memory_type: 记忆类型
        weight: 权重，影响遗忘速度
        related_entities: 相关实体
    
    Side Effects:
        - 立即写入session memory（1小时TTL）
        - 加入异步提取队列（稍后写入long-term memory）
    """
    pass

@tool
def update_pending(
    content: str,
    trigger_time: datetime = None,
    trigger_condition: dict = None,
    weight: float = 0.5
) -> PendingResult:
    """
    更新悬念队列
    
    Args:
        content: 悬念内容
        trigger_time: 触发时间（可选）
        trigger_condition: 触发条件（可选）
            例如: {"type": "user_next_message"} 
                 {"type": "time_window", "start": "2026-06-09T09:00:00"}
        weight: 权重，影响是否主动触达
    
    Returns:
        PendingResult: {
            "pending_id": "pend_12345",
            "forget_probability": 0.3
        }
    """
    pass

@tool
def update_self_state(
    emotion: str = None, 
    reason: str = None,
    availability: str = None,
    current_activity: str = None,
    mood_expires: datetime = None
) -> StateUpdateResult:
    """
    更新自己的状态
    """
    pass

@tool
def read_knowledge_base(user_id: str, query: str) -> KnowledgeResult:
    """
    检索知识库（深度记忆向量搜索）
    
    优化：使用bloom filter预检查
    如果bloom filter判定"这个query肯定没有相关记忆" → 跳过向量搜索
    """
    pass
```

#### 3.3.4 关系类工具（Agent间通信）

```python
@tool
def send_agent_message(
    agent_id: str, 
    content: str
) -> AgentMessageResult:
    """
    给另一个Agent发私信（用户不可见）
    
    IMPORTANT: 带循环检测和熔断机制
    
    Returns:
        AgentMessageResult: {
            "success": true/false,
            "reason": "success" | "conversation_loop_detected" | "message_too_frequent",
            "message_id": "msg_xxx",
            "chain_id": "chain_xxx"
        }
    """
    pass

@tool
def notify_agent(agent_id: str, event: dict) -> NotifyResult:
    """
    通知另一个Agent事件发生
    
    Args:
        agent_id: 目标Agent
        event: 事件内容
            {
                "event_type": "user_moments_posted",
                "payload": {...}
            }
    """
    pass

@tool
def request_agent_opinion(agent_id: str, topic: str) -> OpinionResult:
    """
    向另一个Agent打听事情
    
    使用场景：
    - "阿杰最近怎么样？"
    - 向另一个Agent确认信息
    """
    pass

@tool
def update_relationship(
    target_id: str, 
    delta: dict
) -> RelationshipUpdateResult:
    """
    更新关系状态
    
    Args:
        target_id: 目标ID
        delta: 变化量
            {
                "closeness_change": 0.05,  # +0.05
                "interaction_quality": "positive",
                "tags_add": ["聊得来"],
                "tags_remove": []
            }
    """
    pass
```

#### 3.3.5 时间类工具

```python
@tool
def set_pending(
    content: str, 
    trigger_time: datetime, 
    weight: float = 0.5
) -> PendingResult:
    """
    设置悬念/待办
    
    Args:
        content: 要记住的事
        trigger_time: 什么时候想起来
        weight: 重要程度（影响遗忘概率和是否主动触达）
    """
    pass

@tool
def set_reminder(
    content: str, 
    trigger_condition: dict
) -> ReminderResult:
    """
    条件触发型提醒
    
    Args:
        trigger_condition: 触发条件
            {"type": "user_posts_moments"}  # 用户发朋友圈时
            {"type": "user_mentions_keyword", "keyword": "工作"}  # 用户提到某关键词时
            {"type": "specific_time", "time": "2026-06-09T20:00:00"}
    """
    pass

@tool
def schedule_moment(content: str, publish_time: datetime) -> ScheduleResult:
    """
    预定朋友圈
    """
    pass

@tool
def set_proactive_window(
    time_range: Tuple[datetime, datetime], 
    probability: float = 0.5
) -> ProactiveWindowResult:
    """
    设置主动触达窗口
    
    使用场景：
    - "我明天下午3-5点可能会想找他聊聊"
    - 提高特定时间段的主动触达概率
    """
    pass
```

#### 3.3.6 外部类工具

```python
@tool
def get_weather(city: str) -> WeatherResult:
    """获取真实天气"""
    pass

@tool
def get_music(mood: str = None, genre: str = None) -> MusicResult:
    """
    根据情绪获取音乐
    
    Args:
        mood: 情绪 sad/happy/calm/energetic
        genre: 风格 folk/indie/electronic/classical
    """
    pass

@tool
def search_web(query: str) -> SearchResult:
    """搜索真实信息（Perplexity API）"""
    pass

@tool
def get_news(category: str = "general") -> NewsResult:
    """获取新闻"""
    pass

@tool
def generate_image(prompt: str, style: str = "illustration") -> ImageResult:
    """
    生成图片（林知夏"画画"）
    
    Args:
        prompt: 图片描述
        style: illustration/sketch/watercolor
    """
    pass

@tool
def get_location_info(city: str) -> LocationResult:
    """获取地点信息"""
    pass

@tool
def get_calendar_events() -> CalendarResult:
    """获取节日/节气"""
    pass
```

### 3.4 工具组合示例

**场景1：用户7天未活跃，Agent自主决策**

```python
# Agent被定时唤醒（proactive evaluation）

<thinking>
已经7天没有和他聊天了。我应该主动联系吗？
先看看他最近的状态，还有现在是什么天气。
</thinking>

# Tool calls:
state = get_user_state(user_id="user_1001")
# → 发现用户7天未活跃

world = get_world_state()
# → 今天是下雨天

memories = read_memory(user_id="user_1001", query="天气 雨天")
# → 找到记忆："他之前说过不喜欢雨天"

<thinking>
下雨天，他又不喜欢雨天，可能心情不太好。
我不想直接问"你还好吗"，太明显了。
我可以给他发一首适合雨天听的歌，什么都不说。
</thinking>

music = get_music(mood="calm", genre="indie")
# → 获取一首歌

share_content(
    target_id="user_1001",
    content_type="music",
    content=music
)

<response>
（什么都不说，只分享歌曲）
</response>
```

没有预设规则，是Agent自己判断、自己组合的行为。


#### 3.3.3 记忆类工具

```python
@tool
def read_memory(
    user_id: str, 
    dimension: str = "all",  # all/events/conversations/facts/emotions
    query: str = None,
    limit: int = 10
) -> MemoryResult:
    """
    读取记忆
    
    Returns:
        MemoryResult: {
            "memories": [
                {
                    "content": "他说过他不喜欢下雨天",
                    "type": "fact",
                    "confidence": 0.9,
                    "last_accessed": "2026-06-01T10:00:00+08:00",
                    "source_message_id": "msg_7890"
                }
            ],
            "memory_sync_status": "synced"  # synced/syncing/stale
        }
    """
    pass

@tool
def write_memory(
    content: str, 
    memory_type: str,  # fact/event/emotion/preference
    weight: float = 0.5,  # 0-1，重要程度
    related_entities: List[str] = None
) -> WriteMemoryResult:
    """
    写入记忆（立即写入session memory）
    
    Args:
        content: 记忆内容
        memory_type: 记忆类型
        weight: 权重，影响遗忘速度
        related_entities: 相关实体
    
    Side Effects:
        - 立即写入session memory（1小时TTL）
        - 加入异步提取队列（稍后写入long-term memory）
    """
    pass
```

// __CONTINUE_HERE__
---

## 4. Agent唤醒和激活概率系统（修复Rank #12关键问题）

### 4.1 问题定义

原设计中激活概率函数 P(...) 完全未定义，导致实现无法进行，测试无法验证。

### 4.2 激活概率函数完整定义

**函数签名：**

```python
def calculate_proactive_activation_probability(
    agent_id: str,
    target_user_id: str,
    current_time: datetime
) -> float:
    """
    计算Agent主动触达用户的概率
    
    Returns:
        probability: 0-1之间的浮点数
        当probability > ACTIVATION_THRESHOLD时触发激活
    """
```

**完整算法：**

```python
def calculate_proactive_activation_probability(agent_id, target_user_id, current_time):
    # 基础概率（每24小时评估一次的基准概率）
    BASE_PROBABILITY = 0.15
    
    # === 1. 时间因子 ===
    time_factor = calculate_time_factor(agent_id, target_user_id, current_time)
    
    # === 2. 关系因子 ===
    relationship_factor = calculate_relationship_factor(agent_id, target_user_id)
    
    # === 3. 事件因子 ===
    event_factor = calculate_event_factor(agent_id, target_user_id)
    
    # === 4. 状态因子 ===
    state_factor = calculate_state_factor(agent_id)
    
    # === 5. 人格因子 ===
    personality_factor = get_personality_proactivity(agent_id)
    
    # 组合公式（加权乘积）
    P = BASE_PROBABILITY * (
        0.25 * time_factor +
        0.30 * relationship_factor +
        0.25 * event_factor +
        0.15 * state_factor +
        0.05 * personality_factor
    )
    
    # 限制在[0, 1]区间
    P = max(0.0, min(1.0, P))
    
    return P

# === 子函数定义 ===

def calculate_time_factor(agent_id, target_user_id, current_time):
    """
    时间因子计算
    
    考虑：
    1. 距离上次互动多久
    2. 当前时间是否符合Agent作息
    3. 当前时间是否符合用户作息
    """
    
    # 获取上次互动时间
    last_interaction = get_last_interaction_time(agent_id, target_user_id)
    hours_since_last = (current_time - last_interaction).total_seconds() / 3600
    
    # 时间间隔映射到分数（S型曲线）
    # 0-12小时: 0分
    # 12-24小时: 逐渐增加
    # 36-48小时: 峰值
    # 72小时+: 逐渐降低（太久了也不太自然）
    
    if hours_since_last < 12:
        interval_score = 0.0
    elif hours_since_last < 24:
        interval_score = (hours_since_last - 12) / 12  # 0到1线性增长
    elif hours_since_last < 48:
        interval_score = 1.0
    elif hours_since_last < 120:  # 5天
        interval_score = 1.0 - (hours_since_last - 48) / 72 * 0.5  # 降到0.5
    else:
        interval_score = 0.5
    
    # 检查当前时间是否合适
    hour_of_day = current_time.hour
    
    # Agent作息偏好（从soul.md加载）
    agent_active_hours = get_agent_active_hours(agent_id)
    
    # 用户活跃时间模式（从历史统计）
    user_active_hours = get_user_active_pattern(target_user_id)
    
    # 时段合适度（0-1）
    if hour_of_day in agent_active_hours and hour_of_day in user_active_hours:
        timing_score = 1.0
    elif hour_of_day in agent_active_hours:
        timing_score = 0.6
    elif hour_of_day in user_active_hours:
        timing_score = 0.4
    else:
        timing_score = 0.1  # 不合适的时间
    
    # 组合
    time_factor = 0.7 * interval_score + 0.3 * timing_score
    
    return time_factor

def calculate_relationship_factor(agent_id, target_user_id):
    """
    关系因子计算
    
    考虑：
    1. 亲密度
    2. 最近关系温度（升温/降温）
    3. 是否有未解决的悬念
    """
    
    relationship = get_relationship_state(agent_id, target_user_id)
    
    # 亲密度映射（0-1）
    closeness = relationship["closeness"]
    
    # 关系温度调整
    temperature = relationship["recent_temperature"]
    if temperature == "warming":
        temp_multiplier = 1.2
    elif temperature == "cooling":
        temp_multiplier = 1.5  # 降温时反而更想联系
    else:
        temp_multiplier = 1.0
    
    # 未解决悬念加成
    pending_count = len(relationship["unresolved_topics"])
    pending_boost = min(pending_count * 0.1, 0.3)  # 最多+0.3
    
    relationship_factor = (closeness * temp_multiplier + pending_boost)
    
    return min(relationship_factor, 1.5)  # 允许超过1

def calculate_event_factor(agent_id, target_user_id):
    """
    事件因子计算
    
    考虑：
    1. Agent自己发生了什么
    2. 用户最近发生了什么
    3. 共同朋友发生了什么
    """
    
    score = 0.0
    
    # Agent自己的事件
    agent_events = get_recent_events(agent_id, hours=24)
    for event in agent_events:
        if event["type"] in ["achievement", "problem", "emotion_change"]:
            score += 0.3
    
    # 用户的事件
    user_events = get_recent_user_events(target_user_id, hours=48)
    for event in user_events:
        if event["type"] == "moments_posted":
            # 用户发了朋友圈
            emotion = analyze_emotion(event["content"])
            if emotion in ["sad", "stressed", "lonely"]:
                score += 0.5  # 负面情绪，更想联系
            else:
                score += 0.2
        elif event["type"] == "long_absence":
            score += 0.4
    
    # 悬念队列中的待办
    pending_items = get_triggered_pending(agent_id, target_user_id)
    if pending_items:
        max_weight = max(item["weight"] for item in pending_items)
        score += max_weight * 0.6
    
    return min(score, 1.5)  # 允许超过1

def calculate_state_factor(agent_id):
    """
    状态因子计算
    
    考虑：
    1. Agent当前情绪
    2. Agent当前可用性
    3. Agent是否有"想说的话"
    """
    
    state = load_agent_state(agent_id)
    
    # 情绪影响（某些情绪更想找人聊）
    emotion = state["emotion"]
    emotion_scores = {
        "开心": 0.6,
        "兴奋": 0.8,
        "平静": 0.3,
        "有点低落": 0.7,  # 低落时反而想找人
        "很低落": 0.9,
        "焦虑": 0.8,
        "无聊": 0.7,
        "累": 0.2
    }
    emotion_score = emotion_scores.get(emotion, 0.5)
    
    # 可用性
    availability = state["availability"]
    if availability == "busy":
        availability_score = 0.1
    elif availability == "away":
        availability_score = 0.3
    else:
        availability_score = 1.0
    
    state_factor = 0.7 * emotion_score + 0.3 * availability_score
    
    return state_factor

def get_personality_proactivity(agent_id):
    """
    人格因子：这个Agent天生多主动
    
    从soul.md中提取，固定值
    """
    
    # 林知夏：不太主动（核心恐惧：成为别人的负担）
    personality_map = {
        "lin_zhixia": 0.6,
        "ajie": 1.2,
        "xiaoyue": 1.5
    }
    
    return personality_map.get(agent_id, 1.0)
```


### 4.3 消息等待窗口检测（修复Rank #19问题）

**问题：** 原设计未指定如何检测用户"正在输入但还没发出"。

**解决方案：typing状态检测 + 智能等待**

```python
def should_wait_for_user_typing(user_id: str) -> Tuple[bool, int]:
    """
    检测是否应该等待用户输入
    
    Returns:
        (should_wait, wait_seconds)
    """
    
    # 获取用户typing状态
    typing_state = get_user_typing_state(user_id)
    
    if not typing_state["is_typing"]:
        return False, 0
    
    # 计算等待时长
    typing_duration = (now() - typing_state["started_at"]).seconds
    
    # 等待策略
    if typing_duration < 10:
        # 刚开始打字，等久一点
        wait_time = 120
    elif typing_duration < 30:
        # 打了一会儿，等短一点
        wait_time = 60
    elif typing_duration < 120:
        # 打了很久还没发，等30秒
        wait_time = 30
    else:
        # 超过2分钟还在打，判定为"想说但说不出来"
        # Agent可以先回复，打破僵局
        return False, 0
    
    return True, wait_time
```

**typing状态数据结构：**

```python
class TypingState:
    user_id: str
    is_typing: bool
    started_at: datetime
    last_activity: datetime
    text_length_estimate: int  # 根据typing事件频率估计
```

### 4.4 悬念队列遗忘机制（修复Cluster C问题）

**问题：** 使用真随机导致测试不可行。

**解决方案：确定性伪随机**

```python
def check_pending_item_recall(pending_item, agent_id, user_id):
    """
    检查是否会遗忘这个待办事项
    
    使用确定性伪随机保证可测试性
    """
    
    # 计算遗忘概率
    base_forget_prob = 0.1
    
    # 时间跨度影响
    days_elapsed = (now() - pending_item["created"]).days
    time_penalty = min(days_elapsed * 0.05, 0.3)
    
    # 重要程度影响
    importance_factor = 1 - pending_item["weight"]
    
    # 关系亲密度影响
    closeness = get_relationship_closeness(agent_id, user_id)
    relationship_factor = 1 - closeness * 0.5
    
    # 最终遗忘概率
    forget_prob = base_forget_prob + time_penalty * importance_factor * relationship_factor
    forget_prob = min(forget_prob, 0.8)  # 最多80%遗忘概率
    
    # 确定性伪随机判定
    seed = f"{agent_id}_{user_id}_{pending_item['id']}_{now().date().isoformat()}"
    random_value = deterministic_random(seed)
    
    if random_value < forget_prob:
        return "forgotten"
    else:
        return "recalled"

def deterministic_random(seed: str) -> float:
    """
    确定性伪随机生成器
    
    相同seed永远返回相同值，保证测试可重现
    """
    import hashlib
    hash_bytes = hashlib.sha256(seed.encode()).digest()
    # 取前8字节转为浮点数
    int_value = int.from_bytes(hash_bytes[:8], 'big')
    return (int_value % 1000000) / 1000000.0
```

---

## 5. 有限视角和认知地图系统（修复Rank #7问题）

### 5.1 World State vs Cognitive Map同步协议

**核心原则：**
- **World State**：客观真相，上帝视角，存储在PostgreSQL
- **Cognitive Map**：主观认知，Agent视角，存储在Agent自己的JSON文件

**信息流动规则：**

```
World State（真相）
    ↓（信息传递事件）
认知地图更新协议
    ↓
Agent的认知地图（他以为的真相）
```

### 5.2 信息传递事件类型

```python
class InformationPropagationEvent:
    event_id: str
    event_type: str  # "told_directly" | "observed" | "hearsay" | "inferred"
    source_entity: str
    target_agent: str
    content: dict
    information_depth: int  # 传递链深度
    timestamp: datetime
    propagation_delay: int  # 传播延迟（秒）
```

**传播延迟规则：**

```python
def calculate_propagation_delay(event_type, information_depth):
    """
    计算信息传播延迟
    
    模拟真实世界中信息不是瞬间到达的
    """
    
    base_delays = {
        "told_directly": 0,      # 当面说，立刻知道
        "observed": 10,          # 看到朋友圈，10秒后更新认知
        "hearsay": 180,          # 别人转述，3分钟后更新（模拟Agent间通信）
        "inferred": 300          # 自己推断，5分钟后固化到认知地图
    }
    
    base = base_delays.get(event_type, 60)
    
    # 传递链越深，延迟越大
    depth_multiplier = 1 + information_depth * 0.5
    
    return int(base * depth_multiplier)
```

### 5.3 信念冲突解决协议

当Agent接收到与现有信念冲突的信息时：

```python
def resolve_belief_conflict(agent_id, new_belief, existing_belief):
    """
    解决信念冲突
    
    规则：
    1. 信息深度更浅的优先（亲眼所见 > 别人说）
    2. 来源可信度更高的优先
    3. 时间更新的优先
    4. 保留冲突记录，不直接覆盖
    """
    
    # 计算新旧信念的可信度分数
    new_score = calculate_belief_credibility(new_belief)
    existing_score = calculate_belief_credibility(existing_belief)
    
    if new_score > existing_score * 1.5:
        # 新信念明显更可信，更新
        existing_belief["status"] = "contradicted"
        existing_belief["contradicted_by"] = new_belief["belief_id"]
        new_belief["status"] = "active"
        return "updated"
    
    elif new_score > existing_score:
        # 新信念稍微更可信，但保留疑问
        existing_belief["confidence"] *= 0.7
        new_belief["status"] = "uncertain"
        new_belief["conflicts_with"] = existing_belief["belief_id"]
        return "uncertain"
    
    else:
        # 旧信念更可信，拒绝新信息
        new_belief["status"] = "rejected"
        new_belief["reason"] = "conflicts_with_trusted_belief"
        return "rejected"

def calculate_belief_credibility(belief):
    """
    计算信念可信度
    """
    score = belief["confidence"]
    
    # 信息深度惩罚
    score *= (0.9 ** belief["information_depth"])
    
    # 来源可信度
    source_trust = {
        "firsthand": 1.0,
        "told_directly": 0.8,
        "observed": 0.7,
        "hearsay": 0.4,
        "inferred": 0.6
    }
    score *= source_trust.get(belief["source"], 0.5)
    
    # 时间衰减（信息越旧越不可信）
    days_old = (now() - belief["timestamp"]).days
    if days_old > 30:
        score *= 0.8
    if days_old > 90:
        score *= 0.6
    
    return score
```

### 5.4 认知地图更新事件总线

**架构：**

```
World State 变化
    ↓
Event Generator（判断哪些Agent应该知道）
    ↓
Redis Pub/Sub（agent:updates channel）
    ↓
Agent Cognitive Map Worker（异步更新）
    ↓
Cognitive Map JSON 更新
```

**去重协议（修复Cluster B问题）：**

```python
class CognitiveMapUpdateDeduplicator:
    """
    认知地图更新去重器
    
    防止同一信息通过不同渠道重复传播造成混乱
    """
    
    def __init__(self, agent_id):
        self.agent_id = agent_id
        self.pending_updates = {}  # {content_hash: update}
        self.dedup_window = 300    # 5分钟去重窗口
    
    def should_process_update(self, update):
        """
        判断是否应该处理这次更新
        """
        content_hash = self.hash_update_content(update)
        
        if content_hash in self.pending_updates:
            existing = self.pending_updates[content_hash]
            
            # 如果已有更新还在窗口内，比较信息质量
            if (now() - existing["timestamp"]).seconds < self.dedup_window:
                if update["information_depth"] < existing["information_depth"]:
                    # 新更新信息质量更好，替换
                    self.pending_updates[content_hash] = update
                    return True
                else:
                    # 新更新信息质量不如已有的，丢弃
                    return False
        
        # 新信息，接受
        self.pending_updates[content_hash] = update
        return True
    
    def hash_update_content(self, update):
        """
        计算更新内容的哈希值
        
        相同本质内容（不管来源）应该得到相同hash
        """
        import hashlib
        
        # 提取核心内容要素
        core = {
            "entity": update["content"].get("entity_id"),
            "fact": update["content"].get("fact_type"),
            "value": str(update["content"].get("value"))
        }
        
        content_str = json.dumps(core, sort_keys=True)
        return hashlib.md5(content_str.encode()).hexdigest()
```

