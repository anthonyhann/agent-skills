# 团队用户故事拆分（story-splitting）

## 简介

ToB SaaS 用户故事拆分 skill。在规划阶段（stage 1）将 PRD 功能拆为单 sprint（≤ 2 人日）可交付、可验收的 Story。以 INVEST 为质量准则、SPIDR 为拆分维度，要求先消费用户洞察（画像 / 旅程 / 痛点）再拆分。

覆盖团队专项约束：跨端拆分（Vue / Flutter / 小程序）、多租户隔离验证、PHP 遗留模块回归风险评估、依赖链梳理。

## 使用场景

- **规划阶段拆 Story**：拿到 PRD 后，需要拆成开发可领的单 sprint Story。
- **需求评审前置**：评审前先拆出 Story，暴露依赖与风险点。
- **跨端功能规划**：同一功能需在 PC / App / 小程序多端实现，需要拆分并标注共用 API。
- **遗留系统改造**：涉及 PHP 遗留模块，需要评估回归风险并配套回归用例。

**不适用**：写 PRD（用 prd-spec）、排期管理（本 skill 仅给 Story 估时上限）、写测试用例（用 test-case）、代码实现。

## 快速开始

### 触发方式

- **明确指令**：`/story-splitting`（直接触发，进入拆分流程）
- **触发词**：用户故事拆分、story 拆分、拆 story、PRD 拆分、INVEST、SPIDR、需求拆分、拆需求

### 输入

1. PRD 功能点（含可验证 AC）
2. 用户洞察输入（用户画像 / 旅程地图 / 痛点清单）

### 输出

- Story 列表（STORY-XXX 格式卡片，含 AC / 依赖 / 端 / 估时 / 标签）
- 依赖 DAG（标注关键路径）
- 待确认问题清单（如有）

### 示例

对用户说：

> 帮我把这个 PRD 拆成 story：[贴 PRD 内容]，用户洞察：[贴画像/旅程/痛点]

skill 会按 6 步流程产出 Story 列表。

## 核心方法论

- **INVEST**：Independent / Negotiable / Valuable / Estimable / Small / Testable（判定标准与违规处理见 SKILL.md，单一出处）
- **SPIDR**：Spike / Paths / Interfaces / Data / Rules（维度判定表见 SKILL.md Step 3）
- **洞察驱动**：每个 Story 必须标注洞察来源或 `assumption=true`

## 文件结构

```
story-splitting/
  ├── SKILL.md              # 主技能文件
  ├── README.md             # 本文件
  ├── test-prompts.json     # 评测测试用例
  └── references/           # 下沉参考资料
      ├── invest-spidr-cheatsheet.md
      ├── story-examples.md
      └── multi-tenant-checklist.md

