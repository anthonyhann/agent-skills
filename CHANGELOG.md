# 更新日志

本项目的版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.1.0] - 2026-12-16

### 新增

- **deep-thinking**：12 个深度思考方法，分五个场景：问清问题、学习、解决问题、决策、认识自己。方法来自卡兹克整理的 12 个 Prompt，封装时做了改写，说明见 `deep-thinking/references/source.md`。
- 新增 11 个脱敏后的 skill：`go-frame`、`tdd`、`story-splitting`、`rust-production`、`skill-creator`、`skill-pipeline`、`skill-linter`、`code-review`、`bug-triage`、`e2e-tester`、`unit-test-gen`。
- README 增加六个工作流：从想法到需求、开发新功能、排查线上问题、做技术决策、创建并改进 skill、给 Agent 加安全防护。

### 变更

- 全部 skill 的行为评测脚本统一为 `run-agent.sh`，默认调用 Claude Code 的命令行，可用环境变量 `SKILLUP_CLAUDE_CMD` 换成别的工具。
- `skill-linter` 和 `skill-pipeline` 里检测内部域名的规则改为可配置：内部域名后缀由环境变量 `INTERNAL_DOMAIN_SUFFIX` 指定，默认是 `internal`。

## [1.0.0] - 2026-12-16

首次发布，包含四个 skill。

- **grilling**：用设计树逐个分支地拷问需求，边问边把术语写进 `CONTEXT.md`、把决策写成 ADR。
- **prd-spec**：起草、评审和改写产品视角 PRD；把产品经理的需求草稿转成前端 PRD；带检查脚本。
- **skill-evals**：按 8 个维度给 skill 评分，自动优化并实测验证，生成成果卡片（Muse 设计语言）。
- **security-guard**：输入侧和输出侧共 14 类安全检测，规则可以用 JSON 扩展。

## 关于内容来源

这四个 skill 最初在一个内部 skill 集合里开发和迭代，发布到 GitHub 时做了脱敏处理：去掉了内部系统的名称和地址，示例数据换成了虚构内容。各 skill 的评测用例和示例可能与内部版本不同。

[1.1.0]: https://github.com/anthonyhann/agent-skills/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/anthonyhann/agent-skills/releases/tag/v1.0.0
