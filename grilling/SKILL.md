---
name: grilling
version: 1.1.0
description: "商家平台需求灰度收敛拷问 skill：对计划、决策或想法进行无情拷问（设计树/frontier 机制），直到需求的每一个问题分支都得到解决。以设计树映射全部决策，按轮次（round）推进 frontier（前置已 settle 的全部问题），每问编号并附推荐答案；事实类问题自行查证（读代码/查库/派 sub-agent），决策类问题留给用户；拷问过程中术语被锐化即写入 CONTEXT.md、决策满足 ADR 三条件即落 ADR（格式权威源在 tech-design）。触发词：拷问我、拷问、需求探讨、灰度问题、把需求问清楚、需求分支逐个确认、逼问需求、拷问这个方案、grill、grilling、需求收敛、问题分支都问一遍、grilling。明确指令：/grilling（直接触发，进入拷问收敛流程）。NOT for：PRD 正式撰写（用 prd-spec）、技术设计与模块设计（用 tech-design）、skill 创建引导（用 skill-pipeline）、工单系统操作（用 工单系统 skill）。"
# ── 双写同步契约（见文末「维护契约」）─────────────────────────────────────
# triggers / not 与 description 内「触发词：/NOT for：」必须逐字一致；
# 唯一内容源 = description，改触发词或边界时先改 description 再同步下两行。
triggers: 拷问我、拷问、需求探讨、灰度问题、把需求问清楚、需求分支逐个确认、逼问需求、拷问这个方案、grill、grilling、需求收敛、问题分支都问一遍、grilling
slash-cmd: /grilling [计划/决策/想法描述] — 触发设计树拷问收敛流程
not: "PRD 正式撰写（用 prd-spec）、技术设计与模块设计（用 tech-design）、skill 创建引导（用 skill-pipeline）、工单系统操作（用 工单系统 skill）"
allowed-tools: Read（读代码/CONTEXT.md/文档/模板）, Write（写 CONTEXT.md/ADR）, Edit（改 CONTEXT.md/ADR）, Grep（代码查证）, Bash（查证命令）, AskQuestion（结构化提问）
---

# grilling — 需求灰度收敛拷问

> 定位：需求探讨期的**灰度收敛器**。无情拷问用户直到达成共享理解：把计划/决策/想法映射为**设计树（design tree）**，每个决策分叉出挂在它下面的后续决策，逐轮推进直到 frontier 清空——每一个分支都被访问，没有任何东西被静默假设。
> 两种形态合一：grill-me（纯拷问）+ grill-with-docs（拷问中边问边沉淀 CONTEXT.md 术语与 ADR 决策）。

## 核心机制：设计树 + frontier 分轮拷问

把需求的全部决策映射为设计树。**frontier** 是前置决策均已 settle 的那些决策——**现在**就能问、不用先猜还没听到的答案的问题。

**启动**（触发后、输出第 1 轮前）：解析输入 → 列出显式决策与隐含假设决策（未被明说的默认也入树）→ 构建含依赖边的设计树 → 计算 frontier → 按 `templates/round-format.md` 输出第 1 轮。

按**轮次（round）**推进：

1. 一轮之内把整个 frontier **问完**：每个问题编号、附你的推荐答案。
2. **等用户全部回答**后才进入下一轮。
3. 每轮用户的回答重塑设计树：settle 的决策把 frontier 外推，解锁原本依赖它们的问题；重算 frontier，开始下一轮。
4. 答案依赖本轮仍未 settle 的另一个问题的问题，属于**更晚的轮次**，本轮不问。

## 输出模板（固化，防漂移）

| 场景 | 模板 | 使用时机 |
|------|------|---------|
| 每轮问题组 | `templates/round-format.md` | 输出每轮前读一次，**逐字套用** |
| 拷问收敛报告 | `templates/final-report.md` | frontier 清空、输出终局前读一次，**逐字套用** |

禁止偏离模板结构；`<...>` 为占位符，其余逐字保留。

## 事实自己查，决策留给用户

**找事实是你的工作，永远不是用户的。** frontier 上的问题需要环境事实（文件系统、代码现状、库、配置、数据）时：

- 自己查：读代码、Grep、查配置；需要深入探索时**派 sub-agent** 去查。
- **不阻塞**：正在跑的探索是一个未 settle 的前置，只有它下游的问题等它回报；frontier 上其余问题照常本轮就问。
- **决策是用户的**：每个决策都摆给用户并等待。

禁止把任何「你自己 grep 30 秒能知道」的东西拿去问用户。

## 边问边沉淀（即时落盘，不攒批）

拷问进行中，两类产出即时落盘：

1. **术语锐化**：用户用了模糊或多义词，被你逼问出精确边界后——首次写术语前读 `tech-design/references/context-format.md`，按其格式**当场写入项目 CONTEXT.md**（格式权威源在该 skill，本 skill 只引用不复制）。项目尚无 CONTEXT.md 时 lazy 创建。
2. **决策落 ADR**：决策满足三条件（难逆转 / 无上下文会困惑 / 真实权衡的结果）时——首次落 ADR 前读 `tech-design/references/adr-format.md`，按其格式当场落 `docs/adr/NNNN-slug.md`。不满足三条件的决策不落，避免 ADR 通胀。

## 终局判据

会话在 **frontier 清空**时结束：设计树的每个分支都被访问过，没有任何东西被静默假设。终局输出「拷问收敛报告」，必含四节：设计树全貌 / 已确认决策清单 / 沉淀产出 / 下一步路由建议（结构逐字套用 `templates/final-report.md`）。

**未达成共享理解（frontier 未清空或用户未确认）之前，不进入任何执行动作。** 用户明确说「够了/先这样」时：把剩余未问分支列为「显式搁置 + 担保人 + 风险」，同样视为合法终局。

## 异常处理

| 场景 | 处理 |
|------|------|
| 用户离线答不了本轮 | 不空等：按推荐答案标记「假设推进」继续下一轮，用户回来后回显假设清单请其确认/推翻 |
| 问题依赖正在探索的 sub-agent | 该问题推入后续轮次，frontier 其余问题本轮照问 |
| 拷问中发现需求自相矛盾 | 当场摆出矛盾，作为最高优先级问题进入 frontier 头部 |
| 术语与项目 CONTEXT.md 冲突 | 按权威格式当场更新术语表，并向用户回显变更 |
| 用户把决策踢回给你（"你觉得呢"） | 给出有立场的推荐 + 理由，最终确认仍等用户 |
| 需求明显该走 PRD 流程而非拷问 | 提示可直接用 prd-spec，不硬拷 |

## 诚实边界

本 skill **做不到**：① 替用户做决策（推荐答案只是推荐，决策与确认是用户的）；② 保证收敛后的需求可实现性（可行性验证在 tech-design / prototype）；③ 沉淀 CONTEXT.md/ADR 之外的工程产物（PRD/技术设计由下游 skill 产出）；④ 对用户拒绝回答的分支强行收敛（只能显式搁置并标风险）。

## 维护契约（单一事实源）

1. **触发词清单**唯一内容源 = frontmatter `description`；`triggers` 字段为其双写副本，改动必须两处同步。
2. **NOT-for 清单**唯一内容源 = frontmatter `description` 尾部；`not` 字段为其双写副本，改动必须两处同步。
3. **输出格式**唯一内容源 = `templates/round-format.md` 与 `templates/final-report.md`，正文不复制模板细节。
4. **CONTEXT/ADR 格式**不在本 skill 复制，以 `tech-design/references/` 为权威源，只引用。
5. README.md 仅作入口索引，不重复本文件内容。

