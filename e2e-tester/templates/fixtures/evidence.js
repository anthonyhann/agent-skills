/**
 * 脱敏证据 fixture：记录 API 元数据、console/pageerror，并与 Playwright 测试关联。
 * 默认不采集请求体、响应体、Authorization、手机号等敏感内容。
 */
import {expect, test as base} from '@playwright/test'
import fs from 'node:fs'

const SECRET_PARAM = /(authorization|password|passwd|secret|token|mobile)/i
const API_PREFIX = process.env.E2E_API_PATH_PREFIX || '/api/'

function safeText(value) {
  return String(value)
    .replace(/Bearer\s+[A-Za-z0-9._~-]+/gi, 'Bearer [REDACTED]')
    .replace(/\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b/g, '[REDACTED_JWT]')
    .replace(
      /(["']?(?:token|password|passwd|secret|authorization)["']?\s*[:=]\s*["']?)[^"',\s}]+/gi,
      '$1[REDACTED]',
    )
    .replace(/\b1\d{10}\b/g, '[REDACTED_MOBILE]')
}

function safeUrl(raw) {
  try {
    const url = new URL(raw)
    for (const key of url.searchParams.keys()) {
      if (SECRET_PARAM.test(key)) url.searchParams.set(key, '[REDACTED]')
    }
    return `${url.origin}${url.pathname}${url.search}`.replace(/\b1\d{10}\b/g, '[REDACTED_MOBILE]')
  } catch {
    return '[INVALID_URL]'
  }
}

export const test = base.extend({
  evidence: [
    async ({ page }, use, testInfo) => {
      const network = []
      const apiCalls = []
      const consoleErrors = []
      const pageErrors = []

      page.on('response', (response) => {
        const headers = response.headers()
        const url = safeUrl(response.url())
        if (!url.includes(API_PREFIX)) return
        network.push({
          method: response.request().method(),
          url,
          status: response.status(),
          requestId: headers['x-request-id'] || '',
          traceId: headers['x-trace-id'] || '',
        })
      })
      page.on('console', (message) => {
        if (message.type() === 'error') consoleErrors.push(safeText(message.text()).slice(0, 500))
      })
      page.on('pageerror', (error) => pageErrors.push(safeText(error.message || error).slice(0, 500)))

      const recorder = {
        recordApi(entry) {
          apiCalls.push({
            module: entry.module || '',
            command: entry.command || '',
            requestId: entry.requestId || '',
            httpStatus: entry.httpStatus || 0,
            businessCode: entry.businessCode ?? null,
          })
        },
      }

      await use(recorder)

      const file = testInfo.outputPath('evidence.json')
      fs.writeFileSync(
        file,
        `${JSON.stringify(
          {
            version: 1,
            testId: testInfo.testId,
            title: testInfo.title,
            runId: process.env.E2E_RUN_ID || 'manual',
            status: testInfo.status || 'unknown',
            network: network.slice(0, 200),
            apiCalls: apiCalls.slice(0, 200),
            consoleErrors: consoleErrors.slice(0, 100),
            pageErrors: pageErrors.slice(0, 100),
          },
          null,
          2,
        )}\n`,
        'utf8',
      )
      await testInfo.attach('evidence', { path: file, contentType: 'application/json' })
    },
    { auto: true },
  ],
})

export { expect }

