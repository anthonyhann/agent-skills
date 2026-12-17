# bug-triage

> 团队 Bug 诊断与分级 skill v2.1。两段式：先诊断（diagnosing-bugs 六阶段纪律——red-capable 反馈回路 → 复现最小化 → 可证伪假设 → 插桩 → 修复+回归测试），后处置（P0-P3 分级、多租户越权专项判定、定责路由与 SLA 升级）。

> 本 README 仅作入口索引。触发词、六阶段流程、分级标准、SLA、NOT for 边界均以 [SKILL.md](SKILL.md) 为唯一维护处，不在此重复。

## 使用场景

- **本地 bug 根因诊断**：有代码上下文/报错堆栈，Agent 构建 red 回路逐阶段定位根因并修复。
- **缺陷分级定级**：仅 QA 缺陷描述（线上环境无法本地复现），直接输出分级结论 + BUG 卡片 + 定责 + SLA。
- 不适用：线上日志/订单/配送排查、代码审查发现缺陷、写测试用例、工单系统流转（边界见 SKILL.md「诚实边界」）。

## 快速开始

1. 触发：发送 `/bug-triage`，或描述 bug（「诊断这个 bug」「debug this」「这个 bug 严重吗」）。
2. 诊断模式：提供代码上下文/报错堆栈，Agent 构建 red 回路逐阶段定位根因并修复。
3. 分级模式：仅提供缺陷描述（线上环境），直接输出分级结论 + BUG 卡片 + 定责 + SLA。

核心规则速览（详见 SKILL.md）：先回路后假设，无 red 回路不做假设；多租户越权一律 P0 无例外；分级必溯源；复现率不臆断；信息不足宁可升级。

## 结构

- [SKILL.md](SKILL.md) — 诊断六阶段 + 分级处置（唯一维护处）
- [scripts/new-case.sh](scripts/new-case.sh) — 交付物骨架生成器（BUG 卡片 + 最终报告模板）
- [scripts/cleanup-check.sh](scripts/cleanup-check.sh) — Phase 6 插桩清零固化检查
- [scripts/hitl-loop.template.sh](scripts/hitl-loop.template.sh) — 人工参与回路模板（Phase 1 构造方式 10）
- [test-prompts.json](test-prompts.json) — 评测测试用例设计源
- [evals/](evals/) — skill-up 评测配置与回归 case（6 case）
- [references/](references/) — 分级示例对照、多租户越权排查清单（按需加载）

