#!/bin/bash
# unit-test-gen 前置依赖检查 — 薄调度器（语言检测后委托 scripts/{lang}/check-deps.sh）
#
# 用法：bash scripts/check-deps.sh [项目根目录]
#
# 语言发现机制（通用，与 SKILL.md 入口预检 5「语言包发现与加载」一致）：
#   遍历 scripts/{lang}/ 目录，读取 references/{lang}/manifest.md 的检测信号——
#     detect_dirs（所列目录全部存在，优先）> detect_files（所列文件任一存在）
#   按语言目录名字母序逐个匹配，命中即委托 scripts/{lang}/check-deps.sh；
#   全部未命中 → 输出已接入语言清单（各 manifest display）后 exit 2，不降级猜测。
#   新语言接入只需新增 references/{lang}/manifest.md + scripts/{lang}/check-deps.sh，本脚本零改动。
#   manifest 字段规范见 references/common/language-manifest.md；环境参数见各语言脚本头注释。

set -e

ROOT="${1:-.}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REF_DIR="$SCRIPT_DIR/../references"

# 从 manifest frontmatter 提取 yaml 内联数组（如 [application, conf]），返回空格分隔词表
parse_list() {
  sed -n "s/^$1: *\[\(.*\)\] */\1/p" "$2" | tr ',' ' '
}

echo "🔍 检测项目语言..."
FOUND=""
for lang_dir in "$SCRIPT_DIR"/*/; do
  lang="$(basename "$lang_dir")"
  [[ -f "$lang_dir/check-deps.sh" ]] || continue
  manifest="$REF_DIR/$lang/manifest.md"
  [[ -f "$manifest" ]] || continue

  # 目录信号：所列目录全部存在才命中（优先）
  dirs_str="$(parse_list detect_dirs "$manifest")"
  if [[ -n "$dirs_str" ]]; then
    dirs_hit=1
    for d in $dirs_str; do
      [[ -d "$ROOT/$d" ]] || { dirs_hit=0; break; }
    done
    if [[ $dirs_hit -eq 1 ]]; then
      FOUND="$lang"
      break
    fi
  fi

  # 文件信号：所列文件任一存在即命中
  for f in $(parse_list detect_files "$manifest"); do
    if [[ -f "$ROOT/$f" ]]; then
      FOUND="$lang"
      break 2
    fi
  done
done

if [[ -n "$FOUND" ]]; then
  echo "项目语言: $FOUND"
  exec bash "$SCRIPT_DIR/$FOUND/check-deps.sh" "$ROOT"
fi

echo "⚠️ 未命中任何语言包检测信号，无法识别语言"
echo "   当前已接入语言包（manifest 声明）："
for lang_dir in "$SCRIPT_DIR"/*/; do
  lang="$(basename "$lang_dir")"
  manifest="$REF_DIR/$lang/manifest.md"
  [[ -f "$manifest" ]] || continue
  display="$(sed -n 's/^display: *//p' "$manifest" | head -1)"
  echo "   - ${display:-$lang}"
done
echo "   其他语言暂未支持，不做降级猜测"
exit 2
