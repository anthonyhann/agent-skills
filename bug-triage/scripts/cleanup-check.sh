#!/usr/bin/env bash
# Phase 6 清理检查（固化）：确认 [DEBUG-...] 插桩已清零。
# 对应 SKILL.md Phase 6 检查项「所有 [DEBUG-...] 插桩已移除（按前缀 grep 确认为零）」。
#
# 用法:
#   bash cleanup-check.sh [搜索路径...]   # 默认当前目录 .
#
# 退出码:
#   0 = 插桩已清零（打印确认）
#   1 = 仍有残留（打印残留位置，须清理后重跑）
#
# 说明: 仅匹配 Phase 4 规定的唯一前缀标记格式 [DEBUG-xxxx]；
#       排除本 skill 自身目录避免文档示例误报。
set -uo pipefail

if [ $# -eq 0 ]; then
  PATHS=(".")
else
  PATHS=("$@")
fi

# 排除 skill 自身路径（文档里的格式示例不算残留）
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd 2>/dev/null || true)"

FOUND=""
for p in "${PATHS[@]}"; do
  OUT="$(grep -rn -E '\[DEBUG-[A-Za-z0-9_-]+\]' "$p" 2>/dev/null \
    | { grep -v "$SKILL_DIR" || true; })" || true
  if [ -n "$OUT" ]; then
    FOUND="${FOUND}${OUT}
"
  fi
done

if [ -n "$FOUND" ]; then
  echo "❌ 发现残留 [DEBUG-...] 插桩，清理后重跑："
  printf '%s\n' "$FOUND"
  exit 1
fi

echo "✅ [DEBUG-...] 插桩已清零（搜索路径：${PATHS[*]}）"
echo "提醒: 同步检查 throwaway 原型已删除或移入标记的 debug 目录。"
exit 0

