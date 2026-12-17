#!/usr/bin/env node
/**
 * 通用功能验收编排器：项目契约 → 预检 → 影响面选择 → Playwright → 证据 → 门禁。
 * 只使用 Node 内置模块；AI 的计划与归因在 Skill 层完成，本脚本不调用模型。
 */
import {spawnSync} from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import process from 'node:process'
import {pathToFileURL} from 'node:url'

const CONFIG_FILE = 'e2e/acceptance.config.json'
const DEFAULT_ARTIFACTS = 'e2e/artifacts'
const SECRET_KEY = /(authorization|password|passwd|secret|token|mobile)/i

class CliError extends Error {
  constructor(message, exitCode = 2) {
    super(message)
    this.exitCode = exitCode
  }
}

const fail = (message, exitCode = 2) => {
  throw new CliError(message, exitCode)
}

function parseArgs(argv) {
  const [command, ...rest] = argv
  const options = { command, passthrough: [] }
  for (let index = 0; index < rest.length; index += 1) {
    const arg = rest[index]
    if (arg === '--') {
      options.passthrough = rest.slice(index + 1)
      break
    }
    if (arg === '--allow-write' || arg === '--help') {
      options[arg.slice(2)] = true
      continue
    }
    if (!arg.startsWith('--')) fail(`无法识别位置参数：${arg}`)
    const key = arg.slice(2)
    const value = rest[index + 1]
    if (!value || value.startsWith('--')) fail(`参数 --${key} 缺少值`)
    options[key] = value
    index += 1
  }
  return options
}

function readJson(file, required = true) {
  if (!fs.existsSync(file)) {
    if (!required) return null
    fail(`文件不存在：${file}`)
  }
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'))
  } catch (error) {
    fail(`JSON 解析失败 ${file}: ${error.message}`)
  }
}

function writeJson(file, value) {
  fs.mkdirSync(path.dirname(file), { recursive: true })
  fs.writeFileSync(file, `${JSON.stringify(value, null, 2)}\n`, 'utf8')
}

export function loadProject(projectArg) {
  if (!projectArg) fail('必须提供 --project <项目目录>')
  const project = path.resolve(projectArg)
  if (!fs.statSync(project, { throwIfNoEntry: false })?.isDirectory()) {
    fail(`项目目录不存在：${project}`)
  }
  const configPath = path.join(project, CONFIG_FILE)
  const config = readJson(configPath)
  if (config.version !== 1) fail(`${configPath} 的 version 必须为 1`)
  if (!config.baseURL) fail(`${configPath} 缺少 baseURL`)
  if (!config.suites?.smoke) fail(`${configPath} 缺少 suites.smoke`)
  const artifacts = config.artifacts?.directory || DEFAULT_ARTIFACTS
  return { project, config, configPath, artifacts }
}

function assertLocalSafety(config) {
  const environment = config.environment || 'local'
  const url = new URL(config.baseURL)
  const localHosts = new Set(['localhost', '127.0.0.1', '::1'])
  if (environment === 'local' && !localHosts.has(url.hostname)) {
    fail(`本地模式的 baseURL 必须是回环地址，当前为 ${config.baseURL}`)
  }
  if (!['local', 'test'].includes(environment)) {
    fail(`功能验收仅支持 local/test 环境，当前为 ${environment}`)
  }
}

function runChecked(command, args, options = {}) {
  const result = spawnSync(command, args, {
    cwd: options.cwd,
    env: options.env || process.env,
    encoding: 'utf8',
    stdio: options.inherit ? 'inherit' : 'pipe',
  })
  if (result.error) fail(`执行 ${command} 失败：${result.error.message}`)
  return result
}

function gitValue(project, args) {
  const result = runChecked('git', args, { cwd: project })
  return result.status === 0 ? result.stdout.trim() : ''
}

export function globToRegExp(pattern) {
  const normalized = pattern.replace(/^\.\//, '').replace(/\\/g, '/')
  const directoryPrefix = normalized.endsWith('/')
  let source = ''
  for (let index = 0; index < normalized.length; index += 1) {
    const char = normalized[index]
    if (char === '*') {
      if (normalized[index + 1] === '*') {
        source += '.*'
        index += 1
      } else {
        source += '[^/]*'
      }
    } else if (char === '?') {
      source += '[^/]'
    } else {
      source += char.replace(/[.+^${}()|[\]\\]/g, '\\$&')
    }
  }
  if (directoryPrefix) source += '.*'
  return new RegExp(`^${source}$`)
}

function suiteFor(context, name) {
  const suite = context.config.suites[name]
  if (!suite) fail(`未定义测试套件：${name}`)
  return { name, ...suite }
}

export function selectImpact(context, changedFiles) {
  const matches = []
  for (const rule of context.config.impact || []) {
    const changed = changedFiles.filter((file) =>
      (rule.paths || []).some((pattern) => globToRegExp(pattern).test(file)),
    )
    if (changed.length) matches.push({ rule, changed })
  }

  if (!matches.length) {
    const fallbackName = context.config.suites.affected?.fallback || 'smoke'
    return {
      fallback: true,
      changedFiles,
      matches: [],
      suite: suiteFor(context, fallbackName),
    }
  }

  const files = [...new Set(matches.flatMap(({ rule }) => rule.files || []))]
  const grepParts = [...new Set(matches.map(({ rule }) => rule.grep).filter(Boolean))]
  const explicitSuite = matches.find(({ rule }) => rule.suite)?.rule.suite
  const suite = explicitSuite
    ? suiteFor(context, explicitSuite)
    : {
        name: 'affected',
        files,
        grep: grepParts.length ? grepParts.map((part) => `(?:${part})`).join('|') : '',
        write: matches.some(({ rule }) => rule.write),
      }
  return {
    fallback: false,
    changedFiles,
    matches: matches.map(({ rule, changed }) => ({
      changed,
      paths: rule.paths,
      grep: rule.grep || '',
      files: rule.files || [],
    })),
    suite,
  }
}

function resolveBase(context, explicitBase) {
  if (explicitBase) return explicitBase
  const configured = context.config.suites.affected?.base
  const candidates = [configured, 'origin/HEAD', 'origin/master', 'origin/main', 'master', 'main'].filter(Boolean)
  for (const candidate of candidates) {
    const result = runChecked('git', ['rev-parse', '--verify', candidate], { cwd: context.project })
    if (result.status === 0) return candidate
  }
  /* 没有远端/main 的本地仓库仍可选择当前工作区改动 */
  return 'HEAD'
}

export function selectSuite(context, options) {
  const suiteName = options.suite || 'smoke'
  if (suiteName !== 'affected') return { suite: suiteFor(context, suiteName), selection: null }
  const base = resolveBase(context, options.base)
  const committed = runChecked('git', ['diff', '--name-only', `${base}...HEAD`], { cwd: context.project })
  const working = runChecked('git', ['diff', '--name-only', 'HEAD'], { cwd: context.project })
  if (committed.status !== 0) fail(`git diff 失败：${committed.stderr.trim()}`)
  if (working.status !== 0) fail(`工作区 diff 失败：${working.stderr.trim()}`)
  const changedFiles = [
    ...new Set(
      [...committed.stdout.split('\n'), ...working.stdout.split('\n')]
        .map((line) => line.trim())
        .filter(Boolean),
    ),
  ]
  const selection = selectImpact(context, changedFiles)
  selection.base = base
  return { suite: selection.suite, selection }
}

function playwrightBin(project) {
  const bin = path.join(project, 'node_modules', '.bin', 'playwright')
  if (!fs.existsSync(bin)) fail(`项目未安装 @playwright/test：${bin}`)
  return bin
}

function runDoctor(context) {
  assertLocalSafety(context.config)
  const loginVia = (process.env.E2E_LOGIN_VIA || 'ui').toLowerCase()
  for (const name of context.config.requiredEnv || []) {
    if (loginVia === 'ego' && (name === 'E2E_USER' || name === 'E2E_PASS')) continue
    if (!process.env[name]) fail(`缺少必需环境变量：${name}`)
  }
  const doctor = context.config.doctor
  if (doctor?.command) {
    const result = runChecked(doctor.command, doctor.args || [], {
      cwd: context.project,
      inherit: true,
      env: {
        ...process.env,
        E2E_BASE_URL: context.config.baseURL,
        E2E_ENV: context.config.environment || 'local',
      },
    })
    if (result.status !== 0) fail('项目环境预检失败，已阻止启动 Playwright', 3)
  }
  playwrightBin(context.project)
  return { ok: true, baseURL: context.config.baseURL, environment: context.config.environment || 'local' }
}

function newRunId() {
  const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\..*/, '').replace('T', '-')
  return `${stamp}-${process.pid}-${Math.random().toString(16).slice(2, 8)}`
}

function latestRunDir(context) {
  const root = path.join(context.project, context.artifacts)
  if (!fs.existsSync(root)) fail(`没有找到可读取的运行产物：${root}`)
  const dirs = fs
    .readdirSync(root, { withFileTypes: true })
    .filter((entry) => entry.isDirectory() && fs.existsSync(path.join(root, entry.name, 'run.json')))
    .map((entry) => entry.name)
    .sort()
  if (!dirs.length) fail(`没有找到可读取的运行产物：${root}`)
  return path.join(root, dirs.at(-1))
}

function resolveRunDir(context, options) {
  return options['run-id']
    ? path.join(context.project, context.artifacts, options['run-id'])
    : latestRunDir(context)
}

function flattenResults(suites, output = [], parents = []) {
  for (const suite of suites || []) {
    const titles = [...parents, suite.title].filter(Boolean)
    for (const spec of suite.specs || []) {
      for (const test of spec.tests || []) {
        const result = test.results?.at(-1) || {}
        output.push({
          id: test.id || '',
          title: [...titles, spec.title].join(' > '),
          file: spec.file || '',
          line: spec.line || 0,
          expectedStatus: test.expectedStatus || 'passed',
          status: result.status || 'unknown',
          expected: Boolean(spec.ok),
          errors: result.errors || [],
          attachments: result.attachments || [],
          annotations: test.annotations || [],
        })
      }
    }
    flattenResults(suite.suites, output, titles)
  }
  return output
}

function redact(value, key = '') {
  if (SECRET_KEY.test(key)) return '[REDACTED]'
  if (Array.isArray(value)) return value.map((item) => redact(item))
  if (value && typeof value === 'object') {
    return Object.fromEntries(Object.entries(value).map(([name, item]) => [name, redact(item, name)]))
  }
  if (typeof value === 'string') {
    return value
      .replace(/Bearer\s+[A-Za-z0-9._~-]+/gi, 'Bearer [REDACTED]')
      .replace(/\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b/g, '[REDACTED_JWT]')
      .replace(
        /(["']?(?:token|password|passwd|secret|authorization)["']?\s*[:=]\s*["']?)[^"',\s}]+/gi,
        '$1[REDACTED]',
      )
      .replace(/\b1\d{10}\b/g, '[REDACTED_MOBILE]')
  }
  return value
}

function evidenceFiles(root) {
  if (!fs.existsSync(root)) return []
  return fs.readdirSync(root, { withFileTypes: true }).flatMap((entry) => {
    const file = path.join(root, entry.name)
    if (entry.isDirectory()) return evidenceFiles(file)
    return entry.name === 'evidence.json' ? [file] : []
  })
}

const LEDGER_ANCHOR = /[§#]\s*([一二三四五六七八九十]+-\d+)|（(\d+\.\d+)）/

function knownIssueOf(context, test) {
  const declared = (context.config.cases || []).find((item) => item.id && test.title.includes(item.id))?.knownIssue
  if (declared) return declared
  // test.fail(true, '原因（§二-25）') 里写了台账锚点，说明作者已把这条缺陷登记进 TEST-REPORT.md；
  // 不再要求同一缺陷既进 config.cases 又在 spec 里重复声明一次，否则「固化但没双重登记」会被算成失败。
  const reason = (test.annotations || []).find((item) => item.type === 'fail')?.description || ''
  const hit = reason.match(LEDGER_ANCHOR)
  if (!hit) return null
  const section = hit[1] || hit[2]
  const severity = (reason.match(/\bP[0-3]\b/) || [''])[0]
  return {issue: `e2e/TEST-REPORT.md#${section}`, severity, owner: '', expires: ''}
}

function validWaiver(issue, now = new Date()) {
  const waiver = issue?.waiver
  if (!waiver?.approver || !waiver?.expires) return false
  const expires = new Date(`${waiver.expires}T23:59:59Z`)
  return !Number.isNaN(expires.getTime()) && expires >= now
}

export function summarize(context, tests) {
  const summary = {
    total: tests.length,
    passed: 0,
    failed: 0,
    skipped: 0,
    knownIssues: 0,
    fixedKnownIssues: 0,
    expectedFailures: 0,
  }
  const rows = tests.map((test) => {
    const knownIssue = knownIssueOf(context, test)
    let category = 'failed'
    if (test.status === 'skipped') category = 'skipped'
    else if (!test.expected && test.expectedStatus === 'failed' && test.status === 'passed') {
      category = 'fixed-known-issue'
    } else if (test.expected && test.status === 'passed') category = 'passed'
    else if (test.expected && test.expectedStatus === 'failed') {
      category = knownIssue ? 'known-issue' : 'expected-failure'
    }

    if (category === 'passed') summary.passed += 1
    else if (category === 'skipped') summary.skipped += 1
    else if (category === 'known-issue') summary.knownIssues += 1
    else if (category === 'expected-failure') summary.expectedFailures += 1
    else if (category === 'fixed-known-issue') summary.fixedKnownIssues += 1
    else summary.failed += 1

    return redact({
      id: test.id,
      title: test.title,
      file: test.file,
      line: test.line,
      status: test.status,
      category,
      knownIssue,
      errors: test.errors,
      attachments: test.attachments,
    })
  })
  return { summary, rows }
}

export function collectEvidence(context, runDir) {
  const run = readJson(path.join(runDir, 'run.json'), false) || {}
  const results = readJson(path.join(runDir, 'results.json'), false)
  const tests = flattenResults(results?.suites || [])
  const evidence = evidenceFiles(path.join(runDir, 'test-results')).map((file) => ({
    file: path.relative(runDir, file),
    ...readJson(file, false),
  }))
  const { summary, rows } = summarize(context, tests)
  const failures = rows
    .filter((row) => ['failed', 'fixed-known-issue', 'expected-failure'].includes(row.category))
    .map((row) => ({ ...row, evidence: evidence.filter((item) => item.testId === row.id) }))
  const bundle = redact({
    version: 1,
    run: { ...run, status: run.status || (results ? 'finished' : 'missing-results') },
    summary,
    tests: rows,
    failures,
  })
  writeJson(path.join(runDir, 'failure-bundle.json'), bundle)
  return bundle
}

export function evaluateGate(bundle, gate = 'pr', now = new Date()) {
  const reasons = []
  /* 一条用例都没跑到时「没有失败」不等于通过：suite/grep 没命中也走这里 */
  if (!bundle.summary.total) reasons.push('用例总数为 0（suite/grep 未命中），不能判通过')
  if (bundle.run.status === 'env-blocked') reasons.push('环境预检失败')
  if (bundle.summary.failed) reasons.push(`${bundle.summary.failed} 条非预期失败`)
  if (bundle.summary.fixedKnownIssues) {
    reasons.push(`${bundle.summary.fixedKnownIssues} 条已知缺陷已修复，需移除 test.fail 并转正向回归`)
  }
  if (!['pr', 'release'].includes(gate)) fail(`未知门禁类型：${gate}`)
  if (gate === 'release') {
    if (bundle.summary.expectedFailures) {
      reasons.push(`${bundle.summary.expectedFailures} 条未登记的 expected failure，需补齐 known issue 治理信息`)
    }
    for (const row of bundle.tests) {
      const issue = row.knownIssue
      if (!issue || !['P0', 'P1'].includes(issue.severity)) continue
      if (!validWaiver(issue, now)) {
        reasons.push(`${row.title}：${issue.severity} 已知缺陷无有效发布豁免`)
      }
    }
  }
  return { gate, passed: reasons.length === 0, reasons }
}

function printReport(context, runDir, gate) {
  const bundle = collectEvidence(context, runDir)
  const verdict = evaluateGate(bundle, gate)
  writeJson(path.join(runDir, 'gate.json'), verdict)
  console.log(JSON.stringify({ runDir, ...bundle.summary, gate: verdict }, null, 2))
  return verdict.passed ? 0 : 1
}

function runSuite(context, options) {
  const { suite, selection } = selectSuite(context, options)
  if (suite.write && !options['allow-write']) {
    fail(`套件 ${suite.name} 包含真实写操作；确认对象、环境和可逆性后显式追加 --allow-write`, 4)
  }
  runDoctor(context)

  const runId = newRunId()
  const runDir = path.join(context.project, context.artifacts, runId)
  fs.mkdirSync(runDir, { recursive: true })
  const relativeRunDir = path.relative(context.project, runDir)
  const commit = gitValue(context.project, ['rev-parse', 'HEAD'])
  const run = {
    id: runId,
    status: 'running',
    suite: suite.name,
    grep: suite.grep || '',
    files: suite.files || [],
    commit,
    baseURL: context.config.baseURL,
    environment: context.config.environment || 'local',
    startedAt: new Date().toISOString(),
    selection,
  }
  writeJson(path.join(runDir, 'run.json'), run)

  const args = ['test', ...(suite.files || [])]
  if (suite.grep) args.push('--grep', suite.grep)
  args.push(...options.passthrough)
  const result = runChecked(playwrightBin(context.project), args, {
    cwd: context.project,
    inherit: true,
    env: {
      ...process.env,
      E2E_RUN_ID: runId,
      E2E_RUN_DIR: relativeRunDir,
      E2E_BASE_URL: context.config.baseURL,
      E2E_ENV: context.config.environment || 'local',
    },
  })
  run.status = result.status === 0 ? 'finished' : 'failed'
  run.exitCode = result.status ?? 1
  run.finishedAt = new Date().toISOString()
  writeJson(path.join(runDir, 'run.json'), run)
  const reportCode = printReport(context, runDir, options.gate || 'pr')
  return result.status === 0 ? reportCode : Math.max(result.status || 1, reportCode)
}

function printHelp() {
  console.log(`用法：
  node e2e-acceptance.mjs doctor --project <目录>
  node e2e-acceptance.mjs select --project <目录> --suite affected [--base origin/master]
  node e2e-acceptance.mjs run --project <目录> [--suite smoke|affected|regression] [--allow-write]
  node e2e-acceptance.mjs collect --project <目录> [--run-id <ID>]
  node e2e-acceptance.mjs report --project <目录> [--run-id <ID>] [--gate pr|release]`)
}

export function main(argv) {
  const options = parseArgs(argv)
  if (!options.command || options.command === '--help' || options.help) {
    printHelp()
    return 0
  }
  const context = loadProject(options.project)
  switch (options.command) {
    case 'doctor':
      console.log(JSON.stringify(runDoctor(context), null, 2))
      return 0
    case 'select': {
      const selected = selectSuite(context, { ...options, suite: options.suite || 'affected' })
      console.log(JSON.stringify(selected.selection || selected.suite, null, 2))
      return 0
    }
    case 'run':
      return runSuite(context, options)
    case 'collect': {
      const bundle = collectEvidence(context, resolveRunDir(context, options))
      console.log(JSON.stringify(bundle.summary, null, 2))
      return 0
    }
    case 'report':
      return printReport(context, resolveRunDir(context, options), options.gate || 'pr')
    default:
      fail(`未知命令：${options.command}`)
  }
}

const invokedPath = process.argv[1] ? fs.realpathSync(path.resolve(process.argv[1])) : ''
if (invokedPath && import.meta.url === pathToFileURL(invokedPath).href) {
  try {
    process.exitCode = main(process.argv.slice(2))
  } catch (error) {
    console.error(`[e2e-acceptance] ${error.message}`)
    process.exitCode = error.exitCode || 2
  }
}

