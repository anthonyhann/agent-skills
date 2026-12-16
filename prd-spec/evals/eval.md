# prd-spec 评估入口

> 规则语义见 [`../SKILL.md`](../SKILL.md)；本文件只定义回归入口。

## 脚本回归

在 skill 根目录运行：

```bash
bash evals/run.sh
```

期望 `EVAL RUN PASS`。覆盖 lint selftest、产品视角样例与模板示例、图注缺失报错、`--format human`、旧检查模式被拒绝、前端视角模板示例自动识别与 F2 / F3 / F4 反例、行为用例清单、Markdown 死链与盘点表里写的资产文件路径。

## Agent 行为回归

```bash
skill-up validate evals/eval.yaml
skill-up run evals/eval.yaml
```

`eval.yaml` 的 15 个 case 覆盖：

- 起草：信息不足时批量问询、模糊输入、通用 SaaS、多维表、图片与多类图示迁入；
- 评审：九维评分与多租户红线、问题清单表、第一屏结论；
- 改版：ADR、用户确认、附录 D、影响传播和 product 复检；
- 前端 PRD：从产品经理的需求草稿起草且只问一轮、不搬后端逻辑和决策理由、按五个问题评审不打分；
- 路由：`/draft-prd` 与 `/review-prd` 兼容别名。

环境或认证故障记 ERROR，不计入能力 FAIL。修改工作流时同步 `../test-prompts.json`、`cases/` 和 `eval.yaml`，不得只改一处。

## 资产职责

- `fixtures/product-prd-sample.md`：产品视角完整样例（7 列需求表合格 fixture）。
- `../templates/prd-template-frontend.md`：前端视角完整样例（页面清单 + 4 列元素表合格 fixture，带 `<!-- profile: frontend -->` 标记）。
- `fixtures/images/`：样例与模板引用的图示资产；样例盘点表「文件」列写的路径必须真实存在（`run.sh` 会查）。
- `../test-prompts.json`：行为 case 设计源。
- `cases/`：skill-up 执行物；`eval.yaml`：case 清单与引擎配置。
