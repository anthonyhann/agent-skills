# e2e-tester

## 简介

本地 Web E2E 的 Skill 入口。维护和执行规则只在 [SKILL.md](SKILL.md) 定义。

## 使用场景

- [A · 链路验证](SKILL.md#a--链路验证)
- [B · 脚手架与断言](SKILL.md#b--脚手架与断言)
- [C · 功能验收](SKILL.md#c--功能验收)

## 快速开始

从 [SKILL.md](SKILL.md) 选择路线并按对应步骤执行。

## 验证

在 Skill 目录运行：

```bash
node --test scripts/tests/e2e-acceptance.test.mjs
skill-up validate evals/eval.yaml
skill-up run evals/eval.yaml
```

Node 测试验证脚本和夹具；skill-up 用例验证回答中的路由、步骤和门禁说明，不运行真实业务 E2E。
