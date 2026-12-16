# grilling

## 简介

> 商家平台需求灰度收敛拷问 skill：对齐 grilling 的设计树/frontier 机制，整合 grill-me 与 grill-with-docs 两种形态——拷问收敛 + 边问边沉淀 CONTEXT.md 术语与 ADR 决策。

> 本 README 仅作入口索引。触发词、轮次格式、终局判据、NOT for 边界均以 [SKILL.md](SKILL.md) 为唯一维护处，不在此重复。

## 使用场景

需求探讨期的灰度收敛：对计划、决策或想法进行设计树拷问——把每个决策分支问清楚，边问边沉淀术语与 ADR。适合需求走向不清晰、分支多、需要逐个确认的场景；不适合直接产出 PRD 或技术设计（收敛后转下游 skill）。

## 快速开始

1. 触发：发送 `/grilling` + 计划/决策/想法描述（「拷问我这个方案」「把需求问清楚」）。
2. 每轮收到带编号与推荐答案的 frontier 问题组；事实问题 Agent 自己查，决策问题等你拍板。
3. 终局产出：设计树全貌 + 已确认决策清单 + 沉淀产出（CONTEXT.md/ADR）+ 下游路由建议。

核心规则速览（详见 SKILL.md）：frontier 清空才算收敛；找事实是你的工作永远不是用户的；达成共识前不执行任何动作。

## 结构

- [SKILL.md](SKILL.md) — 设计树机制、轮次规则、终局判据、维护契约（唯一维护处）
- [templates/round-format.md](templates/round-format.md) — 轮次输出模板（固化，逐字套用）
- [templates/final-report.md](templates/final-report.md) — 终局收敛报告模板（固化，逐字套用）
- [test-prompts.json](test-prompts.json) — 评测测试用例（evals case 设计源）
- [evals/](evals/) — skill-up 评测配置与回归 case
- 跨 skill 引用：`tech-design/references/context-format.md`（术语表格式）、`tech-design/references/adr-format.md`（ADR 格式）

