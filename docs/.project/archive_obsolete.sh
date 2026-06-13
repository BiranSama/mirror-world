#!/bin/bash
# 自动归档过时文档
mkdir -p docs/archive
cd docs
find . -maxdepth 1 -name "*.md" ! -name "README.md" -type f -exec mv {} archive/ \;
echo "✅ 已归档"
