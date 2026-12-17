#!/usr/bin/env bash
# setup-ocr.sh — open-code-review (OCR) CLI 确定性安装与验证脚本
# 输出状态摘要供 Agent 解析：
#   OCR_OK                  已安装且版本满足，LLM 已配置
#   OCR_OK_NEED_LLM         已安装且版本满足，LLM 未配置
#   OCR_INSTALLED           本次安装成功且版本满足
#   OCR_FAILED              安装/验证失败（附原因）
set -uo pipefail

MIN_VERSION="1.9.0"
MIRROR="https://registry.npmmirror.com"

# 1. 依赖检查
if ! command -v node >/dev/null 2>&1; then
  echo "OCR_FAILED: 未检测到 node，请先安装 Node.js >= 18（https://nodejs.org 或 nvm）后重试"
  exit 1
fi
if ! command -v npm >/dev/null 2>&1; then
  echo "OCR_FAILED: 未检测到 npm，请随 Node.js 一并安装后重试"
  exit 1
fi

# 2. 已安装则只验证版本
version_ge() { [ "$(printf '%s\n' "$2" "$1" | sort -V | head -1)" = "$2" ]; }

if command -v ocr >/dev/null 2>&1; then
  VER=$(ocr --version 2>/dev/null | grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+' | head -1 | tr -d 'v')
  if [ -n "${VER:-}" ] && version_ge "$VER" "$MIN_VERSION"; then
    echo "已安装 open-code-review v${VER}（>= ${MIN_VERSION}，满足要求）"
    if ocr llm test >/dev/null 2>&1; then
      echo "OCR_OK"
    else
      echo "OCR_OK_NEED_LLM"
    fi
    exit 0
  else
    echo "已安装版本 v${VER:-未知} 低于 ${MIN_VERSION}，执行升级..."
  fi
else
  echo "未检测到 ocr，开始安装..."
fi

# 3. 安装（失败且非镜像源时切换 npmmirror 重试一次）
npm install -g @alibaba-group/open-code-review
if [ $? -ne 0 ]; then
  CUR_REG=$(npm config get registry)
  if [ "$CUR_REG" != "$MIRROR" ]; then
    echo "默认源安装失败（当前源：${CUR_REG}），切换 npmmirror 重试..."
    npm install -g @alibaba-group/open-code-review --registry="$MIRROR"
    if [ $? -ne 0 ]; then
      echo "OCR_FAILED: 安装失败（默认源与 npmmirror 均失败）。备选：从 https://github.com/alibaba/open-code-review/releases 下载二进制"
      exit 1
    fi
  else
    echo "OCR_FAILED: 安装失败（当前源已是 npmmirror）。备选：从 https://github.com/alibaba/open-code-review/releases 下载二进制"
    exit 1
  fi
fi

# 4. 安装后验证
if ! command -v ocr >/dev/null 2>&1; then
  GLOBAL_BIN="$(npm prefix -g 2>/dev/null)/bin"
  if [ -x "$GLOBAL_BIN/ocr" ]; then
    echo "OCR_FAILED: 安装成功但 ocr 不在当前 PATH（已安装至 ${GLOBAL_BIN}）。请将该目录加入 PATH 后重开终端重跑，或直接用 ${GLOBAL_BIN}/ocr 执行"
  else
    echo "OCR_FAILED: 安装命令成功但 ocr 不可用，请检查 PATH（npm bin -g）后重开终端重试"
  fi
  exit 1
fi
VER=$(ocr --version 2>/dev/null | grep -oE 'v[0-9]+\.[0-9]+\.[0-9]+' | head -1 | tr -d 'v')
echo "安装成功：open-code-review v${VER:-未知}"
if [ -n "${VER:-}" ] && version_ge "$VER" "$MIN_VERSION"; then
  if ocr llm test >/dev/null 2>&1; then
    echo "OCR_INSTALLED"
  else
    echo "OCR_OK_NEED_LLM"
  fi
else
  echo "OCR_FAILED: 安装的版本 v${VER:-未知} 低于 ${MIN_VERSION}，请手动升级：npm install -g @alibaba-group/open-code-review@latest"
  exit 1
fi
