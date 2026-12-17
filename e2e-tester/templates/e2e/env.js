/**
 * 把 e2e/.env.e2e 读进 process.env（凭证只落这个文件，已 gitignore）。
 *
 * 为什么需要它：Playwright 自己不读 .env 文件，`npx playwright test` 只认真实环境变量。
 * 没有这一层，「凭证只进 e2e/.env.e2e」就只是个说法 —— 直接跑用例仍会报「缺少 E2E_USER」。
 * 已存在的环境变量优先（CI 注入的凭证不会被文件覆盖）。
 */
import fs from 'node:fs'
import path from 'node:path'

export function loadE2eEnv(file = path.resolve(process.cwd(), 'e2e/.env.e2e')) {
  if (!fs.existsSync(file)) return
  for (const line of fs.readFileSync(file, 'utf8').split('\n')) {
    const text = line.trim()
    if (!text || text.startsWith('#')) continue
    const matched = /^([A-Za-z0-9_]+)\s*=\s*(.*)$/.exec(text)
    if (!matched) continue
    const [, key, raw] = matched
    if (process.env[key] !== undefined) continue
    process.env[key] = raw.replace(/^["']|["']$/g, '')
  }
}

export default loadE2eEnv
