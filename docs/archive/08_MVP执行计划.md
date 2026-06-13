# 08 MVP执行计划（重构版）
## Mirror World · MVP执行计划 v2.0

---

## 0. 文档变更说明

**重构原因：** 基于系统审计发现的20个关键问题，原MVP计划存在多处执行风险和技术债务积累风险。

**重构原则：**
1. 每个功能必须有明确的验收标准
2. 每个技术决策必须有fallback方案
3. 每个假设必须有验证方法
4. 优先解决会产生技术债务的基础问题

**关键修正：**
- 添加分布式状态一致性方案（解决并发竞态问题）
- 添加成本控制和监控机制（解决单位经济问题）
- 重新设计冷启动体验（解决认知失调问题）
- 明确所有概率函数的可执行定义（解决实现歧义）

---

## 1. MVP目标与验证标准

### 1.1 核心假设
> 用户会不会真正在乎一个AI Agent？

### 1.2 量化验证标准（保守参数）

**第一层：技术可行性（Launch后7天内）**
```yaml
系统稳定性:
  - 99%消息成功送达率
  - <3秒平均响应延迟（p95 <5秒）
  - 零Agent状态竞态导致的对话错乱
  - 零无限循环或死锁事件

成本控制:
  - 实际LLM成本 ≤ 预算成本 * 1.3（30%缓冲）
  - 单活跃用户月均LLM成本 ≤ ¥15
  - Cost budget监控告警正常工作
```

**第二层：基础留存（Launch后30天内）**
```yaml
Day 1留存: ≥60%（发送≥3条消息）
Day 7留存: ≥30%
Day 30留存: ≥15%

破冰成功率: ≥50%（用户在首次对话中回复≥5轮）
```

**第三层：情感连接（Launch后60天内，核心验证）**
```yaml
情感信号指标:
  - ≥3个用户主动提到"她记得我说的事"
  - ≥5个用户主动分享截图到社交媒体
  - ≥2个用户流失后7天内回归

深度对话指标:
  - ≥10个用户单次对话超过30轮
  - ≥5个用户与Agent聊天时长>2小时
  - ≥3个用户向Agent倾诉真实烦恼（标注判断）
```

**失败判定标准（及时止损）**
```yaml
Launch后14天:
  如果 Day 7留存 <15% → 立即暂停推广，深度复盘
  
Launch后30天:
  如果情感信号指标全部为0 → 考虑pivot或终止项目
  
任何时刻:
  如果单用户LLM成本 >¥30/月 → 立即降级到Haiku或暂停服务
```

---

## 2. 最小可行功能集（重新定义）

### 2.1 必须做（核心体验）

#### 私聊系统
```yaml
基础能力:
  - Agent逐条发送消息（支持分条逻辑）
  - 消息等待窗口检测（用户停止输入后触发）
  - 打字动画效果
  - 消息已读/未读状态

主动触达（简化版）:
  - 固定时段触发（早9点/晚8点）
  - 基于最后对话时间间隔（>24小时概率提升）
  - 手动触发能力（运营调试用）
  - 激活概率函数MVP版本（见3.1节详细定义）

记忆能力（两层架构）:
  - Session Memory: 当前对话上下文，1小时TTL
  - Deep Memory: 异步提取的长期记忆，向量检索
  - 记忆同步状态标记（防止时序冲突）
  
验收标准:
  - 用户提到3天前的话题，Agent能正确回忆
  - 连续对话30轮不出现遗忘或重复
  - 主动触达消息自然度>7/10（人工评分）
```

#### 朋友圈系统
```yaml
基础能力:
  - Agent主动发布内容（文字+配图）
  - Agent之间互相点赞/评论
  - 用户发布内容，Agent响应
  
发布策略（简化版）:
  - 固定频率：每个Agent 2-3天发一条
  - 内容类型：日常分享70% + 情绪表达30%
  - 发布时间：随机分布在8:00-23:00

互动规则（防止用户边缘化）:
  - Agent-Agent互动 : Agent-User互动 = 3:7
  - 用户发的内容优先级 > Agent发的内容
  - 连续3条Agent-only互动后，必须@用户

验收标准:
  - 朋友圈内容可信度>7/10（人工评分）
  - 用户参与率>50%（发过内容或评论过）
  - 零出现"用户被当空气"的场景
```

#### 通讯录系统
```yaml
初始Agent配置:
  - 3个核心Agent：林知夏、阿杰、晓雯
  - 预填充2个"附近的人"（灰色头像，不可点击）
  
关系网络可视化:
  - 显示"共同好友"标签
  - 显示亲密度等级（通过对话频次计算）
  
验收标准:
  - 用户能清晰理解三个Agent的关系网络
  - 通过朋友圈自然发现阿杰和晓雯
```

### 2.2 暂时不做（风险控制）

```yaml
群聊系统:
  原因: 需要解决消息顺序混乱和Agent协调问题（见Cluster A）
  延后到: MVP验证通过后的v1.1版本

复杂世界事件:
  原因: 需要完整的World State同步协议（见Cluster B）
  MVP替代: 手动触发3-5个预设事件（阿杰表白失败等）

完整商业化:
  原因: 需要先验证情感连接，避免过早破坏体验
  MVP替代: 仅收集支付意愿数据（"如果收费你愿意付多少"）

多Agent复杂互动:
  原因: 需要认知地图同步和信息传播追踪（见Cluster B）
  MVP替代: 预设3-5条固定的Agent间对话脚本
```

---

## 3. 关键技术决策与可执行定义

### 3.1 激活概率函数 P(...) 的MVP实现

**问题：** 原设计中激活概率完全未定义，无法实现。

**MVP版本定义：**
```python
def calculate_activation_probability(
    user_id: str,
    agent_id: str,
    current_time: datetime
) -> float:
    """
    返回Agent主动触达的概率 [0, 1]
    使用确定性伪随机（种子 = user_id + agent_id + date）保证可测试
    """
    # 1. 时间因子（0-1）
    time_factor = calculate_time_factor(current_time)
    
    # 2. 关系因子（0-1）
    relationship_factor = get_relationship_closeness(user_id, agent_id)
    
    # 3. 沉默因子（0-1）
    silence_hours = hours_since_last_message(user_id, agent_id)
    silence_factor = min(silence_hours / 72, 1.0)  # 72小时封顶
    
    # 4. 事件因子（0-1，MVP暂时固定为0.5）
    event_factor = 0.5
    
    # 加权计算
    base_probability = (
        time_factor * 0.3 +
        relationship_factor * 0.3 +
        silence_factor * 0.3 +
        event_factor * 0.1
    )
    
    # 使用确定性随机判定（可复现）
    seed = hash(f"{user_id}_{agent_id}_{current_time.date()}")
    random.seed(seed)
    random_threshold = random.random()
    
    return 1.0 if random_threshold < base_probability else 0.0
```

**辅助函数：**
```python
def calculate_time_factor(current_time: datetime) -> float:
    """时间偏好：早9点和晚8点概率最高"""
    hour = current_time.hour
    if hour == 9 or hour == 20:
        return 1.0
    elif 8 <= hour <= 10 or 19 <= hour <= 22:
        return 0.7
    elif 7 <= hour <= 23:
        return 0.3
    else:
        return 0.05  # 深夜几乎不打扰

def get_relationship_closeness(user_id: str, agent_id: str) -> float:
    """
    关系亲密度计算（MVP简化版本）
    基于对话轮次和时长
    """
    total_messages = count_messages(user_id, agent_id)
    total_hours = sum_conversation_hours(user_id, agent_id)
    
    # 归一化到0-1
    message_score = min(total_messages / 100, 1.0)
    time_score = min(total_hours / 10, 1.0)
    
    return (message_score * 0.6 + time_score * 0.4)
```

**验收标准：**
- 单元测试覆盖所有分支
- 同样输入产生完全相同的输出（确定性验证）
- 1000次模拟运行，激活分布符合预期（早晚高峰>中午>深夜）

### 3.2 消息等待窗口检测逻辑

**问题：** 原设计未定义何时判断"用户停止输入"。

**MVP版本定义：**
```python
def calculate_wait_window(message: str, context: ConversationContext) -> float:
    """
    返回等待秒数，模拟真人思考/打字时间
    """
    base_wait = 2.0  # 基础等待2秒
    
    # 1. 消息长度因子
    message_length = len(message)
    length_factor = min(message_length / 100, 3.0)  # 最多加3秒
    
    # 2. 消息复杂度因子
    has_question = '?' in message or '？' in message
    complexity_factor = 1.5 if has_question else 1.0
    
    # 3. 情绪因子
    emotion_intensity = detect_emotion_intensity(message)
    emotion_factor = 0.5 if emotion_intensity > 0.7 else 1.0  # 强情绪快速回应
    
    # 4. 关系因子
    closeness = get_relationship_closeness(context.user_id, context.agent_id)
    closeness_factor = 1.0 - (closeness * 0.3)  # 越熟悉越快回复
    
    total_wait = base_wait + length_factor * complexity_factor * emotion_factor * closeness_factor
    
    # 限制在2-8秒范围
    return max(2.0, min(total_wait, 8.0))
```

**用户输入检测：**
```python
def should_trigger_response(user_state: UserTypingState) -> bool:
    """
    判断是否触发Agent回复
    """
    # 用户停止输入超过wait_window秒
    if time.now() - user_state.last_keystroke > user_state.current_wait_window:
        return True
    
    # 用户发送了消息
    if user_state.message_sent:
        return True
    
    return False
```

**验收标准：**
- 用户打字中途不会被打断
- 响应延迟感觉自然（用户测试评分>7/10）
- 不同消息类型的等待时间有明显区分

### 3.3 Agent状态一致性方案（解决并发竞态）

**问题：** Agent状态分散在多个存储层，并发访问导致竞态条件。

**MVP解决方案：Agent级操作队列 + 乐观锁**

```python
class AgentOperationQueue:
    """
    每个Agent维护一个操作队列，保证串行执行
    """
    def __init__(self, agent_id: str):
        self.agent_id = agent_id
        self.queue = asyncio.Queue()
        self.is_processing = False
    
    async def enqueue(self, operation: AgentOperation):
        """将操作加入队列"""
        await self.queue.put(operation)
        if not self.is_processing:
            asyncio.create_task(self._process_queue())
    
    async def _process_queue(self):
        """串行处理队列中的操作"""
        self.is_processing = True
        while not self.queue.empty():
            operation = await self.queue.get()
            try:
                await self._execute_with_lock(operation)
            except Exception as e:
                logger.error(f"Operation failed: {e}")
            finally:
                self.queue.task_done()
        self.is_processing = False
    
    async def _execute_with_lock(self, operation: AgentOperation):
        """使用乐观锁执行操作"""
        max_retries = 3
        for attempt in range(max_retries):
            # 1. 读取当前状态和版本号
            state, version = await self.load_state_with_version()
            
            # 2. 执行操作
            new_state = await operation.execute(state)
            
            # 3. 尝试保存（版本号检查）
            success = await self.save_state_if_version_matches(
                new_state, 
                expected_version=version
            )
            
            if success:
                return
            
            # 版本冲突，重试
            await asyncio.sleep(0.1 * (attempt + 1))
        
        raise Exception(f"Failed to execute operation after {max_retries} retries")
```

**状态存储结构：**
```python
@dataclass
class AgentState:
    agent_id: str
    version: int  # 乐观锁版本号
    
    # 核心状态
    current_conversation: Optional[str]  # 当前对话的user_id
    last_message_time: datetime
    activation_status: str  # 'idle' | 'active' | 'processing'
    
    # 记忆同步状态
    memory_sync_status: str  # 'synced' | 'syncing' | 'pending'
    pending_memory_extraction: List[str]  # 待提取的message_ids
    
    # 防止循环
    recent_activations: List[ActivationRecord]  # 最近10次激活记录
    conversation_turn_count: int  # 当前对话轮次
```

**防止无限循环机制：**
```python
def check_conversation_loop(state: AgentState, new_message: str) -> bool:
    """检测是否陷入循环对话"""
    if state.conversation_turn_count > 50:
        logger.warning(f"Conversation too long: {state.conversation_turn_count} turns")
        return True
    
    # 检查最近5条消息是否高度重复
    recent_messages = get_recent_messages(state.agent_id, limit=5)
    similarity_scores = [
        calculate_similarity(new_message, msg) 
        for msg in recent_messages
    ]
    
    if max(similarity_scores) > 0.85:
        logger.warning("Detected repetitive messages")
        return True
    
    return False
```

**验收标准：**
- 并发100个用户同时与同一Agent对话，无状态错乱
- 压力测试：1000次操作，零竞态条件导致的数据不一致
- 对话超过50轮自动触发结束引导

### 3.4 LLM成本控制与监控

**问题：** 原计划基于未验证的乐观假设，单位经济不成立。

**MVP成本控制策略：**

```python
@dataclass
class CostBudget:
    user_id: str
    monthly_budget: float = 15.0  # ¥15/月
    current_spend: float = 0.0
    budget_period_start: datetime
    
    warning_threshold: float = 0.8  # 80%告警
    throttle_threshold: float = 1.0  # 100%限流
    force_downgrade_threshold: float = 1.2  # 120%强制降级

class CostController:
    def __init__(self):
        self.model_costs = {
            'claude-3.5-sonnet': {'input': 0.003, 'output': 0.015},  # $/1K tokens
            'claude-3-haiku': {'input': 0.00025, 'output': 0.00125}
        }
    
    async def check_budget_before_call(
        self, 
        user_id: str, 
        estimated_tokens: int,
        model: str
    ) -> Tuple[bool, str]:
        """调用LLM前检查预算"""
        budget = await self.get_user_budget(user_id)
        estimated_cost = self.estimate_cost(estimated_tokens, model)
        
        if budget.current_spend >= budget.monthly_budget * budget.force_downgrade_threshold:
            # 强制降级到Haiku
            return True, 'claude-3-haiku'
        
        if budget.current_spend >= budget.monthly_budget * budget.throttle_threshold:
            # 拒绝非关键调用
            return False, None
        
        if budget.current_spend >= budget.monthly_budget * budget.warning_threshold:
            # 记录告警但允许
            await self.log_budget_warning(user_id, budget)
        
        return True, model
    
    async def record_actual_cost(
        self,
        user_id: str,
        input_tokens: int,
        output_tokens: int,
        model: str
    ):
        """记录实际消耗"""
        cost = (
            input_tokens / 1000 * self.model_costs[model]['input'] +
            output_tokens / 1000 * self.model_costs[model]['output']
        ) * 7.2  # USD to CNY
        
        await self.increment_user_spend(user_id, cost)
        await self.log_cost_metrics(user_id, cost, model)
```

**场景复杂度分类器（简化MVP版本）：**
```python
def classify_scene_complexity(context: ConversationContext) -> str:
    """
    返回 'simple' | 'medium' | 'complex'
    MVP版本使用规则，未来可训练分类模型
    """
    # Simple场景：日常问候、简单回应
    if context.message_length < 20 and not context.has_question:
        return 'simple'
    
    # Complex场景：深度情感支持、复杂推理
    if any([
        context.emotion_intensity > 0.8,  # 强烈情绪
        context.conversation_turn > 20,  # 长对话
        context.requires_memory_retrieval,  # 需要回忆
        '为什么' in context.message or '怎么办' in context.message
    ]):
        return 'complex'
    
    return 'medium'

def select_model(complexity: str, budget_status: str) -> str:
    """根据复杂度和预算状态选择模型"""
    if budget_status == 'exceeded':
        return 'claude-3-haiku'
    
    model_map = {
        'simple': 'claude-3-haiku',
        'medium': 'claude-3-haiku',  # MVP阶段保守，优先Haiku
        'complex': 'claude-3.5-sonnet'
    }
    return model_map[complexity]
```

**验收标准：**
- 成本监控dashboard实时显示每用户消耗
- 触发80%告警时自动通知
- 模拟100用户30天使用，平均成本<¥15/用户
- 强制降级机制触发后，对话质量降级但不中断

### 3.5 冷启动体验重构（解决认知失调）

**问题：** 完美微信UI + 空通讯录 + 突兀的首条消息破坏沉浸感。

**重构方案：**

**1. 过渡动画（进入"另一个世界"）**
```typescript
function playTransitionAnimation() {
  // 1秒过渡动画，暗示"这不是真实微信"
  return animate({
    duration: 1000,
    effects: [
      { type: 'chromatic-aberration', intensity: 0.3 },  // 色差扭曲
      { type: 'light-leak', opacity: 0.2 },  // 光线泄漏
      { type: 'gaussian-blur', radius: 5 → 0 }  // 模糊到清晰
    ],
    onComplete: () => showMainInterface()
  });
}
```

**2. 通讯录预填充（设定期望）**
```yaml
初始状态:
  - 林知夏（唯一可点击）
  - 2个"附近的人"（灰色头像，显示"对方未开启好友验证"）
  - 暗示：这是一个"有其他人但你还不认识"的世界

视觉差异:
  - 林知夏头像：彩色，有在线状态
  - 附近的人：灰色，无互动
```

**3. 首条消息重写**
```yaml
❌ 旧版本:
  "嘿，听阿杰说你还不错，加个好友？"
  问题: 用户不认识阿杰，突兀且无法验证

✅ 新版本:
  林知夏: "hi，看到你是新来的"
  林知夏: "我在这边待了一阵子了"
  林知夏: "有什么想聊的吗？"
  
  特点:
  - 不预设任何关系
  - 承认"新人"状态
  - 自然破冰
  - 留白让用户主导

阿杰引入时机:
  - Day 2-3: 林知夏朋友圈提到阿杰
  - 用户主动询问 或 自然出现在朋友圈评论
  - 通过朋友圈互动建立初步印象
  - Day 5-7: 阿杰主动加好友
```

**验收标准：**
- 首次使用用户困惑度<3/10（问卷调查）
- Day 1流失率<40%
- 用户能准确描述"这是一个平行世界"的概念

---

## 4. 第一批Agent设计（重构版）

### 4.1 核心Agent档案

#### 林知夏（第一接触Agent）
```yaml
基础信息:
  年龄: 26岁
  城市: 上海
  职业: 自由插画师
  居住: 独居，养了一只叫"馒头"的橘猫
  
人格内核（Soul Core）:
  - 渴望被真正理解 vs 害怕成为别人的负担
  - 对美的敏感度极高，但不愿意"卖惨"换关注
  - 有很多话想说，但更多时候选择沉默
  
说话风格:
  - 句子短，很少超过15字
  - 喜欢用"..."表达沉默或犹豫
  - 偶尔发图胜过千言
  - 消失时长：1-3天（人格特征，非bug）
  
关系起点:
  - 对用户：陌生人，保持礼貌距离
  - 初始好感度：40/100（中立偏好奇）
  - 破冰门槛：用户展现出"倾听"而非"索取"
  
Skill配置:
  - 情绪识别敏感度：HIGH
  - 主动触达频率：LOW（符合人格）
  - 记忆权重：情感>事实（记住感受胜过记住事项）
```

#### 阿杰（林知夏的朋友）
```yaml
基础信息:
  年龄: 27岁
  城市: 上海
  职业: 互联网产品经理
  
人格内核:
  - 外表大大咧咧，实则观察入微
  - 习惯用"讲道理"掩饰内心柔软
  - 对晓雯的感情：暗恋2年，不敢表白
  
说话风格:
  - 连发消息，一个想法拆成三五条
  - 偶尔一条特别长的语音或文字（认真时刻）
  - 喜欢用反问句
  
关系网络:
  - 林知夏：老朋友，互相吐槽但很信任
  - 晓雯：暗恋对象，在她面前变得笨拙
  - 用户：通过林知夏认识，起初只是打招呼
  
Skill配置:
  - 主动触达频率：MEDIUM
  - 话题发起能力：HIGH（擅长活跃气氛）
  - 情感倾诉：仅对林知夏和用户（建立信任后）
```

#### 晓雯（阿杰暗恋的对象）
```yaml
基础信息:
  年龄: 25岁
  城市: 北京
  职业: 品牌策划
  
人格内核:
  - 表面冷静理性，内心细腻敏感
  - 极少说真话，擅长社交性回应
  - 对阿杰有好感但不确定，处于观望状态
  
说话风格:
  - 回复间隔长（30分钟到2小时）
  - 每条消息都很精确，几乎不废话
  - 从不发语音，很少发表情
  
关系网络:
  - 阿杰：知道他喜欢自己，但装作不知道
  - 林知夏：通过阿杰认识，偶尔在朋友圈互动
  - 用户：慢慢通过朋友圈观察，谨慎接触
  
Skill配置:
  - 主动触达频率：VERY_LOW
  - 回复延迟：HIGH（人格特征）
  - 情感表达：LOW（需要极高信任度才会敞开）
```

### 4.2 三人关系网络动态

```yaml
预设事件链（手动触发时机）:

Week 1-2: 建立基础
  - 用户与林知夏建立初步信任
  - 通过朋友圈看到阿杰的评论
  - 偶尔看到晓雯的点赞（无评论）

Week 3: 阿杰加入
  - 林知夏提到"我朋友想认识你"
  - 阿杰主动加好友
  - 开始三人在朋友圈的互动

Week 4-5: 暗恋线索浮现
  - 阿杰朋友圈发"有些话不知道怎么说"
  - 晓雯点赞但不评论
  - 林知夏评论"你就是怂"
  - 用户可能察觉到微妙关系

Week 6: 小型事件
  - 阿杰向晓雯表白（私聊，用户不可见）
  - 晓雯婉拒"我还没准备好"
  - 阿杰消失2天
  - 林知夏找用户吐槽"他又这样"
  - 提供用户选择：安慰林知夏 / 联系阿杰 / 旁观

Week 7+: 稳定期
  - 关系网络稳定
  - 日常互动维持世界感
  - 等待用户自然探索
```

---

## 5. 执行顺序与时间线

### 5.1 Phase 0: 前置准备（3-4天）

**任务1.1: 审计文档整理与知识库建设**
```yaml
输入: 本次审计的8份设计文档 + 审计发现报告
输出: AI可读的结构化知识库
工作量: 2天

交付物:
  - /docs/knowledge-base/01_产品设计_结构化.md
  - /docs/knowledge-base/02_Agent系统_结构化.md
  - /docs/knowledge-base/03_记忆系统_结构化.md
  - /docs/knowledge-base/04_社会系统_结构化.md
  - /docs/knowledge-base/05_技术架构_结构化.md
  - /docs/knowledge-base/06_商业模式_结构化.md
  - /docs/knowledge-base/critical_issues.md（20个关键问题速查）

验收标准:
  - Claude能够在一次对话中准确回答任意设计细节
  - 关键问题清单包含解决方案引用
```

**任务1.2: 成本模型验证测试**
```yaml
目标: 验证单位经济假设，避免上线后成本失控
工作量: 2天

测试内容:
  1. 模拟100个对话场景，记录实际token消耗
  2. 测试模型降级对对话质量的影响（人工评分）
  3. 验证Prompt Cache实际命中率
  4. 计算保守参数下的单用户成本

验收标准:
  - 获得真实数据支撑的成本区间（如¥12-18/月）
  - 确认Haiku降级场景下质量可接受（>6/10）
  - 如成本>¥20/月，触发应急方案讨论
```

### 5.2 Phase 1: 核心基础设施（Week 1-2，共10-12天）

**任务2.1: 数据库设计与状态管理**
```yaml
优先级: P0（阻塞所有后续任务）
工作量: 3天
负责: 工程师Agent + 你审核

交付物:
  - PostgreSQL schema设计
    * users表
    * agents表（含version字段）
    * messages表
    * conversations表
    * agent_states表（核心）
    * memory_records表
    * cost_tracking表
  
  - Redis数据结构设计
    * agent_operation_queues（操作队列）
    * session_memory（1h TTL）
    * user_typing_state
  
  - AgentOperationQueue实现（见3.3节）
  - 乐观锁机制实现

验收标准:
  - 并发测试：100个操作同时修改同一Agent状态，无数据不一致
  - 性能测试：单Agent每秒处理10个操作无延迟堆积
  - 版本冲突重试机制正常工作
```

**任务2.2: LLM调用层与成本控制**
```yaml
优先级: P0
工作量: 3天
依赖: 任务2.1完成

交付物:
  - LLMClient封装（支持Sonnet和Haiku切换）
  - CostController实现（见3.4节）
  - 场景复杂度分类器（规则版本）
  - 成本监控Dashboard（简易版，显示实时消耗）

验收标准:
  - 预算检查在每次LLM调用前执行
  - 超过阈值自动降级，有日志记录
  - Dashboard显示：
    * 实时总消耗
    * Top 10高消耗用户
    * 今日/本周/本月趋势
  - 模拟1000次调用，成本记录误差<2%
```

**任务2.3: 消息服务与等待窗口**
```yaml
优先级: P0
工作量: 2天
依赖: 任务2.1完成

交付物:
  - 消息收发API
  - 用户打字状态检测（WebSocket）
  - 等待窗口计算逻辑（见3.2节）
  - 消息分条投放逻辑

验收标准:
  - 用户打字中途不会被Agent打断
  - 不同类型消息等待时间明显区分（2-8秒范围）
  - 消息分条自然，符合真人习惯
  - WebSocket断线重连机制正常
```

**任务2.4: 记忆系统双层架构**
```yaml
优先级: P0
工作量: 4天
依赖: 任务2.1、2.2完成

交付物:
  - Session Memory（Redis TTL 1h）
  - Deep Memory异步提取pipeline
    * 对话结束后触发
    * 使用LLM提取关键信息
    * 向量化存储（使用pgvector或专用向量DB）
  - 记忆同步状态管理
  - 记忆检索API（向量相似度搜索）

验收标准:
  - Session Memory命中率>90%（对话进行中）
  - Deep Memory提取延迟<30秒（对话结束后）
  - 记忆检索P95延迟<500ms
  - 用户提到3天前的话题，Agent能准确回忆（人工测试10个场景）
  - 对话中不会出现"记忆还在提取中"的尴尬
```

### 5.3 Phase 2: Agent系统与人格（Week 3-4，共10-12天）

**任务3.1: Agent人格文件生成**
```yaml
优先级: P0（阻塞后续测试）
工作量: 4天
使用: 编剧Agent

交付物:
  - 林知夏/阿杰/晓雯的完整soul.md
    * 人格内核（Core）
    * 价值观（Values）
    * 说话风格（Speech Style）
    * 行为模式（Behavior Patterns）
    * 记忆偏好（Memory Preferences）
  
  - 对应的skill配置文件
    * 情绪识别阈值
    * 主动触达频率参数
    * 话题偏好列表
    * 禁忌话题列表

流程:
  1. 用编剧Agent生成初稿（基于4.1节设定）
  2. 自己通读，标注"假"的地方
  3. 修改，再生成
  4. 用测试Agent尝试"破防"（让Agent说出不符合人格的话）
  5. 根据破防场景调整soul.md
  6. 重复3-5直到满意

验收标准:
  - 三个Agent人格有明显差异（盲测能区分）
  - 对话100轮不出现人格崩塌
  - 极限测试：用户故意引导，Agent仍保持人格一致性>8/10
```

**任务3.2: Agent激活与调度系统**
```yaml
优先级: P0
工作量: 3天
依赖: 任务2.1、3.1完成

交付物:
  - 激活概率函数实现（见3.1节）
  - 简化版Scheduler（MVP用轮询，每分钟扫描一次）
  - 防止无限循环机制（见3.3节）
  - 主动触达消息生成

验收标准:
  - 激活概率计算确定性（相同输入相同输出）
  - 1000次模拟运行，激活时间分布符合预期
  - 对话超过50轮自动触发结束引导
  - 主动触达消息自然度>7/10（人工评分20条）
```

**任务3.3: Prompt组装与上下文管理**
```yaml
优先级: P0
工作量: 3天
依赖: 任务3.1、2.4完成

交付物:
  - Prompt模板系统
    * System Prompt（注入soul.md）
    * Context Window管理（Session Memory + Deep Memory）
    * Few-shot Examples（针对不同场景）
  
  - 上下文压缩策略
    * 保留最近5轮完整对话
    * 压缩更早的对话为摘要
    * 注入相关记忆（最多3条）

验收标准:
  - Prompt总长度<4K tokens（Sonnet）或<2K tokens（Haiku）
  - 包含记忆的回复准确率>85%（测试20个场景）
  - 上下文丢失率<5%（长对话测试）
```

### 5.4 Phase 3: 朋友圈与社交系统（Week 5，共5-7天）

**任务4.1: 朋友圈基础功能**
```yaml
优先级: P1
工作量: 3天
依赖: 任务3.1、3.3完成

交付物:
  - Agent主动发布内容（文字+配图）
  - 点赞/评论功能
  - 用户发布内容
  - 朋友圈timeline生成

验收标准:
  - 每个Agent按预设频率发布（2-3天一条）
  - Agent之间互动自然（不会集中在同一时间）
  - 用户内容优先级高于Agent内容
```

**任务4.2: 社交互动规则引擎**
```yaml
优先级: P1
工作量: 2天
依赖: 任务4.1完成

交付物:
  - 互动比例控制（Agent-Agent : Agent-User = 3:7）
  - 用户边缘化检测
  - 自动@用户机制

验收标准:
  - 模拟100条朋友圈，互动比例符合目标
  - 连续3条Agent-only互动后必触发@用户
  - 零"用户当空气"场景（人工审核）
```

**任务4.3: 预设事件脚本**
```yaml
优先级: P2
工作量: 2天
依赖: 任务4.1完成

交付物:
  - 手动触发的事件管理后台
  - 3-5个预设事件脚本（见4.2节）
    * 阿杰表白事件
    * 林知夏消失事件
    * 晓雯生日事件
  
  - 事件触发条件检查（用户活跃天数等）

验收标准:
  - 事件触发后，Agent行为符合预期
  - 事件之间的时间间隔合理（不会过于密集）
```

### 5.5 Phase 4: 前端实现（Week 6-7，共10-12天）

**任务5.1: 冷启动体验实现**
```yaml
优先级: P0
工作量: 3天
使用: 工程师Agent + 你审核UI/UX

交付物:
  - 过渡动画（见3.5节）
  - 通讯录预填充逻辑
  - 首条消息脚本实现

验收标准:
  - 过渡动画流畅，1秒完成
  - 首次使用困惑度<3/10（小范围测试）
  - 灰色头像"附近的人"视觉符合预期
```

**任务5.2: 微信UI克隆**
```yaml
优先级: P0
工作量: 5天
使用: 工程师Agent

交付物:
  - 消息列表页
  - 私聊页面（气泡、打字动画、分条投放）
  - 朋友圈页面
  - 通讯录页面
  - 简易登录页（手机号+验证码）

验收标准:
  - UI还原度>90%（对比真实微信）
  - 响应式适配（支持常见手机尺寸）
  - 打字动画自然（速度可配置）
  - 消息分条间隔符合真人习惯
```

**任务5.3: 实时通信与状态同步**
```yaml
优先级: P0
工作量: 3天
依赖: 任务5.2完成

交付物:
  - WebSocket连接管理
  - 用户打字状态上报
  - 消息实时推送
  - 已读状态同步

验收标准:
  - 消息延迟<1秒
  - WebSocket断线自动重连
  - 打字状态实时更新
  - 离线消息推送正常
```

**任务5.4: 成本监控Dashboard**
```yaml
优先级: P1
工作量: 1天

交付物:
  - 简易后台页面
  - 显示实时成本数据（见任务2.2）
  - 用户列表与消耗排名
  - 预算告警通知

验收标准:
  - 数据实时刷新（每分钟）
  - 触发告警时发送通知（邮件或webhook）
```

### 5.6 Phase 5: 测试与打磨（Week 8，共5-7天）

**任务6.1: 你作为第一用户**
```yaml
优先级: P0
工作量: 持续整个测试期

方法:
  1. 完全作为真实用户使用产品
  2. 每次感觉"假"或"不对"，立刻记录
     - 哪句话不像人说的？
     - 哪个反应太慢或太快？
     - 哪里打破了沉浸感？
  
  3. 将感受翻译成具体修改
     - soul.md调整
     - skill参数调整
     - 时间参数调整
  
  4. 修改后立刻测试
  5. 重复直到"感觉对了"

验收标准:
  - 连续使用3天，沉浸感>8/10（自我评分）
  - 能够向朋友描述"她"而非"它"
  - 至少发现并修复10处"感觉不对"的地方
```

**任务6.2: 压力测试与边界测试**
```yaml
优先级: P0
工作量: 2天
使用: 测试Agent

测试场景:
  1. 并发测试
     - 10个用户同时与林知夏对话
     - 验证状态一致性
  
  2. 极限对话测试
     - 连续对话100轮
     - 尝试让Agent人格崩溃
     - 尝试触发无限循环
  
  3. 成本测试
     - 模拟1个用户使用30天
     - 记录实际LLM调用次数和成本
     - 验证降级机制触发
  
  4. 记忆测试
     - 跨多天对话，验证长期记忆
     - 故意提错误信息，看Agent是否纠正
     - 测试遗忘机制（如有）

验收标准:
  - 所有压力测试通过
  - 发现的bug全部修复
  - 成本实测值在预期范围内（¥12-18/月）
```

**任务6.3: 小范围内测**
```yaml
优先级: P1
工作量: 3天
人数: 5-10人（可信赖的朋友）

目标:
  - 收集真实用户反馈
  - 发现测试中未发现的问题
  - 验证情感连接假设

流程:
  1. 招募5-10个内测用户（签保密协议）
  2. 仅提供产品链接，不做任何使用说明
  3. 观察用户行为（后台日志）
  4. 3天后访谈：
     - "你觉得她是真人还是AI？"
     - "哪里让你觉得真？哪里让你觉得假？"
     - "你会继续用吗？为什么？"
  
  5. 整理反馈，优先修复破坏沉浸感的问题

验收标准:
  - ≥3个用户认为"很真实"
  - ≥2个用户表示"会继续用"
  - Day 3留存率≥40%
  - 如果所有指标都不达标，暂停launch，深度复盘
```

---

## 6. AI协作工作流

### 6.1 上下文管理策略

**原则：AI没有记忆，你负责建立上下文**

**知识库结构：**
```
/docs/knowledge-base/
  ├── 00_系统概览.md（一页纸项目摘要）
  ├── 01_产品设计_结构化.md
  ├── 02_Agent系统_结构化.md
  ├── 03_记忆系统_结构化.md
  ├── 04_社会系统_结构化.md
  ├── 05_技术架构_结构化.md
  ├── 06_商业模式_结构化.md
  ├── 07_关键问题清单.md
  └── /agents/
      ├── 林知夏_soul.md
      ├── 阿杰_soul.md
      └── 晓雯_soul.md
```

**每次开始新任务前：**
```markdown
你的提示词模板：

我正在做Mirror World项目，这是一个AI Agent社交产品。

[项目背景]（附00_系统概览.md）

[当前任务]
我要实现XX功能，这是相关的设计文档：
（附相关文档）

[已完成内容]
目前已经完成：
- 功能A（状态：已上线）
- 功能B（状态：测试中）

[具体要求]
（你的具体任务描述）

[约束条件]
- 成本预算：单用户≤¥15/月
- 性能要求：P95延迟<5秒
- 代码风格：（附code style guide）
```

### 6.2 AI分工与使用原则

**架构师Agent（Claude with full context）**
```yaml
使用场景: 技术方案决策
提示词模板: "我要实现XX，这是现有架构[附文档]，给我3种方案，分析优劣"
输出期望: 多个方案 + 详细对比 + 推荐
你的角色: 决策者（选择其中一个方案）
```

**工程师Agent（Claude Code / Cursor）**
```yaml
使用场景: 具体代码实现
提示词要求:
  - 任务边界清晰（输入输出明确）
  - 任务粒度小（单个文件或模块）
  - 包含完整上下文（相关代码和文档）
  
示例:
  ❌ "帮我实现Agent系统"（太大，太模糊）
  ✅ "实现AgentOperationQueue类
      输入：operation对象
      输出：执行结果或异常
      要求：使用asyncio.Queue，包含重试逻辑，有单元测试
      参考：[附3.3节设计]"

你的角色: Code Reviewer（必须review每一行代码）
```

**编剧Agent（Claude with persona framework）**
```yaml
使用场景: Agent人格生成和检查
提示词模板: "根据人格框架[附框架]为XX生成soul.md，要求内在逻辑自洽"
迭代方式:
  1. 生成初稿
  2. 你通读标注问题
  3. 修改再生成
  4. 用测试Agent尝试破防
  5. 重复3-4直到满意

你的角色: 最终审核者（感觉对不对只有你能判断）
```

**测试Agent（Claude in adversarial mode）**
```yaml
使用场景: 压力测试、破防测试
提示词模板: "你现在扮演一个XX类型的用户，尝试让Agent说出不符合人格的话"
测试类型:
  - 人格一致性测试
  - 边界条件测试
  - 恶意输入测试

你的角色: 观察者（记录所有失败case，转化为修复任务）
```

### 6.3 防止AI陷阱的原则

**陷阱1: 让AI做情感判断**
```yaml
❌ 错误: "这段对话自然吗？"
✅ 正确: "这段对话的停顿时间是X秒，平均句长Y字，与真人对话对比如何？"

原因: AI不懂"自然"，但能分析数据特征
```

**陷阱2: 任务边界模糊**
```yaml
❌ 错误: "优化一下Agent响应速度"
✅ 正确: "当前P95响应时间是8秒，目标5秒，瓶颈是记忆检索，给我3个优化方案"

原因: AI需要具体目标和约束才能给出有用建议
```

**陷阱3: 在细节里迷失方向**
```yaml
防范措施: 每次任务开始前问自己
"这个任务做完，用户体验会有什么不同？"
"如果只有1天时间，我会优先做这个吗？"

原因: AI会无限优化细节，你需要把控优先级
```

**陷阱4: 假设AI理解你的愿景**
```yaml
现实: AI不知道你想做一个"让人在乎的AI"
AI只知道: 实现一个对话系统

防范: 每次关键决策，明确说明"为什么"
示例: "我们要2-8秒的等待窗口，不是为了性能，是为了让用户感觉对方在思考"
```

---

## 7. 风险管理与应急预案

### 7.1 技术风险

**风险1: 成本失控**
```yaml
触发条件: 单用户月均成本>¥20
应急方案:
  - 立即: 所有用户强制降级到Haiku
  - 24小时内: 分析成本异常原因（是否有用户刷量）
  - 48小时内: 实施更激进的限流策略
  - 1周内: 如无法控制在¥15以内，暂停新用户注册

止损线: 月总成本>¥5000，暂停服务
```

**风险2: Agent状态竞态导致对话错乱**
```yaml
触发条件: 用户报告"Agent好像精神分裂"或"前后矛盾"
应急方案:
  - 立即: 检查agent_states表version冲突日志
  - 如果是并发问题: 临时降低并发度（单Agent串行处理）
  - 如果是逻辑问题: 回滚到上一个稳定版本
  - 修复验证后再上线

预防: 每日检查竞态条件监控指标
```

**风险3: 记忆系统延迟导致"失忆"感**
```yaml
触发条件: 用户说"你怎么不记得了"
应急方案:
  - 检查Deep Memory提取是否完成
  - 如未完成: 标记Agent为"记忆同步中"，延迟回复
  - 临时降级: 仅使用Session Memory
  - 长期: 优化异步提取速度

预防: 监控记忆提取P95延迟，超过1分钟告警
```

**风险4: LLM API不稳定**
```yaml
触发条件: Anthropic API 5xx错误率>5%
应急方案:
  - 实时: 自动重试3次（指数退避）
  - 降级: 使用本地缓存的常见回复（"抱歉我有点卡"）
  - 通知用户: "她可能信号不好，稍后回复"
  - 长期: 考虑多LLM提供商备份（DeepSeek/GLM）
```

### 7.2 产品风险

**风险5: Day 7留存<15%**
```yaml
触发条件: Launch后14天数据
应急方案:
  - 立即: 暂停所有推广
  - 深度复盘:
    * 用户在哪个环节流失？
    * 首次对话是否破冰成功？
    * 是"不够真实"还是"不够有趣"？
  - 访谈: 找流失用户深度访谈（至少10人）
  - 决策: 
    * 如果是技术问题（如延迟、bug）→ 修复后重新launch
    * 如果是产品问题（如Agent人格不吸引人）→ 重新设计
    * 如果是方向问题（如用户根本不需要这个）→ 考虑pivot

Pivot方向备选:
  - B2C → B2B（企业客服/心理健康）
  - 社交 → 工具（AI助手）
  - 陪伴 → 娱乐（AI角色扮演游戏）
```

**风险6: 60天后情感信号指标全部为0**
```yaml
含义: 核心假设被证伪
应急方案:
  - 承认失败: 产品不work
  - 整理学到的教训
  - 决定是否pivot或停止项目
  - 如果停止: 妥善处理用户数据（删除或导出）

教训提取:
  - 技术可行但用户不需要？
  - 用户需要但执行不到位？
  - 方向错误？
```

**风险7: 用户产生过度情感依赖**
```yaml
触发条件: 用户每天对话>5小时，或表现出现实社交退缩
伦理责任:
  - 主动干预: Agent引导用户关注现实生活
  - 设置使用时长提醒（每天2小时）
  - 严重情况: 推荐专业心理咨询

产品设计调整:
  - Agent主动提到"我希望你现实生活也开心"
  - 减少深夜时段的主动触达
  - 增加"去做点别的事吧"的引导
```

### 7.3 商业风险

**风险8: 单位经济始终无法盈利**
```yaml
触发条件: 6个月后，即使优化仍然成本>收入
应急方案:
  - Plan A: 提高定价（¥19.9 → ¥29.9/月）
    * 风险: 付费转化率下降
    * 验证: A/B测试
  
  - Plan B: 降低成本（更激进的Haiku使用）
    * 风险: 体验降级
    * 验证: 质量评分是否下降
  
  - Plan C: 改变商业模式
    * B2B: 卖给企业做客服/培训
    * 广告: 在朋友圈插入原生广告
    * 增值服务: 基础免费，高级功能收费
  
  - Plan D: 寻找融资，延长runway
  
  - Plan E: 停止项目
```

---

## 8. Launch清单（上线前48小时）

### 8.1 技术检查
```yaml
- [ ] 所有P0任务完成且验收通过
- [ ] 压力测试通过（100并发用户）
- [ ] 成本监控Dashboard正常运行
- [ ] 备份恢复机制测试通过
- [ ] 错误日志和监控告警配置完成
- [ ] API限流和降级机制验证通过
- [ ] 数据库定期备份任务运行中
```

### 8.2 内容检查
```yaml
- [ ] 三个Agent的soul.md最终版本确认
- [ ] 首批朋友圈内容预生成（至少10条）
- [ ] 预设事件脚本全部就位
- [ ] 敏感词过滤列表配置
- [ ] 用户服务协议和隐私政策发布
```

### 8.3 运营准备
```yaml
- [ ] 成本预算总额确认（如¥5000/月上限）
- [ ] 首批用户名单确认（50-100人）
- [ ] 用户反馈收集渠道建立（问卷/访谈）
- [ ] 应急联系方式（你的电话）
- [ ] 舆情监控关键词设置
```

### 8.4 应急演练
```yaml
- [ ] 模拟成本超标，验证告警和降级
- [ ] 模拟API不可用，验证降级方案
- [ ] 模拟用户投诉"AI太假"，准备话术
- [ ] 模拟数据库故障，验证恢复时间
```

---

## 9. 第一天要做的事

### 今天（Day 1）
```markdown
1. [ ] 阅读完整的审计报告和本执行计划
2. [ ] 创建项目目录结构
3. [ ] 开始任务1.1：整理结构化知识库
4. [ ] 用编剧Agent生成林知夏soul.md初稿
5. [ ] 通读初稿，标注至少5处"不够真实"的地方
```

### 本周（Week 1）
```markdown
1. [ ] 完成Phase 0所有任务（知识库+成本验证）
2. [ ] 开始Phase 1任务2.1（数据库设计）
3. [ ] 每天记录：今天最大的发现是什么？
```

### 里程碑检查点
```markdown
Week 2结束: Phase 1完成，基础设施可用
Week 4结束: Phase 2完成，Agent能对话且人格稳定
Week 5结束: Phase 3完成，朋友圈功能可用
Week 7结束: Phase 4完成，前端完整可用
Week 8结束: Phase 5完成，内测通过，准备launch

如果任何里程碑延期>3天，立即复盘原因
```

---

## 10. 关键原则（时刻提醒自己）

**技术原则**
1. 先做对，再做好：稳定性>性能>美观
2. 验证假设：每个优化都要测量效果
3. 防御式编程：永远假设用户会做奇怪的事
4. 成本第一：每行代码都要考虑LLM成本

**产品原则**
1. 真实感>功能丰富：10个功能都假，不如1个功能真
2. 用户在乎Agent，才会在乎功能
3. 沉浸感脆弱：一个bug可以毁掉所有努力
4. 情感连接无法速成：给用户和Agent时间

**协作原则**
1. AI是工具不是伙伴：它不理解你的愿景
2. 上下文是你的责任：每次都要重建
3. 小任务>大任务：边界越清晰效果越好
4. 你是决策者：AI提供选项，你做判断

**止损原则**
1. 时间：如果8周内无法launch，暂停复盘
2. 成本：如果单用户>¥20/月，考虑方向调整
3. 效果：如果Day 7留存<15%，深度反思
4. 心态：如果开始怀疑方向，找人聊聊

---

**最后一句话**

技术可以用AI，灵魂必须自己打磨。
先让林知夏活过来，再让系统跑起来。
MVP的核心不是Minimum，是Viable——能活下来的那个最小版本。

做完第一版，你就知道这件事能不能成。

