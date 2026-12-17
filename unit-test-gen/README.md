# unit-test-gen（/unit-test-gen）

> 本文件仅是人读入口索引，完整流程见 [SKILL.md](SKILL.md)（唯一指令源 SSOT）。

## 简介

三层测试生成 skill：分析项目代码，识别全部业务场景与 8 类边际场景，先生成场景分析报告（人工确认），再生成可直接运行的测试文件并运行验证。支持单文件 / 目录 / 项目 / 代码片段粒度。三层：单元测试 / 集成测试 / API HTTP 测试（接口级，非 request_id 链路对账类 e2e）。支持 `--level unit|integration|api`（逗号多选）按需裁剪测试层级，无指定默认语言包 manifest 声明的全部层级（部分项目或需求无需全链路三层测试，可省资源）。语言能力由各语言包 `references/{lang}/manifest.md` 自声明（检测信号/支持层级/层级文件/默认命令），主流程语言无关，新语言接入零改主流程；已接入语言包索引见 `references/common/language-manifest.md` §6。

## 三层知识架构

| 层 | 位置 | 承载 |
|----|------|------|
| L1 通用流程 | `SKILL.md` | 语言包发现机制 + Step 1-6 骨架 + 占位符规则（主流程语言无关） |
| L2 语言机制 | `references/common/` + `references/{lang}/` | 语言级测试规范与框架机制，能力由各语言包 `manifest.md` 自声明（当前：Go 1.25 / PHP-Yaf+QFramework） |
| L3 项目知识 | 目标项目 `.knowledge/tests/` | 项目级约定与运行命令，经 `/knowledge-wiki ask test "<模块>" [--level]` 聚合注入 |

## 快速开始

```
/unit-test-gen service/order.go                     # Go：按 golang manifest（levels: [unit]）生成单元测试
/unit-test-gen application/models/Service/Xxx.php   # PHP 按层级自动判断（默认 manifest levels 全集 = 三层）
/unit-test-gen application/models/Service/Xxx.php --level unit           # 只要单元测试层
/unit-test-gen application/controllers/Xxx.php --level unit,api           # 单元+API 两层，跳过集成
/test-improve tests/Integration/Xxx/XxxTest.php  # 局部补充模式
```

## 文件索引

- `SKILL.md` — 完整工作流（流程 / 语言包发现机制 / 占位符 / 异常处理）
- `references/common/` — 通用：`edge-case-types.md`（8 类边际场景）、`guardrail-rules.md`（护栏 R1-R17）、`knowledge-integration.md`（L3 知识包集成规范）、`language-manifest.md`（语言包能力声明规范：schema / 信号语义 / --level 交集算法 / 新语言接入 checklist）
- `references/{lang}/manifest.md` — 各语言能力声明（检测信号 / 支持层级 / 层级文件 / 默认命令），新语言接入入口（当前：`golang/`、`php/`）
- `references/golang/core.md` — Go 测试规范（mockery / table-driven / -race / 覆盖率）
- `references/php/` — `core.md`（语言路由 + Yaf 框架机制速查）、`unit.md`、`integration.md`、`api.md`（三层机制层规范）
- `templates/` — 占位符模板，按语言隔离：`golang/`（test-code-patterns / mock-template）、`php/`（integration / api 测试模板）、`common/`（stage1、stage2 报告）
- `scripts/` — 脚本：`check-deps.sh`（通用薄调度器：按各语言 manifest 信号自动发现并委托 `scripts/{lang}/check-deps.sh`）、`level-intersect.sh`（`--level` 交集校验确定性实现，输出 language-manifest.md §4 标准措辞）、`golang/`（check-deps / check-coverage 覆盖率门槛 ≥80%）、`php/`（check-deps，容器等环境项参数化、取值于项目知识包 env）
- `evals/` — 评测用例（开发者资产，`skill-up run` 回归；common/ 目标追问与层级参数路由、php/ 路由与层级默认、golang/ 边际覆盖与层级能力交集；拒闸用例已随闸门移除而停用，保留待恢复）
- `test-prompts.json` — 测试 prompt 集，与 `evals/eval.yaml` 加载的 active case 一一对应（id/prompt/judge 同源，新增 case 两处同步）

## 项目接入

在目标项目 `.knowledge/tests/` 录入测试知识（`/knowledge-wiki in`，type=test），**所有项目遵循同一套拆录标准**（见 skill `references/common/knowledge-integration.md` 「统一拆录标准」节）：通用语言规范留在 skill L2，项目库只录项目实例。推荐粒度：`test-{level}-env`（运行环境与命令）、`test-{level}-rules`（编写规范）、`test-{level}-pitfalls`（坑点经验）、`test-{level}-infra`（基础设施清单）。参考实现：saas 项目 `.knowledge/tests/`（11 篇，覆盖 unit/integration/api 三层）。

## 不适用

解释代码逻辑（直接提问）、性能压测（`go test -bench` 或专用工具）、查看覆盖率报告（`go tool cover -html` / `phpunit --coverage-html`）。
