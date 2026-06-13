#!/bin/bash
# 自动更新任务和归档
DATE=$(date +"%Y-%m-%d %H:%M")
cat > .project/CURRENT_TASK.md << TASK
# 当前任务
**更新：** $DATE
## 刚完成
**任务：** $1
**完成：** $2
**下一步：** $3
---
每次覆盖
TASK
cd docs && find . -maxdepth 1 -name "*.md" ! -name "README.md" -exec mv {} archive/ \; 2>/dev/null
echo "✅ 已更新"
