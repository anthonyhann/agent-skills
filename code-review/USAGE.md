# code-review 使用指南

> 本文档只保留**人读使用信息**（环境说明、使用技巧、修复优先级建议）。初始化、双执行模式、LLM 配置、主分支检测、审查流程等**能力描述一律以 [SKILL.md](SKILL.md) 为唯一维护处**，此处不重复。

## 环境要求

- **ocr CLI**（[open-code-review](https://github.com/alibaba/open-code-review) ≥1.9.0）：未安装时执行 `/cr` 会自动引导初始化（`scripts/setup-ocr.sh`），也可手动运行该脚本
- **ocr LLM**（可选）：配置后启用模式 A 全流程驱动；未配置时由用户选择配置或本次走模式 B（delegate 降级，Agent 自审），不自动降级。配置方式见 SKILL.md「初始化步骤 2」
- Claude Code CLI / AI 助手 环境无需任何配置，Skill 自动加载

## 使用技巧

```text
# 四种审查模式
/cr                                  # 工作区变更（暂存+未暂存+未跟踪）
/cr --from release --to feat/x       # 分支范围（合并基准）
/cr -c abc123                        # 单 commit
/cr internal/logic/                  # 指定目录全量扫描（ocr scan，无 diff 场景）
继续上次中断的审查                     # ocr session list + --resume

# 专项聚焦：只看某类问题
请只检查安全问题，不要检查代码规范
只关注性能问题

# Queue 关键变更（触发文件：QueueTopic.php / conf/*Queue.php / service/Queue/**）
请做 Queue Topic 到 Worker 的一致性专项检查，并给出上线风险摘要

# RPC / proto 变更（提供旧版 .proto 或由 Agent 用 git show 取基准，兼容性判定更准）
审查这个 proto 变更的向下兼容性

# 审查后快速修复
请帮我修复这个 SQL 注入问题           # AI 生成修复代码（仍需你确认后落盘）
```

## 问题修复优先级（使用侧建议）

| 级别 | 时限 | 典型问题 |
|------|------|---------|
| 🔴 Critical | 立即（1-3 天内） | 安全漏洞、逻辑漏洞、数据丢失、崩溃风险、严重性能问题 |
| 🟡 Warning | 1-2 周内 | 规范冲突、性能优化机会、可维护性、测试覆盖不足 |
| 🟢 Suggestion | 随迭代 | 风格、命名、注释、小幅优化 |

> 定级标准以 SKILL.md「问题分级标准」为准。

## 维护入口

- 规则维护流程（编辑 `rules/` → 编译 → 验证）与各脚本用法见 [README.md](README.md)「规则维护」
- 回归验证：`test/bench/run.md`；效果数据：`test/bench/RESULTS.md`
