#!/bin/bash
# Go 测试工具链依赖检查（由根 check-deps.sh 调度，也可独立执行）
# 用法：bash scripts/golang/check-deps.sh [项目根目录]

set -e

ROOT="${1:-.}"

echo "🔍 检查 Go 工具链..."
which go &>/dev/null || { echo "❌ 需要安装 Go"; exit 1; }
# 注：`go tool cover -h` 打印帮助后退出码为 2，不可作存在性检查；cover 为 Go 自带工具，用 -func 空输入验证
# （该问题在旧版根脚本即存在，迁移时修复）
go tool cover -func=/dev/null >/dev/null 2>&1 || { echo "❌ go tool cover 不可用"; exit 1; }

echo "🔍 检查 testify..."
if ! grep -q "testify" "$ROOT/go.mod" 2>/dev/null; then
  echo "⚠️ 未引入 testify，执行: go get github.com/stretchr/testify"
  (cd "$ROOT" && go get github.com/stretchr/testify) || echo "⚠️ go get 失败，请手动安装"
fi

echo "🔍 检查 mockery..."
if ! which mockery &>/dev/null; then
  echo "⚠️ 未安装 mockery，执行: go install github.com/vektra/mockery/v2@latest"
  go install github.com/vektra/mockery/v2@latest
fi

echo "✅ Go 依赖检查完成"
