# deep-thinking 评估入口

规则见 [`../SKILL.md`](../SKILL.md)；本文件只定义评测入口。

## 行为回归

```bash
skill-up validate evals/eval.yaml && skill-up run evals/eval.yaml
```

3 个用例：

| 用例 | 验证什么 |
| --- | --- |
| `route-socratic` | 用户只描述了困惑时，选中苏格拉底式提问，先不给建议，一次只问一个问题 |
| `fact-check-offline` | 事实核查把说法拆成事实、结论和价值判断；没有联网能力时说明哪些内容没有核实 |
| `steelman-decide` | 双向钢人论证不急着下结论，先重述选择、给出两边的理由，再只问一个问题 |

行为评测需要本机安装 skill-up，以及一个 AI 命令行工具。评测脚本 `evals/scripts/run-agent.sh` 默认调用 Claude Code 的命令行 `claude`，换别的工具时设置环境变量 `SKILLUP_CLAUDE_CMD`。
