#!/usr/bin/env bash
# 人工参与回路的结构化模板（Human-in-the-loop reproduction loop）。
# 复制本文件、编辑下方步骤区、然后运行。Agent 负责运行脚本；用户按终端提示操作。
#
# 用法:
#   bash hitl-loop.template.sh
#
# 两个助手函数:
#   step "<指令>"          → 展示指令，等待用户按 Enter 确认完成
#   capture VAR "<问题>"    → 展示问题，把用户输入读入 VAR
#
# 结束时以 KEY=VALUE 打印全部捕获值，供 Agent 解析回传。
#
# `capture` 会把值回显到终端（Agent 从终端输出读取），
# 所以观察类信息用 capture 收集；登录等敏感动作留给 step（值不进脚本）。
# 凭证一律走环境变量，禁止写进本脚本（见 SKILL.md「展示前先脱敏」不变量，按名称引用防编号漂移）。

set -euo pipefail

step() {
  printf '\n>>> %s\n' "$1"
  read -r -p "    [完成后按 Enter] " _
}

capture() {
  local var="$1" question="$2" answer
  printf '\n>>> %s\n' "$question"
  read -r -p "    > " answer
  printf -v "$var" '%s' "$answer"
}

# --- 下方按 bug 场景编辑 ------------------------------------------------

step "打开应用 http://localhost:3000 并登录（凭据由你人工输入）。"

capture ERRORED "点击「导出」按钮后是否报错？(y/n)"

capture ERROR_MSG "粘贴报错信息（没有则输入 none）:"

# --- 上方为编辑区 --------------------------------------------------------

printf '\n--- Captured ---\n'
printf 'ERRORED=%s\n' "$ERRORED"
printf 'ERROR_MSG=%s\n' "$ERROR_MSG"

