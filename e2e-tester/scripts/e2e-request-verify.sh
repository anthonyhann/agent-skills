#!/usr/bin/env bash
###############################################################################
# e2e-request-verify.sh —— 本地 Web 项目 e2e 请求链路验证（通用，与语言无关）
# 验证「浏览器 X-Request-Id 响应头 ⟺ 本地日志 request_id 字段」是否同值。
# ⚠️ 仅本地环境（LOCAL ONLY），勿用于测试服/正式服。
# 配置与使用见 SKILL.md A 节。
# 依赖：playwright-cli（有头模式，避免 headless UA 被反爬/风控误判）。
###############################################################################
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

GREEN=$'\033[32m'; RED=$'\033[31m'; YELLOW=$'\033[33m'; RESET=$'\033[0m'
ok()   { echo "${GREEN}[OK]${RESET} $*"; }
fail() { echo "${RED}[FAIL]${RESET} $*"; }
info() { echo "${YELLOW}[..]${RESET} $*"; }

# 从 response-headers 输出（stdin）提取指定 header 的值（兼容任意 ID 格式：
# 32-hex / UUID / 带前缀等，不再假设 nginx 32 位 hex）
hdr_val() {
  grep -iE "^$1:" | head -1 | sed -E 's/^[^:]+:[[:space:]]*//; s/[[:space:][:cntrl:]]+$//'
}

# ------------------------------ 读取凭证与地址 ------------------------------
# 优先级：外部 export 的环境变量 > skill 目录 .env（gitignore）> 交互提示。
# 先记下外部已传入的值，再 source .env 只补缺口。
_ext_login_url="${E2E_LOGIN_URL:-}"
_ext_target_url="${E2E_TARGET_URL:-}"
_ext_user="${E2E_USER:-}"
_ext_pass="${E2E_PASS:-}"
_ext_log_dir="${E2E_LOG_DIR:-}"
_ext_trace_mode="${E2E_TRACE_MODE:-}"
_ext_account_sel="${E2E_ACCOUNT_SEL:-}"
_ext_password_sel="${E2E_PASSWORD_SEL:-}"
_ext_submit_sel="${E2E_SUBMIT_SEL:-}"

if [[ -f "${SKILL_DIR}/.env" ]]; then
  set -a; source "${SKILL_DIR}/.env"; set +a
fi

# 外部值优先回填
E2E_LOGIN_URL="${_ext_login_url:-${E2E_LOGIN_URL:-}}"
E2E_TARGET_URL="${_ext_target_url:-${E2E_TARGET_URL:-}}"
E2E_USER="${_ext_user:-${E2E_USER:-}}"
E2E_PASS="${_ext_pass:-${E2E_PASS:-}}"
E2E_LOG_DIR="${_ext_log_dir:-${E2E_LOG_DIR:-}}"
E2E_TRACE_MODE="${_ext_trace_mode:-${E2E_TRACE_MODE:-}}"
E2E_ACCOUNT_SEL="${_ext_account_sel:-${E2E_ACCOUNT_SEL:-}}"
E2E_PASSWORD_SEL="${_ext_password_sel:-${E2E_PASSWORD_SEL:-}}"
E2E_SUBMIT_SEL="${_ext_submit_sel:-${E2E_SUBMIT_SEL:-}}"

# 缺啥补啥：交互式提示
need_prompt=0
[[ -z "${E2E_LOGIN_URL}" ]] && need_prompt=1
[[ -z "${E2E_TARGET_URL}" ]] && need_prompt=1
[[ -z "${E2E_USER}" ]] && need_prompt=1
[[ -z "${E2E_PASS}" ]] && need_prompt=1
[[ -z "${E2E_LOG_DIR}" ]] && need_prompt=1

if [[ "${need_prompt}" == "1" && -t 0 ]]; then
  echo "缺少必要参数，请补齐（也可写入 ${SKILL_DIR}/.env，见 .env.example）："
  [[ -z "${E2E_LOGIN_URL}" ]] && read -r -p "登录页地址 (E2E_LOGIN_URL): " E2E_LOGIN_URL
  [[ -z "${E2E_TARGET_URL}" ]] && read -r -p "目标页地址 (E2E_TARGET_URL): " E2E_TARGET_URL
  [[ -z "${E2E_USER}" ]] && read -r -p "登录账号 (E2E_USER): " E2E_USER
  [[ -z "${E2E_PASS}" ]] && read -r -s -p "登录密码 (E2E_PASS): " E2E_PASS; echo
  [[ -z "${E2E_LOG_DIR}" ]] && read -r -p "日志目录，多服务逗号分隔 (E2E_LOG_DIR): " E2E_LOG_DIR
fi

# 最终校验
[[ -z "${E2E_LOGIN_URL}" ]] && { fail "缺少 E2E_LOGIN_URL"; exit 2; }
[[ -z "${E2E_TARGET_URL}" ]] && { fail "缺少 E2E_TARGET_URL"; exit 2; }
[[ -z "${E2E_USER}" ]] && { fail "缺少 E2E_USER"; exit 2; }
[[ -z "${E2E_PASS}" ]] && { fail "缺少 E2E_PASS"; exit 2; }
[[ -z "${E2E_LOG_DIR}" ]] && { fail "缺少 E2E_LOG_DIR（日志目录，如 /path/to/app/runtime/log，多服务逗号分隔）"; exit 2; }

# 追踪模式校验
E2E_TRACE_MODE="${E2E_TRACE_MODE:-request_id}"
case "${E2E_TRACE_MODE}" in
  request_id|trace_id) ;;
  *) fail "E2E_TRACE_MODE 仅支持 request_id（默认）/ trace_id，当前：${E2E_TRACE_MODE}"; exit 2 ;;
esac

# 日志目录：支持逗号分隔多目录（跨服务对账），逐个 trim 空格
LOG_DIRS=()
while IFS= read -r _d; do
  [[ -n "${_d}" ]] && LOG_DIRS+=("${_d}")
done < <(printf '%s\n' "${E2E_LOG_DIR}" | tr ',' '\n' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')
[[ ${#LOG_DIRS[@]} -ge 1 ]] || { fail "E2E_LOG_DIR 未解析出有效目录：${E2E_LOG_DIR}"; exit 2; }

# 登录表单选择器（各项目差异大，给宽松默认，调用方用 E2E_*_SEL 覆盖）
E2E_ACCOUNT_SEL="${E2E_ACCOUNT_SEL:-input[name=account], input[name=username], input[type=text]}"
E2E_PASSWORD_SEL="${E2E_PASSWORD_SEL:-input[type=password]}"
E2E_SUBMIT_SEL="${E2E_SUBMIT_SEL:-button[type=submit], input[type=submit]}"

# playwright-cli daemon 会话目录（默认 ~/Library/Caches 受限环境写不进，移 TMPDIR）
WORK_BASE="${TMPDIR:-/tmp}/e2e-request-verify"
DAEMON_DIR="${WORK_BASE}/pw-daemon"
mkdir -p "${DAEMON_DIR}"
export PWTEST_DAEMON_SESSION_DIR="${DAEMON_DIR}"
cd "${WORK_BASE}"   # 避免在调用方目录生成 .playwright-cli 运行时产物

# ----------------------------- 前置校验 ---------------------------------
command -v playwright-cli >/dev/null 2>&1 || { fail "未找到 playwright-cli，请先安装（brew install playwright-cli）"; exit 1; }
for _d in "${LOG_DIRS[@]}"; do
  [[ -d "${_d}" ]] || { fail "日志目录不存在：${_d}（可调整 E2E_LOG_DIR）"; exit 1; }
done

# ----------------------------- 清理旧会话 ---------------------------------
playwright-cli close-all >/dev/null 2>&1 || true
playwright-cli kill-all  >/dev/null 2>&1 || true

# ------------------------- 步骤1：登录 --------------------------------
info "打开登录页（有头模式）：${E2E_LOGIN_URL}"
playwright-cli open --headed "${E2E_LOGIN_URL}" >/dev/null 2>&1
sleep 1

info "填写账号密码并登录 ..."
playwright-cli fill "${E2E_ACCOUNT_SEL}" "${E2E_USER}"  >/dev/null 2>&1 || true
playwright-cli fill "${E2E_PASSWORD_SEL}" "${E2E_PASS}"  >/dev/null 2>&1 || true
playwright-cli click "${E2E_SUBMIT_SEL}" >/dev/null 2>&1 || playwright-cli press Enter >/dev/null 2>&1 || true
sleep 2

cur_url="$(playwright-cli eval "() => location.href" 2>/dev/null | grep -oE 'http[^"]*' || true)"
if [[ "${cur_url}" == *"/login"* || "${cur_url}" == "${E2E_LOGIN_URL}" ]]; then
  if playwright-cli snapshot 2>/dev/null | grep -qiE "验证码|captcha"; then
    fail "登录被图形验证码拦截（多次登录触发风控）。脚本无法自动识别，请人工处理或关闭该站验证码后重试。"
  else
    fail "登录后仍停留在登录页（账号/密码错误或选择器不匹配，可用 E2E_*_SEL 调整选择器）：${cur_url}"
  fi
  exit 1
fi
ok "登录成功，当前页：${cur_url}"

# -------- 步骤2：访问目标页，抓 X-Request-Id（顺带检测 X-Trace-Id） --------
info "访问目标页：${E2E_TARGET_URL}（追踪模式：${E2E_TRACE_MODE}）"
playwright-cli goto "${E2E_TARGET_URL}" >/dev/null 2>&1
sleep 1

# 通过 network 列表定位「目标页 document 请求」，读其响应头
X_REQ_ID=""
X_TRACE_ID=""
DOC_IDX="$(playwright-cli requests --static 2>/dev/null | grep -oE '^[0-9]+\. \[(GET|POST)\] '"${E2E_TARGET_URL}" | grep -oE '^[0-9]+' | head -1 || true)"
if [[ -n "${DOC_IDX}" ]]; then
  _hdrs="$(playwright-cli response-headers "${DOC_IDX}" 2>/dev/null || true)"
  X_REQ_ID="$(printf '%s\n' "${_hdrs}" | hdr_val x-request-id || true)"
  X_TRACE_ID="$(printf '%s\n' "${_hdrs}" | hdr_val x-trace-id || true)"
fi
# 兜底：同源 fetch 目标页读响应头（一次取回两个 ID）
if [[ -z "${X_REQ_ID}" && -z "${X_TRACE_ID}" ]]; then
  TARGET_PATH="$(echo "${E2E_TARGET_URL}" | sed -E 's#^[a-z]+://[^/]*##')"
  _both="$(playwright-cli eval \
    "async () => { const r = await fetch('${TARGET_PATH}', { credentials: 'include' }); return (r.headers.get('x-request-id')||'') + '|' + (r.headers.get('x-trace-id')||''); }" \
    2>/dev/null | tr -d "\"'" | grep -oE '[^|[:space:]]*\|[^|[:space:]]*' | head -1 || true)"
  X_REQ_ID="${_both%%|*}"
  X_TRACE_ID="${_both##*|}"
fi

# 按追踪模式校验主键
if [[ "${E2E_TRACE_MODE}" == "trace_id" ]]; then
  if [[ -z "${X_TRACE_ID}" ]]; then
    fail "未能取得 X-Trace-Id（目标站未返回该响应头），无法使用 trace_id 模式。可去掉 E2E_TRACE_MODE 用默认 request_id 对账。"
    exit 1
  fi
  ok "目标页响应头 X-Trace-Id = ${X_TRACE_ID}"
else
  if [[ -z "${X_REQ_ID}" ]]; then
    fail "未能取得 X-Request-Id（目标页未返回该响应头、未登录、或该站未启用 request_id 机制）"
    exit 1
  fi
  ok "目标页响应头 X-Request-Id = ${X_REQ_ID}"
  if [[ -n "${X_TRACE_ID}" ]]; then
    info "检测到 X-Trace-Id = ${X_TRACE_ID}，如需跨服务全链路对账可用 E2E_TRACE_MODE=trace_id 重跑"
  fi
fi

# ----------------- 步骤3：grep 日志对账 ------------------
info "在 ${#LOG_DIRS[@]} 个日志目录中检索（含异步 flush 重试）..."

# 在全部日志目录中按 ID 检索（最多重试 6 次、每次间隔 1s，日志可能异步落盘）
grep_log_by_rid() {
  local rid="$1" hit="" d
  for _ in 1 2 3 4 5 6; do
    for d in "${LOG_DIRS[@]}"; do
      hit="$(grep -rFl -e "${rid}" -- "${d}" 2>/dev/null | head -1 || true)"
      [[ -n "${hit}" ]] && break 2
    done
    sleep 1
  done
  echo "${hit}"
}

# 快速单次检索（不重试），用于批量扫子请求
grep_log_fast() {
  local rid="$1" d hit
  for d in "${LOG_DIRS[@]}"; do
    hit="$(grep -rFl -e "${rid}" -- "${d}" 2>/dev/null | head -1 || true)"
    [[ -n "${hit}" ]] && { echo "${hit}"; return 0; }
  done
  return 0
}

# 只输出精选字段；脱敏不可用时不回退到原始日志。
print_summary() {
  local rid="$1" file="$2"
  if ! command -v python3 >/dev/null 2>&1; then
    info '未找到 python3，省略日志摘要（命中结果不受影响）'
    return 0
  fi
  {
    grep -aF -e "${rid}" -- "${file}" 2>/dev/null || true
  } | E2E_SUMMARY_USER="${E2E_USER}" E2E_SUMMARY_PASS="${E2E_PASS}" python3 -c '
import itertools, json, os, re, sys
from urllib.parse import urlsplit

def redact(value, limit):
    text = str(value or "")
    for name in ("E2E_SUMMARY_USER", "E2E_SUMMARY_PASS"):
        secret = os.environ.get(name)
        if secret:
            text = text.replace(secret, "[redacted]")
    text = re.sub(r"(?i)\bbearer\s+\S+", "Bearer [redacted]", text)
    text = re.sub(r"(?i)\b(?:authorization|cookie|(?:access[_-]?)?token|password|passwd|secret|signature|sign|api[_-]?key)\b[\"\x27]?\s*[:=]\s*.*", "[redacted]", text)
    text = re.sub(r"(?<!\d)(1[3-9]\d)\d{4}(\d{4})(?!\d)", r"\1****\2", text)
    return re.sub(r"[\x00-\x1f\x7f]", " ", text).strip()[:limit]

for line in itertools.islice(sys.stdin, 3):
    try:
        data = json.loads(line)
    except (ValueError, TypeError):
        print("  message=" + redact(line, 200))
        continue
    if not isinstance(data, dict):
        print("  [matched JSON entry]")
        continue
    try:
        url = urlsplit(str(data.get("url") or "")).path
    except ValueError:
        url = ""
    print("  [%s] %s req=%s url=%s" % (
        redact(data.get("@timestamp"), 64), redact(data.get("level"), 24),
        redact(data.get("request_id"), 96), redact(url, 120)))
    if data.get("message"):
        print("  message=" + redact(data["message"], 120))
' || info '日志摘要不可用，原始内容未输出'
}

matched=""
matched_rid=""
matched_origin=""

if [[ "${E2E_TRACE_MODE}" == "trace_id" ]]; then
  # trace_id 模式：以 X-Trace-Id 为主键，逐目录对账，输出跨服务命中统计
  matched_rid="${X_TRACE_ID}"
  matched_origin="trace_id"
  hit_count=0
  for d in "${LOG_DIRS[@]}"; do
    _f=""
    for _ in 1 2 3 4 5 6; do
      _f="$(grep -rFl -e "${X_TRACE_ID}" -- "${d}" 2>/dev/null | head -1 || true)"
      [[ -n "${_f}" ]] && break
      sleep 1
    done
    if [[ -n "${_f}" ]]; then
      hit_count=$((hit_count + 1))
      [[ -z "${matched}" ]] && matched="${_f}"
      echo "  [目录命中] ${d} -> ${_f}"
    else
      echo "  [目录未命中] ${d}"
    fi
  done
else
  # request_id 模式：先对「目标页 document 请求」对账
  matched="$(grep_log_by_rid "${X_REQ_ID}")"
  matched_rid="${X_REQ_ID}"
  matched_origin="document"

  # document 不落日志（如只读页无 Logger 埋点）时，回退到该页的子请求
  if [[ -z "${matched}" ]]; then
    info "document 请求未落日志（常见于只读页），回退抓子请求对账 ..."
    # 从 network 列表取同源子请求索引（排除 document 自身、跨域静态资源）
    TARGET_HOST="$(echo "${E2E_TARGET_URL}" | sed -E 's#^[a-z]+://([^/]+).*#\1#')"
    sub_idxs="$(playwright-cli requests 2>/dev/null | grep -oE '^[0-9]+\. \[(GET|POST)\] http[^ ]+' \
      | grep -E "://${TARGET_HOST}/" \
      | grep -vE "\[(GET|POST)\] ${E2E_TARGET_URL}[ ?#]?$" | grep -oE '^[0-9]+' | head -30 || true)"
    for idx in ${sub_idxs}; do
      rid="$(playwright-cli response-headers "${idx}" 2>/dev/null | hdr_val x-request-id || true)"
      [[ -z "${rid}" ]] && continue
      m="$(grep_log_fast "${rid}")"
      if [[ -n "${m}" ]]; then
        matched="${m}"
        matched_rid="${rid}"
        matched_origin="子请求(网络索引 ${idx})"
        break
      fi
    done
  fi
fi

# ------------------------------ 输出结论 -------------------------------
partial_trace=0
echo
if [[ "${E2E_TRACE_MODE}" == "trace_id" ]]; then
  if [[ ${hit_count} -gt 0 ]]; then
    if [[ ${hit_count} -eq ${#LOG_DIRS[@]} ]]; then
      ok "对账成功：X-Trace-Id 在全部 ${#LOG_DIRS[@]} 个指定目录命中"
    else
      partial_trace=1
      info "部分命中：X-Trace-Id 在 ${hit_count}/${#LOG_DIRS[@]} 个指定目录命中，不能确认完整链路"
    fi
    echo "  X-Trace-Id = ${matched_rid}"
    echo "  命中示例文件：${matched}"
    echo
    echo "--- 命中条目摘要 ---"
    print_summary "${matched_rid}" "${matched}"
    [[ ${hit_count} -lt ${#LOG_DIRS[@]} ]] && info "提示：部分目录未命中（该服务未落 trace 日志或不在链路上）。"
  else
    fail "对账失败：全部日志目录均未找到 trace_id"
    echo "  可能原因：各服务未接入 trace 上报、日志未 flush、trace 字段名不同（可用 E2E_LOG_DIR 调整目录）。"
    exit 1
  fi
elif [[ -n "${matched}" ]]; then
  ok "对账成功：响应头 X-Request-Id 与日志 request_id 一致"
  echo "  对账来源：${matched_origin}"
  echo "  X-Request-Id = ${matched_rid}"
  echo "  命中日志文件：${matched}"
  echo
  echo "--- 命中条目摘要 ---"
  print_summary "${matched_rid}" "${matched}"
  if [[ "${matched_origin}" != "document" ]]; then
    echo
    info "提示：目标页 document 请求本身未写日志（只读页无 Logger 埋点），改用其子请求对账。"
  fi
else
  fail "对账失败：日志中未找到 request_id"
  echo "  document 请求与全部子请求均未命中。可能原因：该页所有请求都未触发 Logger 落盘、"
  echo "  日志未 flush、或该项目 request_id 字段名/落盘位置不同（可用 E2E_LOG_DIR 调整）。"
  exit 1
fi

# ------------------------------ 收尾 --------------------------------
info "清理浏览器会话 ..."
playwright-cli close-all >/dev/null 2>&1 || true

echo
if [[ "$partial_trace" -eq 1 ]]; then
  fail "请求链路验证未通过：部分指定目录未命中"
  exit 1
fi
ok "e2e 请求链路验证完成（本地环境，追踪模式：${E2E_TRACE_MODE}）"
