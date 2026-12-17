#!/bin/bash
# PHP 测试工具链依赖检查（由根 check-deps.sh 调度，也可独立执行）
# 用法：bash scripts/php/check-deps.sh [项目根目录] [环境参数...]
#
# 环境参数（PHP/Yaf 项目专用，从项目测试知识包 env 分组提取后传入）：
#   CONTAINER=<容器名>          测试运行容器（默认跳过容器检查）
#   DB_CONTAINER=<DB容器名>     数据库容器（可选）
#   BOOTSTRAP=<bootstrap路径>   全局 bootstrap（默认 tests/autoload.php）
#   DEBUG_FLAG=<标记文件>       调试模式标记文件（默认 DEBUG）
#
# 项目级基础设施文件清单（集成/API 基类等）不在本脚本硬编码，
# 以项目测试知识包（.knowledge/tests/ data 分组）为准，由流程按需检查。

set -e

ROOT="${1:-.}"
CONTAINER="${CONTAINER:-}"
DB_CONTAINER="${DB_CONTAINER:-}"
BOOTSTRAP="${BOOTSTRAP:-tests/autoload.php}"
DEBUG_FLAG="${DEBUG_FLAG:-DEBUG}"

# Yaf 特征检测：决定执行容器/bootstrap 检查还是通用 phpunit 检查
if [[ -d "$ROOT/application" && -d "$ROOT/conf" ]]; then
  FLAVOR="php-yaf"
else
  FLAVOR="php"
fi

case "$FLAVOR" in
  php-yaf)
    echo "🔍 检查 PHP/Yaf 测试环境（环境参数：CONTAINER=${CONTAINER:-未指定} BOOTSTRAP=$BOOTSTRAP）..."

    # 检查运行容器（容器名来自项目知识包 env 分组，经 CONTAINER 参数传入）
    if [[ -n "$CONTAINER" ]]; then
      if docker ps --format '{{.Names}}' 2>/dev/null | grep -q "^${CONTAINER}$"; then
        echo "✅ 容器 $CONTAINER 运行中"
      else
        echo "⚠️ 容器 $CONTAINER 未运行，请先启动测试环境（启动方式见项目知识包 env 文档）"
      fi
      if [[ -n "$DB_CONTAINER" ]]; then
        if docker ps --format '{{.Names}}' 2>/dev/null | grep -q "^${DB_CONTAINER}$"; then
          echo "✅ 容器 $DB_CONTAINER 运行中"
        else
          echo "⚠️ 容器 $DB_CONTAINER 未运行"
        fi
      fi
    else
      echo "⚠️ 未指定 CONTAINER，跳过容器检查（提示：从项目知识包 env 文档取容器名后传入）"
    fi

    # 检查 PHPUnit（容器内或本地）
    if [[ -n "$CONTAINER" ]] && docker ps --format '{{.Names}}' 2>/dev/null | grep -q "^${CONTAINER}$"; then
      if docker exec "$CONTAINER" which phpunit &>/dev/null 2>&1; then
        echo "✅ PHPUnit: $(docker exec "$CONTAINER" phpunit --version 2>/dev/null | head -1)"
      else
        echo "⚠️ 容器内未安装 phpunit"
      fi
    fi

    # 检查调试模式标记
    if [[ -f "$ROOT/$DEBUG_FLAG" ]]; then
      echo "✅ $DEBUG_FLAG 文件存在，调试模式已开启"
    else
      echo "⚠️ $DEBUG_FLAG 文件不存在（调试模式标记，具体含义见项目知识包 env 文档），如需开启: touch $ROOT/$DEBUG_FLAG"
    fi

    # 检查 bootstrap
    if [[ -f "$ROOT/$BOOTSTRAP" ]]; then
      echo "✅ $BOOTSTRAP 存在"
    else
      echo "❌ $BOOTSTRAP 不存在，需要创建"
    fi
    ;;
  php)
    echo "🔍 检查 PHP 工具链..."
    which php &>/dev/null || { echo "❌ 需要安装 PHP"; exit 1; }

    echo "🔍 检查 phpunit..."
    if [[ -x "$ROOT/vendor/bin/phpunit" ]]; then
      echo "✅ phpunit 已安装（vendor/bin/phpunit）"
    elif which phpunit &>/dev/null; then
      echo "✅ phpunit 已安装（全局）"
    else
      echo "⚠️ 未安装 phpunit，执行: composer require phpunit/phpunit --dev"
      (cd "$ROOT" && composer require phpunit/phpunit --dev) || echo "⚠️ composer 不可用，请手动安装 phpunit"
    fi
    ;;
esac

echo "✅ PHP 依赖检查完成（$FLAVOR）"
