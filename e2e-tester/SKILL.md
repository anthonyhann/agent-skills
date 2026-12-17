---
name: e2e-tester
version: 5.0.0
description: "本地 Web E2E：A 浏览器响应头与日志对账；B Playwright 脚手架与分层断言；C 用 AC/PRD + git diff 编排功能验收、失败归因和发布门禁。触发词：本地 e2e、request_id 对账、X-Request-Id、trace_id 对账、请求链路验证、浏览器登录验证、多服务日志、功能级 e2e、e2e 脚手架、Playwright 工程搭建、三层断言、功能验收、PR 验收、影响面测试、回归选择、e2e 证据、失败归因、发布门禁。明确指令：/e2e-tester。NOT for：测试服/正式服排查、生产操作、纯单元测试。"
tags: 本地,e2e,request_id,trace_id,playwright,功能验收,发布门禁
license: MIT
allowed-tools:
  - Read
  - Write
  - Edit
  - run_terminal_cmd
---

# 本地 Web E2E

| 意图 | 路线 | 入口 |
|---|---|---|
| 请求是否可在日志定位？ | A · 链路验证 | [e2e-request-verify.sh](scripts/e2e-request-verify.sh) |
| 怎样搭建或编写可持续回归的 E2E？ | B · 脚手架与断言 | `e2e init` / [init-e2e.sh](scripts/init-e2e.sh) |
| 这个需求或 PR 要跑什么、是否达到发布门禁？ | C · 功能验收 | `e2e bootstrap` → `e2e run`，Agent 按 C 节分步执行 |

本文件是 Skill 行为规则唯一来源。脚本承担确定性工作，Agent 只做路由、确认、适配和证据归因。`<skill_dir>` 指本文件目录；`<project>` 指被测工程根。B/C 优先使用配套 `e2e`；源码仓有 `tools/e2e/bin/e2e.mjs`，可用 `node` 直接调用。独立安装找不到模板或编排器时分别设 `MYT_E2E_SKILL_DIR` / `E2E_ACCEPTANCE_CLI`；C 线缺 CLI 就报告阻塞，不直接调用底层 `run` 代替验收。

## 最小答复模板

命中对应场景且需要方案或排查答复时，最终回复完整输出下述字段。占位符替换为实际值，未知写「未知」，未执行写「未执行」；待执行动作只能写成计划，不得冒充已观测事实。

### A · 对账失败答复

```text
[1] 日志目录 | 依据：<已观测内容> | 动作：ls -la "$log_dir" | 判读：<预期>
[2] 字段/埋点 | 依据：<已观测内容> | 动作：<检查 request_id/rid/req_id> | 判读：<预期>
[3] 日志 flush | 依据：<已观测内容> | 动作：<flush/等待后重查> | 判读：<预期>
[4] 子请求回退 | 依据：<已观测内容> | 动作：<同源子请求验证> | 判读：<预期>
[5] 手工终验 | 动作：grep -rF -e "$request_id" "$log_dir" | 判读：<预期>
[6] 实际入口 | 依据：<已观测内容> | 动作：<核对代理/服务/日志目录> | 判读：<预期>
```

### C · 失败归因答复

```text
分类：<环境阻塞（疑似，待确认）/已核实类别>
证据坐标：failure-bundle.json#<clusterId/字段>；<其他已观测证据>
置信度：<高/中/低>；依据：<已观测事实>
最小复现：<命令或步骤>；执行状态：<已执行/未执行>
下一动作：<只读核验或人工动作>
```

## 安全约束与检查点

- **仅限本地，不适用测试服/正式服排查**：目标 URL、日志目录与 DB 要核实归属；禁止真实生产数据、DDL、删库删表和改业务代码。收到测试服/正式服排查请求，最终回复必须先声明该边界，再按归属转交：文件日志/DB 转 `api-tester-debug`，开放平台 ES 转 `api-log-query`；不在本 Skill 内继续收集远程目标或查日志。纯单测转 `unit-test-gen`。
- **凭证不回显、不提交、不设默认值**：外部环境变量优先；A 的私有文件是 `<skill_dir>/.env`，B/C 是 `e2e/.env.e2e`。需要凭证时优先让用户手填，受支持的掩码交互见 C 接入；禁止在普通对话、命令参数、报告中写明文。UI/API 自动登录缺 `E2E_USER` 或 `E2E_PASS` 直接失败；`ego` 由人在浏览器输入。日志、URL 与证据入报告前脱敏，截断不等于脱敏。
- `e2e/.env.e2e`、`e2e/.auth/`、`e2e/.e2e/`、`e2e/artifacts/`、`test-results/` 不入库；脱敏后的 `e2e/reports/` 结论可入库。开跑前用 `git check-ignore -v` 验证敏感路径；已有文件若已跟踪，先处理泄漏而不是只补 ignore。

| 级别 | 动作 | 检查点 |
|---|---|---|
| L1 | 页面/日志读取、只读 DB 断言 | 确认目标是本地受控环境 |
| L2 | 铺骨架、配置与登录态落盘 | 先告知 `e2e/`、根配置、`.gitignore`、`package.json` scripts 的写入范围；不自动装依赖 |
| L3 | 覆盖现有模板目标或运行真实写用例 | 人先确认环境、隔离对象、可逆性与清理；写前按 C 节双钥授权，跑后核对恢复 |

## A · 链路验证

1. 确认本地登录页、目标页、有头浏览器和 `playwright-cli`（缺时可用 `brew install playwright-cli`）。项目有 `.knowledge/` 时先 `/knowledge-wiki ask test "<模块或 global>" --level e2e`；取环境、日志路径和已知限制。无记录静默跳过；日志位置依次参考知识包、项目配置、运行时写入证据、询问用户。方案也要给第 2 步的脚本命令，不用手查代替对账。
2. 按下表准备变量（外部环境覆盖 [`.env.example`](.env.example) 复制得到的私有 `.env`）。在 Skill 目录运行 `bash scripts/e2e-request-verify.sh`；跨服务时加 `E2E_TRACE_MODE=trace_id E2E_LOG_DIR=/path/a/log,/path/b/log`。

| 变量 | 用途 |
|---|---|
| `E2E_LOGIN_URL` / `E2E_TARGET_URL` | 必填，本地登录页 / 目标页 |
| `E2E_USER` / `E2E_PASS` | 必填，安全注入 |
| `E2E_LOG_DIR` | 必填，存在的日志目录；多目录用逗号分隔 |
| `E2E_ACCOUNT_SEL` / `E2E_PASSWORD_SEL` / `E2E_SUBMIT_SEL` | 可选，默认宽松匹配。动态表单优先用稳定 CSS（如 `data-testid`）；`playwright-cli snapshot` 的 ref **仅在当前会话有效，不能跨会话**，脚本会重建会话，不能照搬旧 ref |
| `E2E_TRACE_MODE` | `request_id`（默认）或 `trace_id` |

3. 有头登录后抓目标页 document 响应头；两个头都缺时尝试同源 fetch。`request_id` 用 `X-Request-Id` 对账，document 未落日志则回退同源子请求；`trace_id` 用 `X-Trace-Id` 逐目录查，区分全命中、部分命中、全未命中；部分命中也不通过，且全命中仅代表指定目录。缺 `X-Trace-Id` 时说明不能完成跨服务验证，可另跑默认模式，不冒充全链路通过。
4. 汇报目标页、模式、ID、来源、命中路径/各目录统计、一致性及脱敏摘要。对账失败按 [A 对账失败答复](#a--对账失败答复) 模板输出，六项默认按模板顺序排查，可按证据调整；每项都必须有已观测依据、可执行动作与预期判读。停在登录页先区分验证码与凭证/选择器；验证码由人处理。会话失效时重建；Chrome crashpad/目录权限失败转有头本机环境排查，不把浏览器启动失败归为产品缺陷。

## B · 脚手架与断言

1. **落位**：先确认套件类型。**UI spec 必须放在被测工程的 `e2e/`**，与业务同版本入库并可进 CI，根目录放 `playwright.config.js`；拒绝放 Skill 目录（包括子目录），只有纯 API 黑盒可放独立测试仓。团队不接受修改前端仓时，先确认迁移位置或改测纯 API，不把外置 UI 套件当替代。
2. **搭建**：`e2e init --project <project>`；CLI 不可用或要补缺时用 `bash <skill_dir>/scripts/init-e2e.sh <project>`。`--with-db` 增加只读 `e2e/fixtures/db.js` 与写用例模板（已有根配置时用脚本 `--heal --with-db` 补缺），`--with-acceptance` 增加项目验收契约和 doctor；脚本 `--heal` 只补缺，只有经 L3 确认才用 `--force` 覆盖。生成根配置、`e2e/` 登录/fixture/spec 及 npm 脚本；缺依赖才经项目方同意安装 `npm i -D @playwright/test`（用 DB 时加 `mysql2`）。
3. **先跑登录**：确认以下三处配置，再在项目根跑 `npx playwright test --project=setup`；`e2e/.auth/user.json` 与 `token.txt` 确认已生成且被忽略，才编写和运行功能用例。登录接口拒绝应保留真实业务结论。

| 项目配置面 | 按项目核对 |
|---|---|
| `playwright.config.js` | `BASE_URL` / `E2E_BASE_URL` 指向正确的本地 dev server；本机 Chrome 优先，内核证书或 ffmpeg 不可用时用系统 Chrome、关闭视频并保留 trace/截图 |
| `e2e/auth.setup.js` | 登录路径 `LOGIN_URL`、`SEL_*`、`LOGIN_API`、`TOKEN_STORAGE_KEY`；API 登录另按响应结构核对 `E2E_LOGIN_TOKEN_PATH` 等模板键 |
| `e2e/fixtures/api.js` | `BASE_PATH` / `ENVELOPE` / `SUCCESS_CODE`，按项目实际路由与接口信封适配；网络证据前缀可用 `E2E_API_PATH_PREFIX` |

**登录方式**：`E2E_LOGIN_VIA=ui` 是浏览器自动填表。图形验证码默认走 `E2E_LOGIN_VIA=ego`（有模板与 `ego-browser` 时人工完成验证码并交还控制权，导出被测同源的 token 和适用 Cookie 到私有文件；项目确需其他 storage 键时用 `E2E_LOGIN_EGO_STORAGE_KEYS` 逗号列出；存量 setup 若仅支持 `ui/api`，按模板手工合入 `ego` 分支，`--heal` 不覆盖；CI 无人工不走这条线）。无人值守仅在项目显式配置 `E2E_LOGIN_VIA=api` 时以真实接口建立登录态：核对接口、账号/密码字段、网关信封、token 路径、存储键、附加 storage 与 `E2E_LOGIN_COOKIES`（前端自行写登录标记时需要）。报告标注「登录页未 UI 覆盖」，另排手工或接口回归；ego 也只能记人工登录，不算自动 UI 回归。业务页跳「完善资料/未授权」先核对账号种子与后端权限/command，而非擅改登录或伪造登录态。项目若有明确的本地 test-only 验证码适配器，只能经 L3 确认在隔离环境用。

4. **写断言**：功能用例必须有接口（HTTP/业务码）、数据（关键业务字段）、页面（真实渲染）三层；写用例加 DB 第四层验证**落库、幂等、覆盖、拒绝不脏库**。DB fixture 只读（`SELECT/SHOW/DESC/EXPLAIN`），`E2E_DB_ENV` 只接受 `test`，连接用 `E2E_DB_HOST/PORT/USER/PASS/NAME`。C 线 UI 验收的被测写动作从 UI 发起，不用 API 预造成功；API 写回归的被测动作走真实业务接口。造数/清数走业务 API；只有无法经 API 达到的前置状态可用项目数据适配器，需 L3 隔离、清理，不能代替被测动作。用空组合/独立对象，`afterEach` 恢复，查库核对基线。
5. **验收**：角色/标签/稳定 ID 优先，限定卡片/表单容器；用可重试断言而非固定等待，只对证实的 flaky 重试。先单 worker 跑 `npm run e2e -- --workers=1`，共用账号或数据不并行、同组写用例必须串行，用 `test.describe.configure({ mode: 'default' })`；隔离后再验并行。覆盖登录正反例、核心业务正向及边界、鉴权或非法参数；项目 lint 0 error。汇报文件、匹配与执行数量、结果、耗时、lint 与限制，不列账号凭证。服务不可达查端口/进程，setup 找不到查根配置，DB 不通不把三层结果冒充四层。

## C · 功能验收

### 1. 接入并固定需求

- 人在受控终端可用 `e2e bootstrap --project .`（凭证掩码；滚动清单收口后仍要过人工执行/授权确认）。Agent 用 `e2e bootstrap --project . --ci --json`，只问 `prompts` 的待填项；`sensitive` 值仅用受支持的私密问答（一次 ≤4 项），无私密通道则让人填 `e2e/.env.e2e`。确需转交答案时暂存 0600 JSON，`e2e bootstrap --project . --fill <答案文件>` 后即删，再复核「已写 / 待确认 / 须人填」；非交互不自动开跑。日常重扫用 `scan → ask --json → answer --set id=value → apply`，该通道只回填 `pending`；`secrets` 由用户手填。
- 接入幂等补缺，不覆盖已有手写资产；自动适配仅写 `e2e:managed:start/end` 块，块外或无标记只报原因。登录选择器候选 `<0.85` 先实测，不直接写；登录态 env 静态发现是独立规则，`≥0.8` 仅补空值并留 `file:line`，否则预填待确认。探测优先用未登录的 Playwright 新上下文，避免用已有登录态误判验证码；API/ego 不使用自动填表选择器。可看 `e2e/.e2e/proposed.adapters.json`，不要把候选当实际契约。
- 输入：目标工程、项目规则、PRD/AC、diff base。知识库文档用部署环境中可用的只读读取工具取正文；不可用/渲染异常用 浏览器自动化工具，再退 `agent-browser` 读 DOM，或请用户提供导出 Markdown。口述记录人、时间和可验证结论。唯一需求源为仓内 `e2e/requirements/<planId>.md`，保留原文、链接/版本/时间，并附可解析 AC（如 `- AC-1 创建应用后列表可见：打开列表，点击新建，保存后提示成功`）。一条一判据；未定义分支记 `gap`（原因、下一步），不从源码反推。矩阵 `source.ac` 指向仓内原文，不指 `/tmp`；外部文件是导入源而不是交付落点。

### 2. 计划、门禁与执行

```bash
e2e ac set --project . --plan <planId> --file e2e/requirements/<planId>.md
# 仅新计划：已有计划不得重建
e2e plan init --project . --plan <planId> --ac e2e/requirements/<planId>.md --base <diff-base>
```

- 已有计划只用 `ac set` 对账原文与矩阵（增/删需求由人确认），不要重建覆盖矩阵。按 `e2e/acceptance.config.json` 的 `environment/baseURL/requiredEnv`、`doctor`、`suites`、`impact`、`cases`、`artifacts.directory` 适配；项目 doctor 补本地后端/DB/Redis/种子只读检查。开启写套件时填写 `writePolicy.isolatedObject`、`writePolicy.cleanup`，并给写 case 标 `write`。
- **先填矩阵再生成**：`e2e/plans/<planId>/matrix.json` 记录 case/需求 ID、风险、real/mock（故障注入单列）、前置数据、隔离与清理、UI/API/后端/DB/页面回读等 oracle。每条 AC 有用例或已登记 gap，每 case 至少两层是矩阵最低门槛，不替代 B 的功能三/四层。

```bash
e2e forge --project . --plan <planId> --specs --data
e2e plan validate --project . --plan <planId> --json
e2e forge check --project . --plan <planId>
```

- `forge` 不覆盖同名用例，自动登记 `cases`；`forge check` 要求矩阵与 spec 双向对应、配置已登记，无 `needs-review`，禁止 `skip`。**不能删步骤、修改或放宽原断言，必须保留原断言与原始判定**；禁止伪造结果或擅加 `test.fail` 变绿。文案与 AC 冲突找来源确认，不硬补 `getByText`。
- **双钥**：真实写之前（包括写 smoke）由人确认 L3 并执行 `e2e authorize --project . --plan <planId> --allow-write`。Agent 不得自行签发或传 `--authorize-write`；同一计划的未过期令牌可复用（默认 2h，`revoke` 立即失效），另需在执行命令显式给 `--allow-write`。授权与运行查 `e2e/.e2e/audit.log`。只读不加写开关；保留含写套件/用例的真实标记。

```bash
e2e verify --project .
e2e accept --project . --plan <planId> --suite affected --base <diff-base> --gate <pr-or-release>
```

- `verify` 必须完整走 config → doctor → setup → smoke，`--only` 仅排查，不代表就绪。只有 smoke 要真实写才在 `verify` 加 `--allow-write`；若验收包含真实写则同样在 `accept` 加该开关。环境失败记阻塞，不进业务执行。`affected` 用 impact，未命中回落 smoke；全局改动按契约提升 regression。grep/suite 命中 0 条必须阻断，确认 `@smoke` 或 `suites.smoke.grep` 是否正确，不能写「没有失败」。CLI 状态码：2 参数/配置、3 环境阻塞、4 未授权写、5 矩阵不合法、6 校验未过；不绕开门禁手拼 `run/collect`。人可用 `e2e run --project . --plan <planId>` 走同一条验收链；交互授权由人完成。

### 3. 证据、归因与发布

- `e2e/artifacts/<runId>/` 中的 `run.json`、`results.json`、`junit.xml`、HTML、trace/截图及 `test-results/**/evidence.json` 是原始产物；`failure-bundle.json` 用于归因，`gate.json` 给门禁原因，报告统计/证据 ID 只引 `evidence-index.json`，不手算、不自造。证据只带必要 HTTP/业务码、API 元数据、request/trace ID、console/pageerror；不采集请求/响应正文、Authorization、token、密码或完整手机号。用 A 查后端日志时标明 ID 来自响应头还是客户端信封；没命中只记证据/可观测性缺口。
- 归因从 `failure-bundle.json` 开始：先区分环境与产品，再查实际失败的是页面、API 还是代理目标。最终回复按 [C 失败归因答复](#c--失败归因答复) 模板完整输出；`ERR_CONNECTION_REFUSED` 且无 request ID 时分类写「环境阻塞（疑似，待确认）」，用本地目标端口、服务日志或只读探针核实，不猜根因、不补造 ID，未核实不得提交确认分类。其他失败簇也使用同一模板，缺证据写「待确认」。`accept` 自动聚簇；确定后按 `e2e/reports/<runId>.verdicts.json` 原结构填 `category`（前端 BUG、后端 BUG、前后端契约、需求缺陷、用例过期、环境限制、真 flaky）、`conclusion`、`evidence`（文件:行号、章节或只读查询）与 `confidence`；保留模板的 `clusterId`/`fingerprint`，复现与下一动作写到报告，不新增结论表字段。随后 `e2e triage annotate --project . --run-id <runId>`；独立重做索引/报告用 `evidence` / `report` 加 `--run-id`。总台账只由 `ledger.json` 驱动 `e2e/TEST-REPORT.md` 的机器块；面板 `e2e ui --project .` 只读复盘。
- 分列普通通过、非预期失败、已知缺陷（`knownIssue`）、skip、环境阻塞与真实/Mock 覆盖。仅对非预期失败簇补归因；已知缺陷按项目契约登记，不填进 `<runId>.verdicts.json`。PR 阻断非预期失败、空跑和已修复却仍用 `test.fail` 的用例；release 另阻断未登记的 expected failure 和无有效豁免的 P0/P1。`knownIssue` 填 `issue/severity/owner/expires`，豁免须 `approver` 和未过期 `expires`。门禁阻断不写「可以发布」；门禁通过也由负责人签署发布结论。
