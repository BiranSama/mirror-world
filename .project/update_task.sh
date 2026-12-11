#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 3 ]; then
  echo "Usage: ./.project/update_task.sh \"任务名\" \"完成内容\" \"下一步\"" >&2
  exit 2
fi

DATE=$(date +"%Y-%m-%d %H:%M")

cat > .project/CURRENT_TASK.md <<TASK
# 当前任务
**更新：** ${DATE}
## 刚完成
**任务：** $1
**完成：** $2
**下一步：** $3
---
每次覆盖
TASK

echo "已更新 .project/CURRENT_TASK.md"
