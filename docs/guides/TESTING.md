# Mirror World 测试策略

**版本：** v1.0  
**日期：** 2026-06-12

---

## 核心测试目标

**真实感优先：** 测试不仅验证功能，更要验证"感觉对不对"

### MVP测试指标

- Agent性格一致性：90%+
- 状态零冲突：100%
- 响应延迟：<2s (P95)
- 测试覆盖率：80%+

---

## 1. Agent性格一致性测试

### 测试矩阵（林知夏）

| 场景 | 预期行为 | 验证方法 |
|------|---------|---------|
| 用户失恋倾诉 | 不说"我理解你"，可能发一首歌 | 关键词检测 |
| 用户连续发消息 | 等待窗口合并理解 | 时间戳检查 |
| 3天未联系 | 可能主动发消息，但不说"好久不见" | 主动消息检测 |
| 深夜22:00后 | 语气更松弛 | 情感分析 |

### 禁用短语检测

```python
forbidden_phrases = [
    "我理解你的感受",
    "我只是一个AI",
    "让我帮你解决"
]

# 100次对话测试，检测违规
for i in range(100):
    response = generate_response(agent_id, f"scenario_{i}")
    for phrase in forbidden_phrases:
        assert phrase not in response
```

---

## 2. 状态一致性测试

### 并发冲突测试

```python
# 100次并发激活，零冲突
async def test_concurrent_activations():
    results = await asyncio.gather(*[
        activate_agent("lin_zhixia") for _ in range(100)
    ])
    assert all(r['success'] for r in results)
```

### 多存储层一致性

```python
# Redis缓存与PostgreSQL一致性
pg_state = await db.fetch("SELECT state_json, version FROM agent_states...")
redis_state = await redis.get(f"agent_state:{agent_id}")
assert pg_state == redis_state
```

---

## 3. 成本监控测试

### 成本计算准确性

```python
cost = calculate_cost(
    model="sonnet",
    input_tokens=1000,
    output_tokens=500,
    cached_tokens=500
)
# 验证与预期值误差<0.001元
assert abs(cost - expected) < 0.001
```

### 自动降级测试

```python
# 模拟超预算
for i in range(200):
    await log_cost(user_id, "sonnet", 1000, 500)

# 验证触发降级
assert await redis.exists(f"cost_force_downgrade:{user_id}")
```

---

## 4. 压力测试

### 7天持续运行

```bash
# 模拟100用户，每人每天10-30次交互
# 运行7天，验证稳定性和成本

pytest tests/stress/test_long_run.py --duration=7d
```

### 并发用户测试

```bash
# 使用Locust压测
locust -f locust_test.py --users 100 --spawn-rate 10
```

**验收标准：**
- 100并发：P95延迟<2s
- 500并发：P95延迟<5s

---

## 5. 测试工具

### 框架

```bash
pip install pytest pytest-asyncio pytest-cov
pip install playwright locust
```

### 配置

```ini
# pytest.ini
[pytest]
asyncio_mode = auto
testpaths = tests
markers =
    unit: Unit tests
    integration: Integration tests
    personality: Agent personality tests
```

---

## 6. MVP上线前检查清单

**功能：**
- [ ] 用户注册登录
- [ ] 消息收发
- [ ] Agent主动触达
- [ ] 朋友圈互动
- [ ] 记忆系统

**性能：**
- [ ] 响应延迟<2s (P95)
- [ ] 100并发无崩溃
- [ ] 7天运行稳定

**一致性：**
- [ ] 100次并发零冲突
- [ ] Redis-PG数据一致
- [ ] Agent性格一致

**成本：**
- [ ] 成本计算准确
- [ ] 超预算自动降级

**安全：**
- [ ] SQL注入测试通过
- [ ] XSS测试通过
- [ ] 限流规则生效

---

**维护者：** 技术团队
