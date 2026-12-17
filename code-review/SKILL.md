---
name: code-review
description: "团队代码审查工具 v2.1：基于 open-code-review (OCR) 确定性工程 × Agent 混合驱动，支持 PHP/Golang/前端项目的深度质量分析、安全排查和规范审查。v2.1 新增 Standards/Spec 双轴审查（输入含 PRD/知识库需求链接时启用，Spec 忠实度对照：需求缺失/部分实现/scope creep/疑似错误）与 Fowler 12 条坏味道基线（编译入 rule.json，仓库规范覆盖基线，一律判断题非硬违规）。触发词：code-review、CR、code-review、PR审查、安全排查、逻辑漏洞、性能问题、queue一致性、跨仓对比、RPC兼容、接口向下兼容、RPC panic、proto变更、知识库文档、上线文档、文档审查、spec 审查、需求对账、PRD 对照、双轴审查。明确指令：/code-review（直接触发本 skill，进入代码审查流程）。支持 PHP/Golang/Vue/JS/HTML/CSS，含 go-zero/QFramework 框架专项、Queue 事故规则、RPC 接口向下兼容性审查与知识库上线文档审查。"
version: 2.1.0
author: anthonyhann
last_updated: 2026-10-10
languages: [php, golang, go, vue, javascript, html, css]
tags: [code-review, security, quality, best-practices, ocr]
allowed-tools:
  - Read
  - Edit
  - run_terminal_cmd
---

# 团队代码审查 (MYT Code Review) v2.1

本文件是**唯一指令源（SSOT）**，版本号以 frontmatter `version` 为唯一维护处。v2 架构：**确定性工程 × Agent 混合驱动**——文件筛选（六道闸门）、规则匹配、diff 生成、事实核查、行号定位由 `ocr` CLI（open-code-review）工程管线保证；AI 助手 Agent 负责结果接管、分级 triage、核实与报告输出。规则库为 `rules/`（编译为 `rule.json` 按路径精准匹配，单语言规则 ≤5KB，取代 v1 的 2.4 万行自然语言规则加载）。

## 使用场景

- 代码审查、review、CR、PR 检查（工作区变更 / 分支范围 / 单 commit / 单文件 / 目录全量扫描）
- 安全问题排查（注入、鉴权、敏感信息、XSS/CSRF 等）
- 逻辑漏洞排查（状态流转、幂等、金额计算、权限绕过）
- 性能问题排查（N+1、慢查询、循环内 IO、内存泄漏）
- 并发安全排查（单例属性覆写、共享对象字段竞态、数据串联）
- RPC 接口向下兼容性审查（protobuf 字段编号/reserved/enum、go-zero RPC 变更、RPC panic 防护）
- 规范一致性检查与架构审查（SOLID 原则）
- 知识库上线文档审查（必填章节、编号结构、监控指标、上线风险排查）

> 触发词唯一维护处在 frontmatter `description`（含 `/code-review`、`/cr` 等明确指令），正文不重复。

## 不适用场景

- 用户明确要求"直接改代码/直接提交"——本 skill 只负责审查与建议
- 仅需执行单条命令即可得出结果的查询
- 与代码审查无关的文档润色、方案脑暴、纯数据统计

## 工作边界

- 只做审查、分析、建议，不主动改代码；未经用户明确授权不执行写入类操作
- 输出优先级：`Critical > Warning > Suggestion`
- 结果必须包含可定位的文件路径与问题依据

## 初始化步骤（首次使用 / 环境未就绪时）

**触发时机**：① 首次在本机使用本 skill；② 阶段一前置检查输出 `OCR_FAILED`（脚本已自动尝试安装/升级仍失败）；③ 用户主动要求"初始化 / setup / 安装 OCR"。

### 步骤 1：检查与安装（确定性脚本）

执行安装脚本（自动处理：node/npm 依赖检查 → 已装则验版本 → 未装则安装，默认源失败自动切 npmmirror 重试 → 版本验证）：

```bash
bash <skill目录>/scripts/setup-ocr.sh
```

按脚本末行状态摘要决定后续：

| 状态 | 含义 | 后续动作 |
|------|------|---------|
| `OCR_OK` | 已装 + 版本满足 + LLM 已配置 | 初始化完成，直接进主流程 |
| `OCR_OK_NEED_LLM` / `OCR_INSTALLED` | ocr 就绪但 LLM 未配置 | 进步骤 2 |
| `OCR_FAILED` | 安装/验证失败（脚本已附原因） | 按失败原因处理（见下），知识库/跨仓等 Agent 原生场景不受阻继续 |

**失败处理**：node 缺失 → 告知安装 Node ≥18（nvm/nodejs.org）后重跑；网络不可达/源失败 → 告知备选方案（GitHub Release 二进制：https://github.com/alibaba/open-code-review/releases）；PATH 问题 → 提示重开终端。不编造结果，失败就是失败。

### 步骤 2：协助 LLM 配置（安装成功后）

`ocr llm test` 未通过时，向用户说明两个选项，**不擅自编造凭据**：

- **选项 A（推荐，启用模式 A 全流程驱动）**：用户提供供应商信息（端点 URL / API Key / 模型名）后，Agent 用非交互命令代为配置：

```bash
ocr config set provider anthropic   # 或 openai / 自定义供应商名
ocr config set providers.anthropic.url <端点>        # anthropic/openai 协议兼容端点均可
ocr config set providers.anthropic.api_key <用户提供的 Key>
ocr config set model <模型名>
ocr llm test                        # 验证连通，成功则初始化完成
```

  已验证可用的参考配置：MiniMax anthropic 兼容端点 `https://api.minimaxi.com/anthropic` + 模型 `MiniMax-M2`。也支持交互式配置（`ocr config provider` + `ocr config model`）或环境变量 `OCR_LLM_URL/OCR_LLM_TOKEN/OCR_LLM_MODEL`。

- **选项 B（跳过，本次走模式 B delegate 降级）**：ocr 仅提供确定性筛选与规则解析，审查由 Agent 自行执行（零 LLM 配置，能力稍弱）。

配置完成后回主流程；每次审查前无需重复初始化（脚本幂等，可随时重跑检查环境状态）。

## 标准流程（三阶段）

### 场景路由（入口，先判定走哪条路径）

| 场景 | 判定条件 | 走向 |
|------|---------|------|
| 代码审查（默认） | 输入为文件/目录/git diff/PR/提交区间/无明确输入 | **主流程三阶段**（见下） |
| 知识库文档审查 | 输入含 `kb.example.com/collabpage/` URL 或用户明确写"知识库文档/上线文档" | Agent 原生流程：仅读 `rules/xuecheng/ops-release-docs.md`，按 XUE-OPS-001→006 顺序输出，不叠加代码 checklist |
| **Spec 双轴审查** | 输入含 PRD/知识库需求文档链接、`--spec` 显式参数、commit message 引用 工单系统/需求编号，或用户明确写"对照需求/PRD 审查/spec 审查" | **双轴模式**：Standards 轴走主流程三阶段（OCR 管线）；Spec 轴并行走 Agent 原生「Spec 忠实度审查」（见下专节）；分区输出不跨轴重排 |
| 跨仓对比 | 用户明确写"跨仓"/"app_saas"/"跨仓同步" | 确定性脚本：`python3 <skill目录>/scripts/queue-check.py <app_saas路径> --cross-repo <saas路径>`（先过检查点 3 敏感信息确认；关键文件差异单独报、Worker 差异聚合，脚本无法覆盖的语义差异再由 Agent 补充分析） |
| 混合输入 | 代码 + 知识库文档并存 | 分区独立输出：「## 代码审查结论」「## 知识库文档审查结论」 |

### Spec 忠实度审查（双轴模式，Agent 原生流程）

触发双轴的场景下，两轴**并行**执行互不污染上下文：**Standards 轴**走主流程三阶段（OCR 管线驱动）；**Spec 轴**由 Agent 原生执行（不依赖 OCR LLM 配置），最终分区聚合。为什么分两轴：代码全合规范但做错了东西 = Standards 过、Spec 挂；代码完全按 spec 但破坏规范 = Spec 过、Standards 挂——分开报告防止一轴遮蔽另一轴。

**Spec 轴流程：**

1. **锚定基点**：与 Standards 轴共用同一 fixed point（`git diff <fixed-point>...HEAD` 三点式 + `git log <fixed-point>..HEAD --oneline`）；先 `git rev-parse` 验证可解析、diff 非空，坏引用/空 diff 在这里就报错，不进后续。
2. **定位 spec 源**（按优先级依次尝试）：
   1. 用户直接提供的 PRD/需求文档路径或粘贴文本
   2. 知识库需求文档 URL → 用知识库提供的读取工具只读拉取正文，禁止 web_fetch 直抓
   3. commit message 中的 工单系统 issue 引用（编号/链接）→ 用 ee-ones 工作流拉取 issue 描述
   4. 仓库内 `docs/`、`specs/`、`.scratch/` 下匹配分支名或功能名的 spec 文件
   5. 全部找不到 → 追问用户；用户确认无 spec → Spec 轴跳过，最终报告标「无可用 spec」
3. **逐条对照**：把 spec 的每条验收要求与 diff 对照，报告四类发现，每条必须引用 spec 原文（章节/条目）并给出 diff 对应位置或缺失说明：
   - **(a) 需求缺失/部分实现**：spec 要求了但 diff 没有 / 只做一半
   - **(b) 范围蔓延（scope creep）**：diff 做了 spec 没要求的事
   - **(c) 实现疑似错误**：看起来实现了但与 spec 描述不符
   - **(d) 未跟上的 spec 变更**：spec 修订过但实现没同步（仅当能取到 spec 版本/修订信息时报告）
4. **分区聚合，不跨轴重排**：输出为「## Standards 结论」（主流程产物，见输出格式要求）与「## Spec 忠实度结论」两个独立分区；末尾一行总结**各轴**发现数与本轴最严重问题。不选跨轴单一冠军——那是两轴分离要防止的重排。

### 阶段一：确定性准备（ocr CLI）

1. **前置检查（单脚本固化，幂等可重跑）**：`bash <skill目录>/scripts/setup-ocr.sh` 一次完成「未装自动安装 → 版本校验（≥1.9.0，低版本自动升级）→ LLM 配置检测」，按末行状态路由：`OCR_OK` → 阶段二走模式 A；`OCR_OK_NEED_LLM` / `OCR_INSTALLED` → 阶段二走模式 B（或按「初始化步骤 2」由用户选择配置后走 A）；`OCR_FAILED` → 按初始化步骤 1 的失败处理，知识库/跨仓等 Agent 原生场景不受阻继续
2. **模式判定**（git diff 场景主分支检测：按 `release` > `master` > `main` 优先级 `git rev-parse --verify <branch>`，均不存在时追问）：
   - 工作区变更（暂存+未暂存+未跟踪）→ `ocr review`
   - 分支范围 → `ocr review --from <base> --to <branch>`（合并基准模式）
   - 单 commit → `ocr review --commit <hash>`
   - 指定文件/目录全量扫描（无 diff 或陌生代码审计）→ `ocr scan --path <path>`
   - 中断恢复 → `ocr session list` 后 `--resume <session-id>`
3. **dry-run 验证**（可选，不花 token）：`ocr review --preview` 确认可审文件清单与排除原因符合预期

### 阶段二：执行审查（双模式自动选择）

按阶段一前置检查的状态判定（未走前置检查时补跑 `ocr llm test`）：

**模式 A：OCR 全流程驱动（LLM 已配置时的默认）**

```bash
ocr review --rule <skill目录>/rule.json --format json --output /tmp/ocr-result-$(date +%s).json [--from <base> --to <branch> | --commit <hash>]
# 全量扫描：ocr scan --rule <skill目录>/rule.json --path <path> --format json --output <同上>
```

完整管线由 OCR 保证：六道闸门文件筛选（binary/密钥/排除/纳入/扩展名/测试文件）→ 智能文件打包分治（关联文件同包、上下文隔离、天然并发）→ `rule.json` 按路径精准匹配规则 → 内置审查 Agent → review_filter 事实核查 → re_location 行号定位修正。等待命令完成（可能需要数分钟），期间不重复启动。

**Queue 一致性专项前置（确定性脚本，优先于/独立于 LLM 审查）**：可审文件清单命中 Queue 关键路径（`application/library/QueueTopic.php`、`conf/*Queue.php`、`service/Queue/**`）时，先执行（秒级、零 LLM token，结果直接进入最终报告并标注"确定性检查"）：

```bash
python3 <skill目录>/scripts/queue-check.py <仓库根目录> --paths <可审文件列表> [--cross-repo <对照仓>]
```

脚本覆盖 QUEUE-CASE-001/002/003/005、常量名值对应、Client::instance() module、跨仓对比；LLM 审查照常执行，Queue 项以脚本结论为准（脚本确定性高于 LLM 判断）。无 `--paths` 则全量检查（适合存量排查）。

**模式 B：delegate 降级（LLM 未配置且用户暂不配置时）**

`ocr llm test` 失败 → 按「初始化步骤 2」由用户选择配置 LLM（走模式 A）或本次 delegate 降级，**不擅自编造凭据**。降级流程：

```bash
ocr delegate preview --format json [--from <base> --to <branch> | -c <hash>]   # 可审文件清单+排除原因+merge_base
ocr delegate rule --format json --rule <skill目录>/rule.json <path1> <path2>  # 按规则内容分组的审查清单
```

然后 Agent 按规则组 + diff 大小分批（bounded batches）逐文件审查：以 `(path, status)` 为 checklist 单元，每个文件标 `reviewed` 或 `skipped(带原因)`；**发现第一个高危问题后不得停止**，大变更不得选择性跳过文件。diff 获取：range 模式 `git diff <merge_base>..<to> -- <path>`；commit 模式 `git show <commit> -- <path>`；工作区模式 tracked 用 `git diff HEAD -- <path>`、untracked 直接读文件。

### 阶段三：Agent 接管（两模式共用）

1. **渲染（模式 A 必走）**：`node <skill目录>/scripts/report.mjs <result.json>` —— 确定性渲染：剔除 thinking（占原始 JSON 60~70%）、分级映射（critical/high→🔴、medium→🟡、琐碎 low 丢弃）、按严重级排序。**Agent 只读渲染产物（原体积的 15~25%），不读原始 result.json**
2. **核实 Critical/High**：逐条读取对应代码位置验证真实存在（**事实核查原则：只删除被 diff 明确证明错误的评论；证据不足时保留，宁可多花几秒人工确认也不静默丢弃真实发现**）
3. **行号对齐**：输出前核对每条问题的 `path:行号` 与新文件实际内容一致（模式 A 已由 re_location 修正，抽查即可；模式 B 必须逐条核对）
4. **覆盖率核算**：汇总 `total_files / reviewed_files / skipped_files(带原因) / coverage_rate`，任何文件不得静默遗漏（Queue 专项脚本结果计入确定性检查分项）
5. **渲染输出**（格式见下），Critical 必附修复代码，Warning 修复非显而易见时附修复代码

## 输出格式要求

### 代码审查输出

- 使用中文输出，先高风险后一般；IDE 内交互默认**内联模式**（路径+行号可点击跳转），用户要求报告时切换**报告模式**（变更概览 → 🔴 Critical → 🟡 Warning → 🟢 Suggestion → 做得好的地方 → 质量评分 → 修复优先级）
- 每条问题必须使用以下结构：

```
[级别标记] 级别 | 文件路径:行号
现象：<一句话描述具体代码行为>
风险：<一句话描述可能导致的后果>
修复：<可直接执行的操作建议>
```

示例：

```
🔴 Critical | internal/payment/handler.go:42
现象：金额字段直接从请求参数赋值，未校验正负
风险：攻击者可构造负数金额导致资金逆流
修复：添加 if amount <= 0 { return ErrInvalidAmount } 校验
```

- 报告末尾附覆盖率：`覆盖率：42/42 文件已审（100%），跳过 0（原因：无）`

### 知识库文档审查输出

- 按规则编号顺序输出：XUE-OPS-001 → 002 → 003 → 004 → 005 → 006
- 每条结论包含：规则编号与名称、校验结果（✅ 通过 / ❌ 不通过）、不通过时给出具体缺失章节 + 修复建议

### Spec 忠实度结论输出（双轴模式时）

- 使用中文输出，四类发现（缺失/部分实现、范围蔓延、疑似错误、未跟上 spec 变更）分小节呈现；每条结构：

```
[类型标记] 级别 | spec 条目 → diff 位置（或「缺失」）
spec 原文：<引用的验收要求原句>
diff 现状：<实现/缺失情况一句话>
差距：<一句话说明>
```

- 末尾附覆盖统计：`Spec 覆盖：{已核对条目}/{spec 总条目}，缺失 {n}、部分实现 {n}、范围蔓延 {n}、疑似错误 {n}`
- 双轴总末行：`Standards 轴：{n} 项发现（最严重：{...}）；Spec 轴：{n} 项发现（最严重：{...}）`，不做跨轴排序

## 流程检查点（必停）

以下情况必须先追问或**等用户确认**，再继续执行：

1. **范围未指定**：用户未给出文件/目录/diff/PR/提交且工作区无变更 → 追问具体范围。`ocr review` 后提示"无变更可审查"时，追问是否切换分支、指定文件或改用 `ocr scan` 全量扫描
2. **写入诉求未授权**：用户要求"直接改/提交"但未明确授权落盘 → 等确认
3. **跨仓比对涉及敏感信息**：可能读取配置密钥、内网地址 → 等确认脱敏或跳过方案
4. **RPC 兼容性审查缺比对基准**：只提供新版 `.proto`/接口（无旧版）→ 字段编号改动/复用、删除等破坏性变更无法判定，追问旧版 `.proto` 或提示 `git show <base>:<proto路径>` 获取基准。OCR 模式下若 result.json 对 proto 变更未给出兼容性结论，同样需补基准后由 Agent 复核
5. **规则与关注点不匹配**：用户只关注单一维度（如仅安全）但 `ocr review` 输出全维度问题 → 按用户维度过滤呈现，不额外消耗
6. **LLM 配置选择**：模式 B 触发时由用户决定配置 OCR LLM 还是本次降级（见阶段二）

## 问题分级标准（量化判定）

每条问题必须定级，**争议时取最高级**：

| 级别 | 标记 | 判定条件（满足任一） |
|------|------|----------------------|
| **Critical** | 🔴 | 安全漏洞可被外部利用（注入/SSRF/认证绕过）；服务崩溃风险（nil panic/goroutine 泄漏/共享对象并发覆写）；数据丢失或资金错误风险（Queue 不一致/金额篡改/幂等缺失）；违反合规红线（硬编码密钥/敏感信息泄露） |
| **Warning** | 🟡 | 逻辑错误特定条件下可复现；并发不安全但触发概率低；与团队规范明确冲突；缺少必要错误处理 |
| **Suggestion** | 🟢 | 可读性改进；可选性能优化；测试覆盖补充 |

## 常见误用与纠偏

| 误用 | 纠偏 |
|------|------|
| 把"建议项"当"必须修复" | 严格按级别输出，不升级措辞；low 级琐碎项静默丢弃 |
| 脱离变更范围全仓扫雷 | 以 OCR preview 的可审清单为准；`ocr scan` 仅在用户明确要求或无 diff 时使用 |
| 只给结论不给依据 | 每条问题必须带可定位路径与触发证据 |
| 审查时直接改代码 | 除非用户明确授权，只给建议不落盘 |
| 直接编辑 rule.json | 编辑 `rules/*.md` 后执行 `node scripts/build-rules.mjs` 重新生成 |
| 对 result.json 疑似误报直接删除 | 事实核查只删"被 diff 证明错误"的，证据不足保留 |

## 快速示例

```text
用户: /cr service/api/handler/user.go          → ocr scan --path 指定文件
用户: /cr（工作区有变更）                        → ocr review（工作区模式）
用户: 审查 hanqiang/feature/dev 相对 release 的变更 → ocr review --from release --to hanqiang/feature/dev
用户: 对照 PRD 审查这个分支（PRD: https://kb.example.com/collabpage/xxx）→ 双轴模式（OCR 跑 Standards + Agent 跑 Spec 忠实度）
用户: 审查这个 RPC 接口变更的向下兼容性           → 主流程 + 检查点4（proto 基准）
```

> 初始化、知识库文档、跨仓对比等场景的触发判定见「初始化步骤·触发时机」与「场景路由」表，此处不重复。

## 参考文档

- `rules/`：紧凑规则源文件（proto/go/php/vue/web，编辑后需重新编译）；`rules/smells-baseline.md`：Fowler 12 条坏味道基线（编译时追加到每条路径规则，单一源文件）
- `rule.json`：编译产物（`node scripts/build-rules.mjs` 生成），供 `ocr review --rule` / `ocr delegate rule --rule` 使用
- `scripts/build-rules.mjs`：规则编译脚本；`scripts/setup-ocr.sh`：OCR CLI 安装与环境验证脚本（初始化用）；`scripts/queue-check.py`：Queue 一致性确定性检查器（零 LLM）；`scripts/report.mjs`：result.json 报告渲染器（阶段三必用）
- `rules/xuecheng/`：知识库上线文档审查规则（知识库场景使用）
- `legacy-rules/`：v1.x 规则与 checklist 归档（含跨仓清单，已被 `queue-check.py --cross-repo` 取代；仅深度审查按需参考，日常不加载）
- `test/bench/`：评测基准（种子缺陷 + ground-truth + 双版本对比说明）；`evals/`：skill-up 评测配置（维度 8 确定性通道）
- `README.md`：人读入口索引；`USAGE.md`：使用技巧索引
