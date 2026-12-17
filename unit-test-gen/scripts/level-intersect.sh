#!/bin/bash
# unit-test-gen --level 交集校验 — references/common/language-manifest.md §4 算法的确定性实现
#
# 用法：
#   bash scripts/level-intersect.sh <目标目录> <层级列表>                  # 自动语言发现（与 check-deps.sh 同信号）
#   bash scripts/level-intersect.sh --manifest <manifest路径> <层级列表>    # 已知语言（代码片段场景）
#   层级列表：逗号分隔（如 unit,api），忽略大小写与前后空格
#
# 输出契约（主流程预检 3 消费，标准措辞与 language-manifest.md §4 逐字一致）：
#   exit 0  stdout 末行输出「目标层级集合：...」；部分交集时前置 ⚠️ 裁剪标注行
#   exit 2  非法层级值 / 空集 / 语言未命中，stdout 输出标准停止提示（按 §4 措辞）
#
# 新语言接入只需新增 references/{lang}/manifest.md（+ scripts/{lang}/check-deps.sh），本脚本零改动。
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REF_DIR="$SCRIPT_DIR/../references"

# 从 manifest frontmatter 提取 yaml 内联数组（如 [unit, integration, api]），返回空格分隔词表
parse_list() {
  sed -n "s/^$1: *\[\(.*\)\] */\1/p" "$2" | tr ',' ' '
}

MANIFEST=""

# ── 参数解析 ────────────────────────────────────────────────────────────────
if [[ "${1:-}" == "--manifest" ]]; then
  MANIFEST="${2:?用法: level-intersect.sh --manifest <manifest路径> <层级列表>}"
  LEVELS_ARG="${3:-}"
  [[ -f "$MANIFEST" ]] || { echo "停止：manifest 文件不存在（$MANIFEST）"; exit 2; }
else
  ROOT="${1:-.}"
  LEVELS_ARG="${2:-}"
  # 语言发现（信号语义见 language-manifest.md §3：detect_dirs 全存在优先 > detect_files 任一存在）
  FOUND=""
  for lang_dir in "$SCRIPT_DIR"/*/; do
    lang="$(basename "$lang_dir")"
    manifest="$REF_DIR/$lang/manifest.md"
    [[ -f "$manifest" ]] || continue
    dirs_str="$(parse_list detect_dirs "$manifest")"
    if [[ -n "$dirs_str" ]]; then
      dirs_hit=1
      for d in $dirs_str; do
        [[ -d "$ROOT/$d" ]] || { dirs_hit=0; break; }
      done
      [[ $dirs_hit -eq 1 ]] && { FOUND="$lang"; break; }
    fi
    for f in $(parse_list detect_files "$manifest"); do
      [[ -f "$ROOT/$f" ]] && { FOUND="$lang"; break 2; }
    done
  done
  if [[ -z "$FOUND" ]]; then
    echo "停止：未命中任何语言包检测信号，无法识别语言（已接入语言清单见 references/common/language-manifest.md §6），不做降级猜测"
    exit 2
  fi
  MANIFEST="$REF_DIR/$FOUND/manifest.md"
fi

LANG_NAME="$(basename "$(dirname "$MANIFEST")")"
SUPPORTED="$(parse_list levels "$MANIFEST")"
SUPPORTED_DISPLAY="$(echo $SUPPORTED | tr ' ' ',')"

# ── 层级值解析（合法枚举 unit | integration | api）───────────────────────────
REQUESTED=""
INVALID=""
for lvl in ${LEVELS_ARG//,/ }; do
  lvl="$(printf '%s' "$lvl" | tr '[:upper:]' '[:lower:]' | tr -d '[:space:]')"
  [[ -z "$lvl" ]] && continue
  case "$lvl" in
    unit|integration|api) REQUESTED="$REQUESTED $lvl" ;;
    *) INVALID="$INVALID $lvl" ;;
  esac
done
if [[ -n "$INVALID" ]]; then
  echo "停止：--level 存在非法值（$(echo $INVALID)），合法枚举 unit | integration | api（e2e 属 e2e-tester，不是本 skill 第三层），请调整后重试"
  exit 2
fi
if [[ -z "$REQUESTED" ]]; then
  echo "停止：--level 未提供任何合法层级（合法枚举 unit | integration | api）"
  exit 2
fi

# ── 交集（§4：全交集执行 / 部分交集裁剪标注 / 空集停止）──────────────────────
INTER=""
DROPPED=""
for lvl in $REQUESTED; do
  hit=0
  for s in $SUPPORTED; do
    [[ "$s" == "$lvl" ]] && hit=1
  done
  if [[ $hit -eq 1 ]]; then
    INTER="$INTER $lvl"
  else
    DROPPED="$DROPPED $lvl"
  fi
done

if [[ -z "${INTER// /}" ]]; then
  echo "停止：$LANG_NAME 语言包仅支持 ${SUPPORTED_DISPLAY}，不支持 $(echo $REQUESTED)，请调整 --level 后重试"
  exit 2
fi

for lvl in $DROPPED; do
  echo "⚠️ ${lvl} 层已按语言能力声明裁剪（$LANG_NAME 仅支持 ${SUPPORTED_DISPLAY}）"
done
echo "目标层级集合：$(echo $INTER)"
exit 0

