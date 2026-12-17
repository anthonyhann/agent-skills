/**
 * API fixture 模板 —— 让用例能做「接口层断言」而不手搓 HTTP
 *
 * 为什么必须有这一层：
 *   功能级 e2e 的失败经常分不清是「接口错」还是「页面渲染错」。
 *   先打一次接口确认数据面，再断言页面，失败时一眼能定位。
 *
 * 本模板覆盖两类项目：
 *   A. 普通 REST（Authorization + 业务 JSON）    → 保持 envelope 关闭
 *   B. 网关信封模式（如团队 developer-api）     → 打开 ENVELOPE
 *
 * 【按项目改】BASE_PATH / ENVELOPE / 成功码 / token 来源
 */
import {expect, test as base} from './evidence.js'
import fs from 'node:fs'
import path from 'node:path'

/* ── 项目配置区 ───────────────────────────────────────────── */

/** 【改这里】接口前缀（走 dev server proxy 的相对路径） */
const BASE_PATH = '/api/v1'

/**
 * 【改这里】是否使用网关信封
 *
 * 团队 developer-api 口径：所有 `/v1/{channel}/{command}` 请求体不是业务 JSON，
 * 而是 `{app_key, request_id, timestamp(毫秒), token:'', signature:'', data:JSON字符串}`，
 * 少任一字段 → 400 `field "app_key" is not set`（不走业务信封，极易误判为后端挂了）。
 * 普通 REST 项目保持 false。
 */
const ENVELOPE = true

/** 【改这里】业务成功码 */
const SUCCESS_CODE = 200

/** 【改这里】token 文件（由 auth.setup.js 产出） */
const TOKEN_FILE = path.resolve(process.cwd(), 'e2e/.auth/token.txt')

/* ── 内部实现 ─────────────────────────────────────────────── */

const genRequestId = () => globalThis.crypto.randomUUID()

export function buildEnvelope(params = {}) {
  return {
    app_key: '',
    request_id: genRequestId(),
    timestamp: Date.now(),
    token: '',
    signature: '',
    /* 必须是字符串，不是对象 */
    data: JSON.stringify(params ?? {}),
  }
}

const readToken = () => (fs.existsSync(TOKEN_FILE) ? fs.readFileSync(TOKEN_FILE, 'utf8').trim() : '')

/**
 * 扩展 test：注入 `api` fixture
 *
 *   api.call(module, command, params)  → 已判成功，返回业务 data；失败抛错带后端 message
 *   api.raw(module, command, params)   → 原始 { status, body }；用于断言失败场景
 *
 * 若项目是普通 REST（ENVELOPE=false），调用签名按 `api.call(path, params)` 理解即可，
 * 下面的 path 拼接会自动少一层。
 */
export const test = base.extend({
  api: async ({request, evidence}, use) => {
    const token = readToken()

    const headers = {'Content-Type': 'application/json', Accept: 'application/json'}
    if (token) headers.Authorization = `Bearer ${token}`

    /** 拼路径：信封模式多一段 module */
    const buildUrl = (module, command) =>
      ENVELOPE ? `${BASE_PATH}/${module}/${command}` : `${BASE_PATH}/${module}`

    /** 拼请求体：信封模式包一层，普通 REST 直发业务参数 */
    const buildPayload = (params) => (ENVELOPE ? buildEnvelope(params) : params)

    const post = async (module, command, params, extraHeaders = {}) => {
      const payload = buildPayload(params)
      const res = await request.post(buildUrl(module, command), {
        headers: {...headers, ...extraHeaders},
        data: payload,
        failOnStatusCode: false,
      })
      const body = await res.json().catch(() => null)
      evidence.recordApi({
        module,
        command,
        requestId: ENVELOPE ? payload.request_id : res.headers()['x-request-id'],
        httpStatus: res.status(),
        businessCode: body?.code,
      })
      return {res, body}
    }

    const call = async (module, command, params = {}, options = {}) => {
      const {res, body} = await post(module, command, params, options.headers)

      if (!body || Number(body.code) !== SUCCESS_CODE) {
        throw new Error(
          `接口 ${module}/${command} 失败: HTTP ${res.status()} code=${body?.code} message=${body?.message}`,
        )
      }
      return body.data
    }

    const raw = async (module, command, params = {}, options = {}) => {
      const {res, body} = await post(module, command, params, options.headers)
      return {status: res.status(), body}
    }

    await use({call, raw, token})
  },
})

export {expect}
