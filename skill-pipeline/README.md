# skill-pipeline

## 简介

Skill 创建统一流水线 —— 通过引导式问答 + 自动质量门禁 + 评测闭环，确保任何人创建的 Skill 都达到团队基线标准。团队内每个人创建 skill 时描述能力、对 AI 认知水平参差不齐，导致产出质量不一致；本工具通过流程标准化和自动化门禁，把"依赖人的能力"变为"依赖流程的兜底"。

## 快速开始

无需安装，直接告诉 Agent `帮我创建一个 skill`，或使用明确指令 `/skill-pipeline`。流程依次执行：引导式采集 → 自动生成 → lint 检查 → 评测评分 →（如需）自动修复 → 交付确认。

## 核心特性

- **引导式需求采集**：用选择题代替开放式提问，降低表达门槛
- **自动质量门禁**：G0（需求完整性）→ G1（结构合规）→ G2（评分达标）→ G3（修复有效）
- **兜底修复循环**：评分不达标时自动优化，最多 3 轮
- **类型模板库**：5 种常见 Skill 类型的预置模板和默认配置
- **容错降级**：信息不足时用默认值兜底，不阻塞流程

## 使用方式

直接告诉 Agent `帮我创建一个 skill`，或使用明确指令 `/skill-pipeline`。

## 流程总览

```
用户输入（哪怕很模糊）
  ↓
Phase 0: 引导式采集（选择题→填空题→回显确认→证据采集）
  ↓ [G0: 需求完整性校验]
Phase 1: 自动生成 SKILL.md
  ↓ [G1: skill-linter 结构检查]
Phase 2: 自动评测评分
  ↓ [G2: 总分 ≥ 60/100]
Phase 3: 自动修复循环（如需）
  ↓ [G3: 优化后 > 优化前]
Phase 4: 交付确认
```

## 与其他工具的关系

| 工具 | 职责 | 本 pipeline 如何使用 |
|------|------|---------------------|
| skill-creator | Skill 生成核心逻辑 | Phase 1 调用其模板和生成规则 |
| skill-linter | 结构规范检查 | Phase 1 G1 门禁调用 |
| skill-evals | 效果评估和优化 | Phase 2-3 调用评分和修复 |

## 文件结构

```
skill-pipeline/
├── SKILL.md                        # 主 Skill 定义（流程骨架，细节在 references）
├── README.md                       # 本文件
├── test-prompts.json               # 验证用例（happy/边界/负面）
├── references/
│   ├── guided-intake.md            # 准入判断 + 引导式问答完整逻辑（Phase 0 唯一权威）
│   ├── type-templates.md           # 类型模板库（A-E 五类，含兜底默认值）
│   └── quality-gates.md            # 门禁规则/阈值/团队配置 + 数据安全基线
└── scripts/
    └── pipeline-runner.sh          # G1 门禁自动化脚本
```

> 设计约定：同一内容只在一处定义——SKILL.md 保留流程骨架与门禁判定标准，问答细节、门禁规则、脱敏基线分别收敛在上述三个 references 中，避免多处维护。

## 团队配置

可在 `references/quality-gates.md` 中调整团队质量基线：

- `pass_score`：评分通过阈值（默认 60，建议从低开始逐步提高）
- `max_fix_rounds`：最大自动修复轮次（默认 3）
- `security_level`：安全检查级别（strict/normal/relaxed）

## 适用场景

- 团队新人第一次创建 Skill
- 非技术同学想把重复工作自动化
- 需要快速产出符合规范的 Skill
- 团队想统一 Skill 创建标准

## 不适用场景

- 修改已有 Skill 的小问题 → 直接编辑
- 只想做规范检查 → 用 `skill-linter`
- 只想评估优化现有 Skill → 用 `skill-evals`
