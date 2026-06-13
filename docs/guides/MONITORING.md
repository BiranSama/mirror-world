# 监控告警手册

## 核心指标
- API延迟(P95): <2s
- 状态冲突率: 0%
- CPU使用率: <80%
- 成本/小时: <¥100

## 健康检查
```bash
curl http://localhost:8000/health
docker-compose exec redis redis-cli ping
```

## 日志查看
```bash
docker-compose logs -f app
docker-compose logs --tail=100 app | grep ERROR
```

## 成本监控
```sql
SELECT SUM(cost_cny) FROM cost_logs WHERE created_at >= CURRENT_DATE;
```

## 应急处理
```bash
# 扩容
docker-compose up -d --scale app=4
```
