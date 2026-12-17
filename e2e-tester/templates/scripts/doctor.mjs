#!/usr/bin/env node
/** 通用最小预检：被测站点可达 **且是被测站点本身**。
 *  项目专属 DB/Redis/种子检查在本文件扩展。
 *  为什么查端口：模板里的 baseURL 是 5173，新项目端口通常不同；
 *  光看 HTTP 200 会把「端口上恰好跑着的别的项目」判成绿（实测踩过）。 */
import fs from 'node:fs'
import path from 'node:path'
import process from 'node:process'

/* 地址优先级：E2E_BASE_URL（verify 显式注入）> 项目契约 acceptance.config.json > 模板默认 */
const readConfigBaseURL = () => {
  try {
    const config = JSON.parse(fs.readFileSync(path.join(process.cwd(), 'e2e/acceptance.config.json'), 'utf8'))
    return config.baseURL || ''
  } catch {
    return ''
  }
}
const baseURL = process.env.E2E_BASE_URL || readConfigBaseURL() || 'http://localhost:5173'
const fail = (message) => {
  console.error(`[e2e-doctor] ${message}`)
  process.exitCode = 1
}

const portOf = (url) => {
  try {
    return new URL(url).port || ''
  } catch {
    return ''
  }
}

/* vite 端口是项目事实，baseURL 与它不一致说明配置没改到位 */
let vitePort = ''
for (const name of ['vite.config.js', 'vite.config.mjs', 'vite.config.ts']) {
  const file = path.join(process.cwd(), name)
  if (!fs.existsSync(file)) continue
  const matched = fs.readFileSync(file, 'utf8').match(/port\s*:\s*(\d{2,5})/)
  if (matched) {
    vitePort = matched[1]
    break
  }
}
if (vitePort && portOf(baseURL) && portOf(baseURL) !== vitePort) {
  fail(`baseURL 端口 ${portOf(baseURL)} 与 vite 端口 ${vitePort} 不一致（${baseURL}）：改 e2e/acceptance.config.json 或 E2E_BASE_URL`)
}

try {
  const response = await fetch(baseURL, {signal: AbortSignal.timeout(5000), redirect: 'manual'})
  if (response.status >= 500) throw new Error(`HTTP ${response.status}`)
  const html = await response.text()
  const title = (html.match(/<title>([^<]*)<\/title>/i) || [null, ''])[1].trim()
  console.log(JSON.stringify({ok: !process.exitCode, check: 'baseURL', baseURL, status: response.status, title}))
} catch (error) {
  fail(`被测站点不可达 ${baseURL}: ${error.message}`)
}
