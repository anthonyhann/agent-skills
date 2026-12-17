import assert from 'node:assert/strict'
import {spawnSync} from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import test, {after} from 'node:test'
import {fileURLToPath} from 'node:url'
import {runInNewContext} from 'node:vm'

import {
  collectEvidence,
  evaluateGate,
  globToRegExp,
  loadProject,
  main,
  selectImpact,
  summarize,
} from '../e2e-acceptance.mjs'
import {readEgoState, writePrivateState} from '../../templates/scripts/login-ego.mjs'

const tempProjects = []
after(() => {
  for (const project of tempProjects) fs.rmSync(project, { recursive: true, force: true })
})

function fixtureProject(overrides = {}) {
  const project = fs.mkdtempSync(path.join(os.tmpdir(), 'e2e-acceptance-'))
  tempProjects.push(project)
  const config = {
    version: 1,
    environment: 'local',
    baseURL: 'http://localhost:5173',
    suites: {
      smoke: { grep: '@smoke', write: false },
      affected: { fallback: 'smoke' },
      regression: { write: true },
    },
    impact: [{ paths: ['src/views/apps/'], files: ['e2e/specs/apps.spec.js'] }],
    ...overrides,
  }
  fs.mkdirSync(path.join(project, 'e2e'), { recursive: true })
  fs.writeFileSync(path.join(project, 'e2e/acceptance.config.json'), JSON.stringify(config))
  return project
}

function resultTest(overrides = {}) {
  return {
    id: 'test-1',
    title: 'F. 应用 > E-01 创建应用',
    file: 'e2e/specs/e.spec.js',
    expectedStatus: 'passed',
    status: 'passed',
    expected: true,
    errors: [],
    attachments: [],
    ...overrides,
  }
}

test('相对路径 CLI 调用会真正进入主流程', () => {
  const cli = fileURLToPath(new URL('../e2e-acceptance.mjs', import.meta.url))
  const relative = path.relative(process.cwd(), cli)
  const result = spawnSync(process.execPath, [relative, '--help'], { encoding: 'utf8' })
  assert.equal(result.status, 0)
  assert.match(result.stdout, /doctor/)
  assert.match(result.stdout, /--allow-write/)
})

test('路径 glob 支持目录、双星和精确文件', () => {
  assert.ok(globToRegExp('src/views/apps/').test('src/views/apps/form.vue'))
  assert.ok(globToRegExp('src/**/*.js').test('src/api/app.js'))
  assert.ok(globToRegExp('src/api/http.js').test('src/api/http.js'))
  assert.equal(globToRegExp('src/views/apps/').test('src/views/app-detail/index.vue'), false)
})

test('影响面无命中回落 smoke，有命中合并文件', () => {
  const project = fixtureProject()
  const context = loadProject(project)
  const fallback = selectImpact(context, ['README.md'])
  assert.equal(fallback.fallback, true)
  assert.equal(fallback.suite.name, 'smoke')

  const selected = selectImpact(context, ['src/views/apps/form.vue'])
  assert.equal(selected.fallback, false)
  assert.deepEqual(selected.suite.files, ['e2e/specs/apps.spec.js'])
})

test('全局变更可以提升到 regression', () => {
  const project = fixtureProject({
    impact: [
      { paths: ['src/api/http.js'], suite: 'regression' },
      { paths: ['src/views/apps/'], files: ['e2e/specs/apps.spec.js'] },
    ],
  })
  const selected = selectImpact(loadProject(project), ['src/api/http.js', 'src/views/apps/form.vue'])
  assert.equal(selected.suite.name, 'regression')
})

test('结果汇总区分普通通过、已知缺陷和修复后的 unexpected pass', () => {
  const project = fixtureProject({
    cases: [{ id: 'E-01', knownIssue: { issue: 'BUG-1', severity: 'P1' } }],
  })
  const context = loadProject(project)
  const known = summarize(context, [resultTest({ expectedStatus: 'failed', status: 'failed' })])
  assert.equal(known.summary.knownIssues, 1)
  assert.equal(known.summary.passed, 0)

  const fixed = summarize(context, [resultTest({ expectedStatus: 'failed', status: 'passed', expected: false })])
  assert.equal(fixed.summary.fixedKnownIssues, 1)
  assert.equal(
    evaluateGate({ run: { status: 'finished' }, summary: fixed.summary, tests: fixed.rows }).passed,
    false,
  )
})

test('release gate 阻断未豁免 P0/P1，接受未过期人工豁免', () => {
  const issue = { issue: 'BUG-1', severity: 'P0' }
  const bundle = {
    run: { status: 'finished' },
    summary: { total: 1, failed: 0, fixedKnownIssues: 0 },
    tests: [{ title: 'E-01', category: 'known-issue', knownIssue: issue }],
  }
  assert.equal(evaluateGate(bundle, 'release').passed, false)
  issue.waiver = { approver: 'leader', expires: '2099-12-31' }
  assert.equal(evaluateGate(bundle, 'release').passed, true)
  issue.waiver.expires = '2000-01-01'
  assert.equal(evaluateGate(bundle, 'release').passed, false)
})

test('空跑和环境阻塞即使没有失败用例也不通过', () => {
  const empty = { run: { status: 'finished' }, summary: { total: 0 }, tests: [] }
  assert.match(evaluateGate(empty, 'pr').reasons.join(), /用例总数为 0/)
  assert.equal(evaluateGate(empty, 'release').passed, false)
  const blocked = { ...empty, run: { status: 'env-blocked' }, summary: { total: 1 } }
  assert.match(evaluateGate(blocked, 'pr').reasons.join(), /环境预检失败/)
})

test('release gate 阻断未登记的 expected failure', () => {
  const bundle = {
    run: { status: 'finished' },
    summary: { total: 1, failed: 0, fixedKnownIssues: 0, expectedFailures: 1 },
    tests: [{ title: 'X-01', category: 'expected-failure', knownIssue: null }],
  }
  assert.equal(evaluateGate(bundle, 'pr').passed, true)
  assert.equal(evaluateGate(bundle, 'release').passed, false)
})

test('collect 合并证据并脱敏 token、密码和手机号', () => {
  const project = fixtureProject()
  const context = loadProject(project)
  const runDir = path.join(project, 'e2e/artifacts/run-1')
  fs.mkdirSync(path.join(runDir, 'test-results/case'), { recursive: true })
  fs.writeFileSync(path.join(runDir, 'run.json'), JSON.stringify({ id: 'run-1', status: 'failed' }))
  fs.writeFileSync(
    path.join(runDir, 'results.json'),
    JSON.stringify({
      suites: [{
        title: 'F',
        specs: [{
          title: 'E-01 创建应用',
          file: 'e2e/specs/e.spec.js',
          ok: false,
          tests: [{
            id: 'test-1',
            expectedStatus: 'passed',
            results: [{ status: 'failed', errors: [{ message: 'token=secret-token 13800000001' }] }],
          }],
        }],
      }],
    }),
  )
  fs.writeFileSync(
    path.join(runDir, 'test-results/case/evidence.json'),
    JSON.stringify({ testId: 'test-1', authorization: 'Bearer secret-token', apiCalls: [] }),
  )
  const bundle = collectEvidence(context, runDir)
  assert.equal(bundle.failures[0].evidence.length, 1)
  const serialized = JSON.stringify(bundle)
  assert.equal(serialized.includes('secret-token'), false)
  assert.equal(serialized.includes('13800000001'), false)
})

test('doctor 失败时不会调用 Playwright', () => {
  const capture = path.join(fixtureProject(), 'called')
  const project = path.dirname(capture)
  fs.mkdirSync(path.join(project, 'node_modules/.bin'), { recursive: true })
  fs.writeFileSync(path.join(project, 'node_modules/.bin/playwright'), `#!/bin/sh\ntouch "${capture}"\n`)
  fs.chmodSync(path.join(project, 'node_modules/.bin/playwright'), 0o755)
  const configPath = path.join(project, 'e2e/acceptance.config.json')
  const config = JSON.parse(fs.readFileSync(configPath, 'utf8'))
  config.doctor = { command: process.execPath, args: ['-e', 'process.exit(1)'] }
  fs.writeFileSync(configPath, JSON.stringify(config))
  assert.throws(() => main(['run', '--project', project]), (error) => error.exitCode === 3)
  assert.equal(fs.existsSync(capture), false)
})

test('跨服务 trace 必须命中全部指定目录，部分命中不会给出通过', () => {
  const project = fixtureProject()
  const bin = path.join(project, 'bin')
  const scripts = path.join(project, 'scripts')
  const first = path.join(project, 'service-a')
  const second = path.join(project, 'service-b')
  for (const dir of [bin, scripts, first, second]) fs.mkdirSync(dir)
  fs.copyFileSync(new URL('../e2e-request-verify.sh', import.meta.url), path.join(scripts, 'verify.sh'))
  fs.writeFileSync(path.join(bin, 'sleep'), '#!/bin/sh\nexit 0\n', {mode: 0o755})
  fs.writeFileSync(path.join(bin, 'playwright-cli'), `#!/bin/sh
case "$1" in
  eval) printf '%s\\n' 'http://localhost:5173/home' ;;
  requests) printf '%s\\n' '1. [GET] http://localhost:5173/home' ;;
  response-headers) printf '%s\\n' 'X-Trace-Id: trace-fixture-1' ;;
esac
`, {mode: 0o755})
  const env = {
    ...process.env,
    PATH: `${bin}${path.delimiter}${process.env.PATH}`,
    TMPDIR: project,
    E2E_LOGIN_URL: 'http://localhost:5173/login',
    E2E_TARGET_URL: 'http://localhost:5173/home',
    E2E_USER: 'fixture-user',
    E2E_PASS: 'fixture-pass',
    E2E_LOG_DIR: `${first},${second}`,
    E2E_TRACE_MODE: 'trace_id',
  }
  const run = () => spawnSync('bash', [path.join(scripts, 'verify.sh')], {encoding: 'utf8', env})
  const missed = run()
  assert.equal(missed.status, 1, missed.stdout + missed.stderr)
  assert.match(missed.stdout, /全部日志目录均未找到/)
  fs.writeFileSync(path.join(first, 'service.log'), '{"trace_id":"trace-fixture-1"}\n')
  const partial = run()
  assert.equal(partial.status, 1, partial.stdout + partial.stderr)
  assert.match(partial.stdout, /部分命中.*1\/2/)
  assert.doesNotMatch(partial.stdout, /对账成功|请求链路验证完成/)
  fs.writeFileSync(path.join(second, 'service.log'), '{"trace_id":"trace-fixture-1"}\n')
  const complete = run()
  assert.equal(complete.status, 0, complete.stdout + complete.stderr)
  assert.match(complete.stdout, /对账成功.*全部 2 个指定目录/)
})

test('ego 预检只豁免人工输入的账号密码，其他必填项和 UI/API 的凭证仍拦截', () => {
  const requiredEnv = ['E2E_USER', 'E2E_PASS', 'E2E_TEST_REQUIRED']
  const project = fixtureProject({requiredEnv})
  const bin = path.join(project, 'node_modules/.bin/playwright')
  fs.mkdirSync(path.dirname(bin), {recursive: true})
  fs.writeFileSync(bin, '#!/bin/sh\nexit 0\n', {mode: 0o755})
  const cli = fileURLToPath(new URL('../e2e-acceptance.mjs', import.meta.url))
  const env = {...process.env}
  for (const key of requiredEnv) delete env[key]
  const run = (via, extra = {}) => spawnSync(process.execPath, [cli, 'doctor', '--project', project], {
    encoding: 'utf8', env: {...env, E2E_LOGIN_VIA: via, ...extra},
  })
  assert.match(run('ego').stderr, /缺少必需环境变量：E2E_TEST_REQUIRED/)
  assert.equal(run('ego', {E2E_TEST_REQUIRED: 'fixture'}).status, 0)
  for (const via of ['ui', 'api']) {
    assert.match(run(via).stderr, /缺少必需环境变量：E2E_USER/)
    assert.match(run(via, {E2E_USER: 'fixture'}).stderr, /缺少必需环境变量：E2E_PASS/)
  }
})

test('ego 不读取其他 origin 的登录态，同源只导出指定 storage 与匹配 URL 的 Cookie', async () => {
  const origin = 'https://localhost:5173'
  const scope = {baseURL: `${origin}/`, loginUrl: `${origin}/login`, tokenKey: 'test-token', storageKeys: ['test-extra']}
  const values = new Map([['test-token', 'fixture'], ['test-extra', 'ready'], ['unrelated', 'not-exported']])
  const exportFrom = runInNewContext(`(${readEgoState.toString()})`, {URL})
  const makePage = (url, getItem, cdp) => ({
    async evaluate(fn, args) {
      return runInNewContext(`(${fn.toString()})(args)`, {location: new URL(url), args, localStorage: {getItem}})
    },
    cdp,
  })
  const deny = () => assert.fail('未确认 origin 和 token 不得读取 Cookie；跨 origin 也不得读取 storage')
  const rejected = await exportFrom(makePage('https://localhost:5174/', deny, deny), scope)
  assert.equal(rejected.reason, 'origin-mismatch')
  assert.equal((await exportFrom(makePage(`${origin}/`, () => null, deny), scope)).reason, 'no-token')
  const result = await exportFrom(makePage(`${origin}/orders?secret=fixture`, (key) => values.get(key) ?? null, (method, params) => {
    assert.equal(method, 'Network.getCookies')
    assert.deepEqual([...params.urls], [`${origin}/`, `${origin}/orders`, `${origin}/login`])
    return {cookies: [{name: 'session', domain: 'localhost', path: '/', value: 'fixture'}, {name: 'partitioned', partitionKey: {}}]}
  }), scope)
  assert.equal(result.origin, origin)
  assert.equal(result.ready, true)
  assert.deepEqual(Array.from(result.storage, ({name}) => name), ['test-token', 'test-extra'])
  assert.deepEqual(Array.from(result.cookies, ({name}) => name), ['session'])
})

test('ego 登录态落盘权限为 0600，重跑不保留旧内容且不跟随符号链接', () => {
  const project = fixtureProject()
  const file = path.join(project, 'e2e/.auth/token.txt')
  writePrivateState(file, 'first fixture')
  assert.equal(fs.statSync(file).mode & 0o777, 0o600)
  fs.chmodSync(file, 0o644)
  writePrivateState(file, 'new')
  assert.equal(fs.statSync(file).mode & 0o777, 0o600)
  assert.equal(fs.readFileSync(file, 'utf8'), 'new')
  const link = path.join(path.dirname(file), 'link.txt')
  fs.symlinkSync(file, link)
  assert.throws(() => writePrivateState(link, 'unsafe'), {code: 'ELOOP'})
  assert.equal(fs.readFileSync(file, 'utf8'), 'new')
})

test('写操作套件必须显式确认，确认后传递 grep/runId 并生成门禁', () => {
  const project = fixtureProject({ suites: { smoke: { grep: '@smoke', write: true } } })
  const capture = path.join(project, 'capture.json')
  fs.mkdirSync(path.join(project, 'node_modules/.bin'), { recursive: true })
  const fakePlaywright = `#!/usr/bin/env node
import fs from 'node:fs'
fs.writeFileSync(${JSON.stringify(capture)}, JSON.stringify({ args: process.argv.slice(2), runId: process.env.E2E_RUN_ID }))
const dir = process.env.E2E_RUN_DIR
fs.mkdirSync(dir, { recursive: true })
const results = [{ status: 'passed' }]
const tests = [{ id: 'test-1', expectedStatus: 'passed', results }]
fs.writeFileSync(dir + '/results.json', JSON.stringify({
  suites: [{ specs: [{ title: 'E-01 @smoke', ok: true, tests }] }],
}))
`
  fs.writeFileSync(path.join(project, 'node_modules/.bin/playwright'), fakePlaywright)
  fs.chmodSync(path.join(project, 'node_modules/.bin/playwright'), 0o755)

  assert.throws(() => main(['run', '--project', project]), (error) => error.exitCode === 4)
  assert.equal(fs.existsSync(capture), false)
  assert.equal(main(['run', '--project', project, '--allow-write']), 0)
  const invoked = JSON.parse(fs.readFileSync(capture, 'utf8'))
  assert.deepEqual(invoked.args, ['test', '--grep', '@smoke'])
  assert.ok(invoked.runId)
  const gate = JSON.parse(fs.readFileSync(path.join(project, 'e2e/artifacts', invoked.runId, 'gate.json'), 'utf8'))
  assert.equal(gate.passed, true)
})

test('脚手架补缺不覆盖手写文件，忽略私有资产并保留自定义 npm scripts', () => {
  const project = fixtureProject()
  const scaffold = fileURLToPath(new URL('../init-e2e.sh', import.meta.url))
  const authFile = path.join(project, 'e2e/auth.setup.js')
  const configFile = path.join(project, 'e2e/acceptance.config.json')
  fs.rmSync(configFile)
  fs.writeFileSync(authFile, '// hand-written\n')
  fs.writeFileSync(path.join(project, 'vite.config.js'), 'export default {}\n')
  fs.writeFileSync(path.join(project, '.gitignore'), 'e2e/.auth/')
  fs.writeFileSync(path.join(project, 'package.json'), JSON.stringify({ scripts: { e2e: 'custom e2e' } }))
  const run = (...flags) => spawnSync('bash', [scaffold, project, '--with-acceptance', '--with-db', ...flags], { encoding: 'utf8' })
  const first = run()
  assert.equal(first.status, 0, first.stderr)
  assert.equal(fs.readFileSync(authFile, 'utf8'), '// hand-written\n')
  assert.ok(fs.existsSync(path.join(project, 'e2e/scripts/login-ego.mjs')))
  assert.ok(fs.existsSync(path.join(project, 'e2e/fixtures/db.js')))
  const { suites } = JSON.parse(fs.readFileSync(configFile, 'utf8'))
  assert.equal(suites.smoke.write, false)
  assert.equal(suites.regression.write, false)
  assert.match(fs.readFileSync(path.join(project, 'e2e/specs/example.spec.js'), 'utf8'), /@smoke @regression/)
  assert.doesNotMatch(fs.readFileSync(path.join(project, 'e2e/specs/write-example.spec.js'), 'utf8'), /@smoke|@regression/)
  const ignores = fs.readFileSync(path.join(project, '.gitignore'), 'utf8').split('\n')
  for (const entry of ['e2e/.auth/', 'e2e/.env.e2e', 'e2e/.e2e/', 'e2e/artifacts/']) {
    assert.equal(ignores.filter((line) => line === entry).length, 1)
  }
  const { scripts } = JSON.parse(fs.readFileSync(path.join(project, 'package.json'), 'utf8'))
  assert.equal(scripts.e2e, 'custom e2e')
  assert.equal(scripts['e2e:headed'], 'playwright test --headed')
  const healed = run('--heal')
  assert.equal(healed.status, 0, healed.stderr)
  assert.equal(fs.readFileSync(authFile, 'utf8'), '// hand-written\n')
  assert.equal(run('--heal', '--force').status, 1)
})

test('spec 里 test.fail 带台账锚点 → 算已知缺陷，不再算失败', () => {
  const project = fixtureProject({ cases: [] })
  const context = loadProject(project)

  const annotated = summarize(context, [resultTest({
    expectedStatus: 'failed',
    status: 'failed',
    expected: true,
    annotations: [{ type: 'fail', description: '本机 OSS 不可用 fail-closed 500001（§二-25）' }],
  })])
  assert.equal(annotated.summary.knownIssues, 1)
  assert.equal(annotated.summary.expectedFailures, 0)
  assert.equal(annotated.rows[0].knownIssue.issue, 'e2e/TEST-REPORT.md#二-25')

  const plain = summarize(context, [resultTest({
    expectedStatus: 'failed',
    status: 'failed',
    expected: true,
    annotations: [{ type: 'fail', description: '还没查清原因' }],
  })])
  assert.equal(plain.summary.expectedFailures, 1)
  assert.equal(plain.rows[0].knownIssue, null)
})
