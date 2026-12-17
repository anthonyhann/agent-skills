/**
 * Playwright e2e 配置模板（通用，复制到项目根目录后按需改 3 个常量）
 *
 * 设计取舍（都是踩过坑之后的结论，别轻易改回去）：
 *   1. 复用系统 Chrome（channel: 'chrome'）
 *      内网自签证书会让 `playwright install` 下载内核失败（DEPTH_ZERO_SELF_SIGNED_CERT）。
 *      系统已装 Chrome 时用它最稳，也不额外占几百 MB。
 *   2. 不开视频录制
 *      video 依赖 ffmpeg 二进制，同样下不动；失败留证用 trace + 截图足够定位。
 *   3. 登录态走 setup 项目 + storageState
 *      业务用例不重复登录、不依赖验证码；dependencies 保证 setup 先跑。
 *   4. baseURL 指向本地 dev server（走它的 proxy）
 *      绕过 proxy 直连后端会让「浏览器真实路径」和「测试路径」口径分叉，测了个假链路。
 */
import {defineConfig, devices} from '@playwright/test'
/* 先读 e2e/.env.e2e：凭证与地址都从那里来，Playwright 自己不读 .env */
import {loadE2eEnv} from './e2e/env.js'

loadE2eEnv()

/* e2e:managed:start baseURL —— 由 `e2e forge --apply-adapters` 维护 */
/** 【改这里】被测站点地址 */
const BASE_URL = process.env.E2E_BASE_URL || 'http://localhost:5173'
/* e2e:managed:end baseURL */
/** 编排器按 runId 注入；手工执行使用独立 manual 目录 */
const RUN_DIR = process.env.E2E_RUN_DIR || 'e2e/artifacts/manual'

/** 【改这里】登录态落盘位置（已 gitignore，勿提交） */
export const STORAGE_STATE = 'e2e/.auth/user.json'

export default defineConfig({
  testDir: './e2e',
  fullyParallel: true,
  /* 本地默认 2 并发，避免 dev server 抖动；CI 串行便于读日志 */
  workers: process.env.CI ? 1 : 2,
  forbidOnly: !!process.env.CI,
  /* 真 flaky 才重试；用重试掩盖 bug 会让缺陷潜伏到线上 */
  retries: process.env.CI ? 2 : 0,
  timeout: 30_000,
  expect: {timeout: 10_000},

  reporter: [
    ['list'],
    ['html', {outputFolder: `${RUN_DIR}/report`, open: 'never'}],
    ['json', {outputFile: `${RUN_DIR}/results.json`}],
    ['junit', {outputFile: `${RUN_DIR}/junit.xml`}],
  ],
  outputDir: `${RUN_DIR}/test-results`,

  use: {
    baseURL: BASE_URL,
    /* 本地默认不重试，失败也必须留 Trace，不能只靠截图猜原因 */
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    /* 不录像：ffmpeg 在内网/受限环境常见缺失 */
    locale: 'zh-CN',
    timezoneId: 'Asia/Shanghai',
    actionTimeout: 10_000,
    navigationTimeout: 20_000,
  },

  projects: [
    /* ① 登录准备：只产出 storageState，不产出用例 */
    {
      name: 'setup',
      testMatch: /auth\.setup\.js/,
      use: {...devices['Desktop Chrome'], channel: 'chrome'},
    },

    /* ② 业务用例：复用 setup 的登录态 */
    {
      name: 'chromium',
      testMatch: /specs\/.*\.spec\.js/,
      dependencies: ['setup'],
      use: {
        ...devices['Desktop Chrome'],
        channel: 'chrome',
        storageState: STORAGE_STATE,
      },
    },
  ],

  /* 需要自动拉起 dev server 时打开（会先探测 URL 是否已可访问） */
  // webServer: {
  //   command: 'npm run dev',
  //   url: BASE_URL,
  //   reuseExistingServer: !process.env.CI,
  //   timeout: 60_000,
  // },
})
