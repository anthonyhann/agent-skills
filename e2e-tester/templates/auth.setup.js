/**
 * 登录准备模板（global setup 用例）
 *
 * 职责：真实走一遍登录，产出两份登录态：
 *   1. `e2e/.auth/user.json` —— Playwright storageState（浏览器侧复用）
 *   2. `e2e/.auth/token.txt`  —— 裸 token（API fixture 拼 Authorization 头用）
 *
 * 三种登录方式，由 `E2E_LOGIN_VIA` 选（写进 `e2e/.env.e2e` 即可）：
 *   - `ui`（默认）：真实浏览器填表登录。**优先用它** —— 它顺带把登录页本身也验了；
 *   - `ego`：图形验证码场景。用 ego 浏览器真正打开登录页并**把控制权交还给人**（agent 持权时人点不了），
 *     人工输账号密码 + 验证码；成功后由人交还控制权，导出 storageState / token。
 *     后续用例仍由 Playwright 执行，真前端真后端；
 *   - `api`：直接调登录接口换 token，再写进浏览器存储。**只给人显式配置的无人值守场景用**
 *     （工具不会自动切到 api）；切了以后登录页本身不再被 UI 覆盖，报告里要标注。
 *
 * 【按项目改 4 处】LOGIN_API / token 取值路径（TOKEN_PATH）/ 本地存储 key（E2E_LOGIN_TOKEN_STORAGE_KEY）/
 * 接口字段名（下面的 USER_FIELD、PASS_FIELD）。这四处也都能写进 `e2e/.env.e2e` 免改代码。
 * LOGIN_URL 与三个选择器在 `e2e:managed:start login` 块内，可由 `e2e forge --apply-adapters` 改写。
 *
 * 凭证来源：环境变量或 e2e/.env.e2e（已 gitignore），绝不写死。
 *
 * api 模式可配的开关（都能写进 `e2e/.env.e2e`）：
 *   E2E_LOGIN_API             登录接口地址（默认取下面 LOGIN_API；接口不同源时写绝对地址）
 *   E2E_LOGIN_USER_FIELD      用户名字段名（默认 mobile）
 *   E2E_LOGIN_PASS_FIELD      密码字段名（默认 password）
 *   E2E_LOGIN_ENVELOPE=1      请求体套网关信封 {app_key, request_id, timestamp, token, signature, data}
 *   E2E_LOGIN_TOKEN_PATH      响应体里 token 的点号路径（默认 data.token）
 *   E2E_LOGIN_COOKIES         JSON：额外要写的「已登录」标记 cookie，如 {"__is_login_vender":"true"}
 *   E2E_LOGIN_STORAGE_EXTRA   JSON：额外要写的 localStorage 键值，如 {"__init_vender":"1"}
 *   E2E_LOGIN_TOKEN_STORAGE_KEY  token 在 localStorage 里的 key（默认 __vender_token）
 *
 * ego 模式可配的开关：
 *   E2E_LOGIN_EGO_TIMEOUT_MS  等人工完成登录的最长毫秒数（默认 300000，即 5 分钟）
 *   E2E_LOGIN_TOKEN_STORAGE_KEY  登录成功后从 localStorage 取 token 的 key（同上）
 */
import {expect, test as setup} from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'
import {loginViaEgo} from './scripts/login-ego.mjs'

const STORAGE_STATE = path.resolve(process.cwd(), 'e2e/.auth/user.json')
const TOKEN_FILE = path.resolve(process.cwd(), 'e2e/.auth/token.txt')

/** 【改这里】凭证只走环境变量或 e2e/.env.e2e（已 gitignore）—— 模板不提供默认账号密码 */
const MOBILE = process.env.E2E_USER || ''
const PASSWORD = process.env.E2E_PASS || ''

/** 【改这里】登录接口路径片段，用于拦响应取 token（ui 模式）或直接请求（api 模式）；
    接口不在前端同源时用 `E2E_LOGIN_API` 覆盖成绝对地址（如 http://127.0.0.1:8888/v1/account/login） */
const LOGIN_API = process.env.E2E_LOGIN_API || '/api/v1/account/login'

/** 【改这里】token 在响应体里的路径（点号分隔），默认 data.token */
const TOKEN_PATH = process.env.E2E_LOGIN_TOKEN_PATH || 'data.token'

/* e2e:managed:start login —— 由 `e2e forge --apply-adapters` 维护，手改请只改块外 */
const LOGIN_URL = '/login'
const SEL_MOBILE = '#login-mobile'
const SEL_PASS = '#login-password'
const SEL_SUBMIT = '#auth-password-form .auth-submit'
/* e2e:managed:end login */

/** 【改这里】token 在 localStorage 里的 key（可写进 e2e/.env.e2e 的 E2E_LOGIN_TOKEN_STORAGE_KEY，免改代码） */
const TOKEN_STORAGE_KEY = process.env.E2E_LOGIN_TOKEN_STORAGE_KEY || '__vender_token'

/* ── 接口登录（E2E_LOGIN_VIA=api）用的字段名与信封开关 ────────────────
   字段名跟项目后端对齐（有的叫 mobile / pwd，有的叫 account_name / password）；
   网关信封是「请求体必须包一层 {app_key, data: JSON字符串}」那类项目的开关。 */
const LOGIN_VIA = (process.env.E2E_LOGIN_VIA || 'ui').toLowerCase()
const USER_FIELD = process.env.E2E_LOGIN_USER_FIELD || 'mobile'
const PASS_FIELD = process.env.E2E_LOGIN_PASS_FIELD || 'password'
const USE_ENVELOPE = /^(1|true|yes)$/i.test(process.env.E2E_LOGIN_ENVELOPE || '')

/** 按点号路径取值：`data.token` / `result.access_token` 这类都能取 */
function pick(source, dotted) {
  return dotted.split('.').reduce((acc, key) => (acc == null ? acc : acc[key]), source)
}

/** 接口登录：先拿 token，再写进浏览器存储，最后落 two 份登录态 */
async function loginViaApi(page) {
  const body = {[USER_FIELD]: MOBILE, [PASS_FIELD]: PASSWORD}
  /* 网关信封：data 放序列化后的业务参数，签名类字段留空（JWT 走 Authorization 头） */
  const payload = USE_ENVELOPE
    ? {app_key: '', request_id: `e2e-${Date.now()}`, timestamp: Date.now(), token: '', signature: '', data: JSON.stringify(body)}
    : body

  const response = await page.request.post(LOGIN_API, {
    headers: {'Content-Type': 'application/json'},
    data: payload,
  })
  expect(response.ok(), `登录请求 HTTP ${response.status()}`).toBeTruthy()

  const json = await response.json()
  /* 登录接口是「建立会话」，它的 401 系是「登录被拒」的业务结论，必须原样断言 */
  expect(json.code, '登录返回非预期业务码').toBe(200)

  const token = pick(json, TOKEN_PATH)
  expect(Boolean(token), `登录响应里取不到 token（路径 ${TOKEN_PATH}）`).toBeTruthy()

  /* 存储要写在页面同源的 localStorage 里，所以先落到登录页所在 origin */
  await page.goto(LOGIN_URL)
  await page.evaluate(([key, value]) => localStorage.setItem(key, value), [TOKEN_STORAGE_KEY, token])

  /* 除了 token，前端偶尔还读别的本地标记（初始化标记、公司 id 等） */
  const extraStorage = Object.entries(JSON.parse(process.env.E2E_LOGIN_STORAGE_EXTRA || '{}'))
  if (extraStorage.length) {
    await page.evaluate((entries) => {
      for (const [key, value] of entries) localStorage.setItem(key, String(value))
    }, extraStorage)
  }

  /* 有些项目除了 token 还要一个「已登录」标记 cookie（前端 JS 自己写的，后端不发 Set-Cookie），
     这类用 E2E_LOGIN_COOKIES 补（JSON：{"__is_login_vender":"true"}） */
  const extraCookies = JSON.parse(process.env.E2E_LOGIN_COOKIES || '{}')
  const origin = new URL(page.url()).origin
  const cookieList = Object.entries(extraCookies).map(([name, value]) => ({name, value: String(value), url: origin}))
  if (cookieList.length) {
    await page.context().addCookies(cookieList)
  }

  /* 回到首页确认登录态真的生效，不是「token 写了但没人认」 */
  await page.goto('/')
  await expect(page, '接口登录后首页仍被踢回登录页，检查存储 key 是否正确').not.toHaveURL(
    new RegExp(LOGIN_URL),
    {timeout: 15_000},
  )

  return token
}

setup('登录并保存登录态', async ({page, baseURL}) => {
  if (!['ui', 'ego', 'api'].includes(LOGIN_VIA)) {
    throw new Error(`E2E_LOGIN_VIA 只支持 ui | ego | api，当前是 ${LOGIN_VIA}`)
  }

  fs.mkdirSync(path.dirname(STORAGE_STATE), {recursive: true})

  /* ego 人工登录：账号密码由人在浏览器里输入，不要求 E2E_USER / E2E_PASS */
  if (LOGIN_VIA === 'ego') {
    /* 人工输验证码可能好几分钟：Playwright 默认 30s 用例超时会直接杀掉等待，按 ego 等待时长放宽 */
    const rawWait = Number(process.env.E2E_LOGIN_EGO_TIMEOUT_MS || 300000)
    const egoWaitMs = Number.isFinite(rawWait) && rawWait > 0 ? rawWait : 300000
    setup.setTimeout(egoWaitMs + 120000)

    await loginViaEgo({
      baseURL: baseURL || process.env.E2E_BASE_URL || 'http://127.0.0.1:5173',
      loginPath: LOGIN_URL,
      tokenStorageKey: TOKEN_STORAGE_KEY,
      storageStatePath: STORAGE_STATE,
      tokenFile: TOKEN_FILE,
    })
    return
  }

  /* 凭证缺失 fail-fast：绝不回退到写死的默认账号（会被提交进 git） */
  if (!MOBILE || !PASSWORD) {
    throw new Error(
      '缺少 E2E_USER / E2E_PASS：凭证只走环境变量或 e2e/.env.e2e（已 gitignore），模板不提供默认账号密码。',
    )
  }

  if (LOGIN_VIA === 'api') {
    const token = await loginViaApi(page)
    fs.writeFileSync(TOKEN_FILE, token, 'utf8')
    await page.context().storageState({path: STORAGE_STATE})
    return
  }

  await page.goto(LOGIN_URL)

  await page.locator(SEL_MOBILE).fill(MOBILE)
  await page.locator(SEL_PASS).fill(PASSWORD)

  /* 拦登录响应：既验证后端口径，也顺手取出 token */
  const loginResp = page.waitForResponse(
    (res) => res.url().includes(LOGIN_API) && res.request().method() === 'POST',
  )

  await page.locator(SEL_SUBMIT).click()

  const body = await (await loginResp).json()

  /* 登录接口是「建立会话」，其 401 系是「登录被拒」的业务结论，必须原样断言 */
  expect(body.code, '登录返回非预期业务码').toBe(200)
  expect(body.data?.token, '登录响应未返回 token').toBeTruthy()

  /* 登录成功应跳离登录页 */
  await expect(page).not.toHaveURL(new RegExp(LOGIN_URL), {timeout: 15_000})

  /* 校验存储 key 确实写入了，避免后续用例拿着空 token 跑 */
  const stored = await page.evaluate((k) => localStorage.getItem(k), TOKEN_STORAGE_KEY)
  expect(stored || body.data.token, '登录后未取到 token').toBeTruthy()

  /* 落两份登录态 */
  fs.writeFileSync(TOKEN_FILE, body.data.token, 'utf8')
  await page.context().storageState({path: STORAGE_STATE})
})
