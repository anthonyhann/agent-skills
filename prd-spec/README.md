# prd-spec

## 简介

面向 ToB SaaS 团队的产品视角 PRD 起草、评审与改版工具，也能把产品经理写的需求草稿转成前端 PRD。

**规则与工作流唯一权威是 [`SKILL.md`](SKILL.md)。** 本文件只提供入口，不复制结构、评分或写作规则。

## 命令

| 场景 | 命令 | 输入 |
|---|---|---|
| 从零起草，或把旧 PRD 重写成新结构 | `/prd-draft`（别名 `/draft-prd`） | 需求、旧 PRD、原型、外部资料 |
| 评审完整性、可读性、可验收性 | `/prd-check`（别名 `/review-prd`） | PRD 路径或知识库链接 |
| 已定稿需求发生口径变化 | `/prd-rework` | 旧 PRD、变更决策、生效范围 |
| 把产品经理的需求草稿转成前端 PRD | `/fe-prd` | 需求草稿、原型 |
| 按五个问题评审前端 PRD | `/fe-prd-check` | 前端 PRD 路径或知识库链接 |

## 快速开始

```text
/prd-draft 以 <原 PRD 链接> 和 <原型> 为素材，存在的问题先和我确认。
/prd-check 评审 <PRD 路径>，重点关注范围边界与可测试性。
/prd-rework 旧 PRD <路径> + 变更：<口径变化>，出改版包。
/fe-prd 以 <需求草稿路径> 和 <原型> 为素材，出前端 PRD，最多问一轮。
```

## 直接运行 lint

```bash
cd <skill 根目录>
python3 scripts/prd_lint.py <prd.md> --profile product --format text    # 产品视角
python3 scripts/prd_lint.py <prd.md> --profile product --format human   # 中文规则名与修法，贴评审附录
python3 scripts/prd_lint.py <前端 PRD> --profile frontend --format text
python3 scripts/prd_lint.py --selftest
```

不传 `--profile` 时自动识别产品 / 前端视角。检查模式、退出码与各条规则见 `SKILL.md` 第 2、7、8 节。

## 维护者回归

脚本回归与行为回归的入口、用例说明见 [`evals/eval.md`](evals/eval.md)。

## 资产导航

| 路径 | 职责 |
|---|---|
| `SKILL.md` | 工作流与规则语义唯一权威 |
| `templates/` | 产品 PRD、评审报告、改版包的骨架；`prd-template-frontend.md` 为前端 PRD |
| `scripts/prd_lint.py` | 检查入口（product 产品视角、frontend 前端视角） |
| `scripts/prd_lint_product.py`、`scripts/prd_lint_frontend.py` | 两种视角的检查实现与内置自测 |
| `scripts/run-agent.sh` | 行为回归的评测脚本：把提示词交给 AI 命令行工具并提取回复正文 |
| `references/product-view-model.md` | 设计依据、外部来源与去「AI 味」复盘，不定义现行规则 |
| `references/frontend-view.md` | 需求草稿转前端 PRD 的做法与例子、最容易漏的交互、调研来源 |
| `references/frontend-defaults.md` | 前端 PRD 的默认约定与待确认项 |
| `references/human-writer.md` | 换位读清单（交付前过一遍） |
| `references/visual-asset-migration.md` | 图示取出、存证、源文件与转写操作 |
| `test-prompts.json`、`evals/` | 行为用例设计源、执行 case 与 fixtures |
