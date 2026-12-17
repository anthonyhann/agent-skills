#!/bin/bash
# unit-test-gen 覆盖率验证
# 用法：bash scripts/golang/check-coverage.sh [目标目录，默认当前目录]
#
# 输出：总覆盖率百分比 + 未达 100% 的函数列表
# 退出码：0 = 覆盖率 ≥80%，1 = 覆盖率 <80%

TARGET="${1:-.}"
THRESHOLD=80

echo "📊 运行覆盖率测试..."
go test "$TARGET" -coverprofile=coverage.out || { echo "❌ 测试执行失败"; exit 1; }

COVERAGE=$(go tool cover -func=coverage.out | tail -1 | awk '{print $NF}' | tr -d '%')
echo "总行覆盖率: ${COVERAGE}%"

if (( $(echo "$COVERAGE < $THRESHOLD" | bc -l) )); then
  echo "⚠️ 覆盖率 ${COVERAGE}% < ${THRESHOLD}%，以下函数未达 100%："
  go tool cover -func=coverage.out | grep -v "100.0%"
  exit 1
else
  echo "✅ 覆盖率 ${COVERAGE}% ≥ ${THRESHOLD}%"
  exit 0
fi
