# 安全策略

## 数据与隐私

- **检查脚本只在你的电脑上运行**：`prd-spec/scripts/prd_lint.py` 和 `security-guard/scripts/security_guard.py` 不联网，也不收集任何数据，处理结果只输出到终端。
- **在 AI 助手里使用时**：被处理的文字会发送给你所用模型的服务商，这一点和其他对话一样。处理没有公开的文档之前，请确认你使用的模型服务符合你们的数据要求。
- **security-guard 的检测结果**包含它发现的敏感片段，分享检测报告前请自行确认内容。

## 已知限制

- **security-guard 是辅助检查，不是安全边界。** 它基于规则匹配，会有漏报和误报，不能代替对输入权限和输出内容的审核。
- **skill-evals 会修改 skill 文件。** 优化循环开始前会新建分支，每一轮改动都可以回滚。仍建议在提交修改前先查看改动内容。
- **skill-evals 的评分是参考，不是结论。** 维度 1~7 靠静态检查，维度 8 靠实测。评分和测试 prompt 的质量有关。

## 报告安全问题

请**不要**在公开 issue 里报告安全问题。

通过 GitHub 的 [Private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability) 提交，或者在仓库主页点 Security → Report a vulnerability。

请包含复现步骤、影响范围和你认为的修复方向（如果有）。我会在 7 天内回复确认，修复后公开致谢（如果你愿意署名）。

## 支持的版本

只对最新发布的版本提供安全修复。
