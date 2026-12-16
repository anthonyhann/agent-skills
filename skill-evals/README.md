# Myt Skill Evals

## 简介

商家平台 Agent Skill 评估与自动优化工具（借鉴 Karpathy autoresearch 实验循环）。功能说明、工作流、触发词等**均以 [SKILL.md](./SKILL.md) 为唯一权威定义**，本文件只负责安装与入口。

## 使用场景

评估 skill 质量、优化单个 skill、扫描变更增量重评、查看优化历史与健康面板——场景与指令对照表见 [SKILL.md「快速使用」](./SKILL.md#快速使用)。

## 快速开始

```bash
# 全局安装（Claude Code）
cp -r skill-evals ~/.claude/skills/skill-evals/

# 依赖就绪（完整依赖声明见 SKILL.md「环境与路径」）
jq --version  # 必须有 jq（brew install jq）；skill-up 首次运行自动安装
```

安装后在 Agent 中说触发语即可，例如：「优化 code-review skill」「评估 skill 质量」「skill 健康状态」。

## 运行时产物

| 文件 | 说明 |
|------|------|
| `results.json` | 清单与 triage 快照、Quick Scan 基准时间（已 .gitignore，仅本地） |
| `results.tsv` | 优化实验 append-only 日志（项目仓库内提交共享，安装副本仅本地） |

## 许可证

MIT
