# 部署运维手册

## 快速部署

### 环境要求
- Docker 24.0+
- 8GB RAM
- 100GB 磁盘

### 启动服务
```bash
git clone https://github.com/yourorg/mirrorworld.git
cd mirrorworld
cp .env.example .env
# 编辑 .env 填入 ANTHROPIC_API_KEY
docker-compose up -d
docker-compose exec app alembic upgrade head
```

### 验证
```bash
curl http://localhost:8000/health
```

## 数据库备份
```bash
docker-compose exec -T db pg_dump -U postgres mirrorworld | gzip > backup.sql.gz
```

## 更新部署
```bash
git pull
docker-compose build
docker-compose up -d --no-deps --build app
```
