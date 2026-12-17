/**
 * ego 浏览器人工登录（E2E_LOGIN_VIA=ego）
 *
 * 用途：登录页有图形验证码、UI 自动填表必然失败时，真正打开 ego 浏览器让人完成一次登录
 * （账号密码 + 图形验证码都由人输入），登录成功后把真实浏览器里的登录态导出成
 * Playwright storageState（`e2e/.auth/user.json`）与裸 token（`e2e/.auth/token.txt`）。
 * 后续用例仍由 Playwright 执行 —— 只有「造登录态」这一步换成人工，测试链路本身不走接口。
 *
 * 为什么分两段（开窗 + 轮询）而不是一个脚本原地 waitForControl：
 * ego 的约定是「用户接管控制权时，脚本那一轮就结束」，原地等待会被打断且拿不到任何结果，
 * 表现就是「交还控制权后没有任何反馈」。所以开窗后立即退出，再由父进程反复用
 * 新脚本回连同一个 TaskSpace 读状态 —— 用户什么时候交还都能被接住。
 *
 * 约束：
 *   - 需要本机安装 ego-browser（或用 EGO_BROWSER_BIN 指定绝对路径）；
 *   - 只导出 localStorage 与 cookie；token 若只存在 sessionStorage，Playwright storageState 装不下，
 *     需项目改用 localStorage 或显式设置 E2E_LOGIN_TOKEN_STORAGE_KEY 指向 localStorage 键；
 *   - CI / 无人值守环境没有人工可输码，直接 fail-fast，请显式改 E2E_LOGIN_VIA=api。
 */
import {spawn} from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'

const EGO_BIN = process.env.EGO_BROWSER_BIN || 'ego-browser'
const DEFAULT_TIMEOUT_MS = 300_000
const POLL_INTERVAL_MS = 2_000
const HEARTBEAT_MS = 10_000

/**
 * 启动 ego-browser 跑一段脚本，取回最后一行 JSON 输出。
 * console.log 在 ego 里可能落到 stderr（-e 模式下已验证），所以两路都收、逐行找可解析的 JSON。
 */
function runEgo(script, timeout) {
  return new Promise((resolve, reject) => {
    const child = spawn(EGO_BIN, ['nodejs', '-e', script], { stdio: ['ignore', 'pipe', 'pipe'] })
    let merged = ''
    const collect = (chunk) => {
      merged += chunk
    }
    child.stdout.setEncoding('utf8')
    child.stderr.setEncoding('utf8')
    child.stdout.on('data', collect)
    child.stderr.on('data', collect)
    const timer = setTimeout(() => {
      child.kill('SIGTERM')
      reject(new Error(`ego-browser 超时（${Math.round(timeout / 1000)} 秒）`))
    }, timeout)
    child.on('error', (error) => {
      clearTimeout(timer)
      reject(new Error(`无法启动 ego-browser：${error.message}（请确认已安装 ego-browser，或设置 EGO_BROWSER_BIN）`))
    })
    child.on('close', (code) => {
      clearTimeout(timer)
      if (code !== 0) {
        reject(new Error(`ego-browser 退出码 ${code ?? '未知'}（未输出浏览器原始日志）`))
        return
      }
      for (const line of merged.split('\n').reverse()) {
        const text = line.trim()
        if (!text.startsWith('{')) continue
        try {
          resolve(JSON.parse(text))
          return
        } catch (error) {
          /* 不是结果行（例如日志里的对象片段），继续往前找 */
        }
      }
      reject(new Error('ego-browser 未返回可解析结果'))
    })
  })
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

export function writePrivateState(file, contents) {
  fs.mkdirSync(path.dirname(file), {recursive: true, mode: 0o700})
  const {O_WRONLY, O_CREAT, O_NOFOLLOW, O_NONBLOCK} = fs.constants
  const fd = fs.openSync(file, O_WRONLY | O_CREAT | O_NOFOLLOW | O_NONBLOCK, 0o600)
  try {
    if (!fs.fstatSync(fd).isFile()) throw new Error('登录态目标必须是普通文件')
    fs.fchmodSync(fd, 0o600)
    fs.ftruncateSync(fd, 0)
    fs.writeFileSync(fd, contents, 'utf8')
  } finally {
    fs.closeSync(fd)
  }
}

/** 开窗并把控制权交给用户，立刻退出这一轮（不在脚本里等） */
function openAndHandOff(loginUrl) {
  /* 名字必须每次唯一：同名 TaskSpace 会被复用，而上一轮已交给用户的空间处于暂停态，agent 再也发不出命令 */
  const spaceName = `e2e 人工登录 ${new Date().toISOString()}`
  return runEgo(
    `
const task = await taskSpace(${JSON.stringify(spaceName)});
const page = await task.newPage();
await page.goto(${JSON.stringify(loginUrl)}, { timeout: 30000 });
console.log(JSON.stringify({ spaceId: task.spaceId }));
await task.handOff();
`,
    60_000,
  )
}

/** 只读取被测 origin 的必要存储和适用于被测页面的 Cookie。此函数也会在 ego 进程执行。 */
export async function readEgoState(page, {baseURL, loginUrl, tokenKey, storageKeys}) {
  const base = new URL(baseURL)
  const state = await page.evaluate(({origin, tokenKey, storageKeys}) => {
    if (location.origin !== origin) return {pending: true, reason: 'origin-mismatch'}
    if (!localStorage.getItem(tokenKey)) return {pending: true, reason: 'no-token'}
    const storage = storageKeys.flatMap((name) => {
      const value = localStorage.getItem(name)
      return value === null ? [] : [{name, value}]
    })
    return {origin: location.origin, pathname: location.pathname, storage}
  }, {origin: base.origin, tokenKey, storageKeys: [...new Set([tokenKey, ...storageKeys])]})
  if (state.pending) return state

  const current = new URL(base.origin)
  current.pathname = state.pathname
  const {cookies = []} = await page.cdp('Network.getCookies', {
    urls: [...new Set([base.href, current.href, loginUrl])],
  })
  return {
    ready: true,
    origin: state.origin,
    storage: state.storage,
    cookies: cookies.filter((item) => !item.partitionKey && !item.partitionKeyOpaque).map((item) => ({
      name: item.name,
      value: item.value,
      domain: item.domain,
      path: item.path,
      expires: typeof item.expires === 'number' ? item.expires : -1,
      httpOnly: Boolean(item.httpOnly),
      secure: Boolean(item.secure),
      sameSite: ['Strict', 'Lax', 'None'].includes(item.sameSite) ? item.sameSite : 'Lax',
    })),
  }
}

/** 用户还持着控制权时继续等待，不抢控制权。 */
function pollOnce(spaceId, scope) {
  return runEgo(
    `
const ID = ${JSON.stringify(spaceId)};
const SCOPE = ${JSON.stringify(scope)};
const entry = (await listTaskSpaces()).find((item) => item.id === ID);
if (!entry) {
  console.log(JSON.stringify({ pending: true, reason: "space-missing" }));
} else if (entry.ownership === "agentDelegatedToUser") {
  console.log(JSON.stringify({ pending: true, reason: "user-control" }));
} else {
  const task =
    entry.ownership === "user"
      ? await claimTaskSpace(ID)
      : entry.ownership === "agentDelegatedToUser"
        ? null
        : await taskSpace(ID);
  if (!task) {
    console.log(JSON.stringify({ pending: true, reason: "user-control" }));
  } else {
    const page =
      (await task.pages())[0] ??
      (await task.adopt((await task.tabs())[0].page));
    const state = await (${readEgoState.toString()})(page, SCOPE);
    console.log(JSON.stringify(state));
    if (state.ready) await task.finish({}).catch(() => {});
  }
}
`,
    60_000,
  )
}

/**
 * 打开 ego 浏览器等人工登录，成功后就地导出两份登录态。
 * @returns {Promise<{token: string, storageStatePath: string}>}
 */
export async function loginViaEgo({
  baseURL,
  loginPath,
  tokenStorageKey,
  storageStatePath,
  tokenFile,
  timeoutMs,
}) {
  if (process.env.CI && !process.env.E2E_LOGIN_EGO_ALLOW_CI) {
    throw new Error(
      'CI 环境不能用 ego 人工登录（没有人工输入图形验证码）。请显式设置 E2E_LOGIN_VIA=api，' +
        '或设 E2E_LOGIN_EGO_ALLOW_CI=1 后确保有可交互的浏览器。',
    )
  }
  if (!tokenStorageKey) {
    throw new Error('E2E_LOGIN_TOKEN_STORAGE_KEY 为空：ego 登录后需要它从 localStorage 取 token')
  }

  const base = new URL(baseURL)
  const login = new URL(loginPath, base)
  if (!['http:', 'https:'].includes(base.protocol) || login.origin !== base.origin || base.username || base.password || login.username || login.password) {
    throw new Error('ego 登录页必须与被测站点同源，且 URL 不得携带凭证')
  }
  const basePage = new URL(base.origin)
  basePage.pathname = base.pathname
  const loginPage = new URL(base.origin)
  loginPage.pathname = login.pathname
  const loginUrl = login.href
  const scope = {
    baseURL: basePage.href,
    loginUrl: loginPage.href,
    tokenKey: tokenStorageKey,
    storageKeys: (process.env.E2E_LOGIN_EGO_STORAGE_KEYS || '').split(',').map((key) => key.trim()).filter(Boolean),
  }
  const waitMs = (() => {
    const raw = Number(timeoutMs ?? process.env.E2E_LOGIN_EGO_TIMEOUT_MS ?? DEFAULT_TIMEOUT_MS)
    return Number.isFinite(raw) && raw > 0 ? raw : DEFAULT_TIMEOUT_MS
  })()

  console.error('')
  console.error('┌─ ego 人工登录 ────────────────────────────────────────────────')
  console.error(`│ 正在打开 ego 浏览器：${loginPage.href}`)
  console.error('│ 1) 在浏览器里输入账号密码（有图形验证码就一并输入）；')
  console.error('│ 2) 登录成功后点 ego 的「交还控制权 / 继续」；')
  console.error('│ 3) 我每 2 秒回连一次读状态，交还后会打印进度，别关窗口。')
  console.error(`│ 等待上限 ${Math.round(waitMs / 1000)} 秒（E2E_LOGIN_EGO_TIMEOUT_MS 可调）。`)
  console.error('└───────────────────────────────────────────────────────────────')

  const opened = await openAndHandOff(loginUrl)
  const spaceId = opened?.spaceId
  if (spaceId === undefined || spaceId === null) {
    throw new Error('ego 未返回 TaskSpace id，无法回连读取登录态')
  }

  const startedAt = Date.now()
  let lastBeat = startedAt
  let lastPending = ''
  let result = null
  while (Date.now() - startedAt < waitMs) {
    await sleep(POLL_INTERVAL_MS)
    let poll
    try {
      poll = await pollOnce(spaceId, scope)
    } catch (error) {
      /* 回连失败多半是用户还持着控制权 / 窗口刚关，继续等，最后一次超时再报 */
      lastPending = `回连失败：${error.message}`
      poll = { pending: true, reason: 'poll-error' }
    }
    if (poll?.ready) {
      result = poll
      break
    }
    const reason = poll?.reason || 'waiting'
    if (reason === 'no-token') lastPending = `被测站点的 localStorage 还没有 ${tokenStorageKey}`
    else if (reason === 'origin-mismatch') lastPending = '请回到被测站点后再交还控制权，未读取其他站点的登录态'
    else if (reason === 'user-control') lastPending = '你还在操作浏览器（登录完成后请点「交还控制权」）'
    else if (reason === 'space-missing') lastPending = 'ego 的 TaskSpace 不见了（窗口被关掉了吗）'
    else if (reason !== 'poll-error') lastPending = '等待登录完成'

    if (Date.now() - lastBeat >= HEARTBEAT_MS) {
      lastBeat = Date.now()
      console.error(`[ego] ${lastPending} · 已等待 ${Math.round((Date.now() - startedAt) / 1000)} 秒`)
    }
  }

  if (!result) {
    /* 超时收尾：把这次开出来的窗口关掉，避免留一个没人管的浏览器 */
    await runEgo(
      `
const ID = ${JSON.stringify(spaceId)};
const task =
  (await takeOverTaskSpace(ID).catch(() => null)) ||
  (await claimTaskSpace(ID).catch(() => null)) ||
  (await taskSpace(ID).catch(() => null));
if (task) await task.finish({}).catch(() => {});
console.log(JSON.stringify({ closed: Boolean(task) }));
`,
      20_000,
    ).catch(() => {})
    throw new Error(
      `等待人工登录超时（${Math.round(waitMs / 1000)} 秒）。最后状态：${lastPending || '未拿到登录态'}。` +
        `若登录成功但一直停在这里，请在 DevTools 里确认 token 键名是 ${tokenStorageKey}，` +
        '并写进 e2e/.env.e2e 的 E2E_LOGIN_TOKEN_STORAGE_KEY。',
    )
  }

  if (result.origin !== base.origin) throw new Error('ego 登录态不属于被测站点，拒绝写入')
  const token = result.storage?.find(({name}) => name === tokenStorageKey)?.value
  if (!token) {
    throw new Error(`登录后 localStorage 里没有 ${tokenStorageKey}，请检查 E2E_LOGIN_TOKEN_STORAGE_KEY`)
  }

  const state = {
    cookies: result.cookies || [],
    origins: [
      {
        origin: base.origin,
        localStorage: result.storage,
      },
    ],
  }
  writePrivateState(storageStatePath, JSON.stringify(state, null, 2))
  writePrivateState(tokenFile, token)
  console.error(`[ego] 登录态已写入 ${storageStatePath}（cookie ${state.cookies.length} 条，localStorage ${state.origins[0].localStorage.length} 项）`)
  console.error(`[ego] token 已写入 ${tokenFile}`)

  return { token, storageStatePath }
}
