#!/usr/bin/env bash
# skill-up 行为评测用的运行脚本：把提示词交给一个 AI 命令行工具，把它回复的正文打印出来。
# 用法：run-agent.sh <input_file>
# 默认调用 claude（Claude Code 的命令行）。用别的工具时设置环境变量 SKILLUP_CLAUDE_CMD，例如 "codex exec"。
# 注意：提取回复的那一行按 Claude Code 的 stream-json 输出格式编写，换成输出格式不同的工具时需要相应修改。
set -uo pipefail

IN="$1"
[[ "$IN" != /* ]] && IN="$PWD/$IN"

PROMPT=$(jq -r '
  .messages
  | map(select(.role == "user"))
  | map(.content | if type == "array" then (map(.text // "") | join("")) else . end)
  | join("

")
' "$IN")

read -r -a CLI <<< "${SKILLUP_CLAUDE_CMD:-claude}"

if ! command -v "${CLI[0]}" >/dev/null 2>&1; then
  echo "错误: 未找到命令 '${CLI[0]}'。请先安装，或用环境变量 SKILLUP_CLAUDE_CMD 指定别的 AI 命令行工具。" >&2
  exit 1
fi

RAW="$("${CLI[@]}" -p --permission-mode=bypassPermissions --output-format stream-json --verbose "$PROMPT" 2>&1)"
OUT="$(printf '%s
' "$RAW" | jq -R -r 'fromjson? | select(.type=="assistant") | .message.content[]? | select(.type=="text") | .text' 2>/dev/null)"

if [[ -n "${OUT//[[:space:]]/}" ]]; then
  printf '%s
' "$OUT"
  exit 0
fi
printf '%s
' "$RAW" >&2
exit 1
