#!/usr/bin/env bash
#
# 铺设 Playwright 资产；使用流程见 ../SKILL.md。
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TPL_DIR="${SKILL_DIR}/templates"

TARGET=""
FORCE=""
WITH_DB=""
WITH_ACCEPTANCE=""
HEAL=""

for arg in "$@"; do
  case "${arg}" in
    --force)   FORCE="--force" ;;
    --heal)    HEAL="--heal" ;;
    --with-db) WITH_DB="1" ;;
    --with-acceptance) WITH_ACCEPTANCE="1" ;;
    -*)        echo "未知参数：${arg}" >&2; exit 1 ;;
    *)         TARGET="${arg}" ;;
  esac
done

if [[ -z "${TARGET}" ]]; then
  echo "用法: bash scripts/init-e2e.sh <目标项目目录> [--force] [--heal] [--with-db] [--with-acceptance]" >&2
  exit 1
fi

if [[ ! -d "${TARGET}" ]]; then
  echo "错误：目标目录不存在 ${TARGET}" >&2
  exit 1
fi

if [[ ! -f "${TARGET}/package.json" ]]; then
  echo "错误：${TARGET} 下没有 package.json，看起来不是 Node 前端项目" >&2
  exit 1
fi

if [[ -n "${HEAL}" && -n "${FORCE}" ]]; then
  echo '错误：--heal 和 --force 不能同时使用' >&2
  exit 1
fi

if [[ -f "${TARGET}/playwright.config.js" && -z "${FORCE}" ]]; then
  if [[ -n "${HEAL}" ]]; then
    echo "   ▸ playwright.config.js 已存在，--heal 保留不动"
  else
    echo "错误：${TARGET}/playwright.config.js 已存在，加 --force 覆盖（或 --heal 只补缺失文件）" >&2
    exit 1
  fi
fi

echo "==> 目标项目：${TARGET}"

# ── 1. 拷贝模板 ──────────────────────────────────────────────
mkdir -p "${TARGET}/e2e/fixtures" "${TARGET}/e2e/specs"

# 只有显式 --force 才覆盖；LAY_COPIED 控制是否改写新配置的端口。
LAY_COPIED=0
lay() {
  if [[ -z "${FORCE}" && ( -e "$2" || -L "$2" ) ]]; then
    echo "   ▸ 已存在，跳过：$2"
    LAY_COPIED=0
    return 0
  fi
  cp "$1" "$2"
  LAY_COPIED=1
  return 0
}

lay "${TPL_DIR}/playwright.config.js" "${TARGET}/playwright.config.js"
CONFIG_FRESH=${LAY_COPIED}

# 模板里的 5173 是占位地址，不是项目事实：按 vite 端口就地改掉，
# 否则 doctor / scan 会拿模板默认值去打「端口上恰好跑着的别的项目」
VITE_PORT=""
for cfg in vite.config.js vite.config.mjs vite.config.ts; do
  if [[ -f "${TARGET}/${cfg}" ]]; then
    VITE_PORT="$(grep -oE 'port[[:space:]]*:[[:space:]]*[0-9]{2,5}' "${TARGET}/${cfg}" | head -1 | grep -oE '[0-9]{2,5}' || true)"
    [[ -n "${VITE_PORT}" ]] && break
  fi
done
if [[ "${CONFIG_FRESH}" == "1" && -n "${VITE_PORT}" && "${VITE_PORT}" != "5173" ]]; then
  sed -i.bak "s|http://localhost:5173|http://127.0.0.1:${VITE_PORT}|g" "${TARGET}/playwright.config.js"
  rm -f "${TARGET}/playwright.config.js.bak"
fi
mkdir -p "${TARGET}/e2e/scripts"
lay "${TPL_DIR}/e2e/env.js"           "${TARGET}/e2e/env.js"
lay "${TPL_DIR}/auth.setup.js"        "${TARGET}/e2e/auth.setup.js"
lay "${TPL_DIR}/fixtures/api.js"      "${TARGET}/e2e/fixtures/api.js"
lay "${TPL_DIR}/fixtures/evidence.js"  "${TARGET}/e2e/fixtures/evidence.js"
lay "${TPL_DIR}/specs/example.spec.js" "${TARGET}/e2e/specs/example.spec.js"
lay "${TPL_DIR}/scripts/login-ego.mjs" "${TARGET}/e2e/scripts/login-ego.mjs"

echo "   ✓ 已拷贝 playwright.config.js + e2e/ 骨架"

if [[ -n "${WITH_ACCEPTANCE}" ]]; then
  lay "${TPL_DIR}/acceptance.config.json" "${TARGET}/e2e/acceptance.config.json"
  ACCEPT_FRESH=${LAY_COPIED}
  if [[ "${ACCEPT_FRESH}" == "1" && -n "${VITE_PORT}" && "${VITE_PORT}" != "5173" ]]; then
    sed -i.bak "s|http://localhost:5173|http://127.0.0.1:${VITE_PORT}|g" "${TARGET}/e2e/acceptance.config.json"
    rm -f "${TARGET}/e2e/acceptance.config.json.bak"
  fi
  lay "${TPL_DIR}/scripts/doctor.mjs"     "${TARGET}/e2e/scripts/doctor.mjs"
  echo "   ✓ 已拷贝验收编排契约与最小环境预检"
fi

if [[ -n "${WITH_DB}" ]]; then
  lay "${TPL_DIR}/fixtures/db.js"             "${TARGET}/e2e/fixtures/db.js"
  lay "${TPL_DIR}/specs/write-example.spec.js" "${TARGET}/e2e/specs/write-example.spec.js"
  echo "   ✓ 已拷贝写操作 DB 断言模板（db fixture + write spec）"
fi

# ── 2. .gitignore ──────────────────────────────────────────
GI="${TARGET}/.gitignore"
[[ -f "${GI}" ]] || printf 'node_modules\n' > "${GI}"
ignore_missing=()
for entry in e2e/.env.e2e e2e/.auth/ e2e/.e2e/ e2e/artifacts/ e2e/report/ e2e/test-results/ test-results/; do
  grep -Fxq -- "${entry}" "${GI}" || ignore_missing+=("${entry}")
done
if [[ ${#ignore_missing[@]} -gt 0 ]]; then
  printf '\n# E2E private state and artifacts\n%s\n' "${ignore_missing[0]}" >> "${GI}"
  for ((i=1; i<${#ignore_missing[@]}; i++)); do
    printf '%s\n' "${ignore_missing[i]}" >> "${GI}"
  done
  echo '   ✓ 已补充 .gitignore 条目'
fi

# ── 3. package.json scripts ────────────────────────────────
python3 - "${TARGET}/package.json" <<'PY'
import json, sys
from pathlib import Path

p = Path(sys.argv[1])
data = json.loads(p.read_text(encoding='utf-8'))
scripts = data.setdefault('scripts', {})
defaults = {
    'e2e': 'playwright test',
    'e2e:headed': 'playwright test --headed',
    'e2e:ui': 'playwright test --ui',
    'e2e:report': 'playwright show-report e2e/artifacts/manual/report',
}
missing = {k: v for k, v in defaults.items() if k not in scripts}
if missing:
    scripts.update(missing)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('   ✓ 已补充 npm scripts：' + ', '.join(missing))
PY

printf '\n==> 脚手架已就位。项目适配、登录与验收见 %s/SKILL.md\n' "${SKILL_DIR}"
