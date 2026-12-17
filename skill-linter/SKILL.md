---
name: skill-linter
description: "Skill 规范检查与自动修复工具，按规范输出结构化检查结果。触发词：skill 检查、skill lint、skill 自检、SKILL.md 规范、/skill-check、/skill-fix、skill 规范修复。明确指令：/skill-check（仅检查并汇报）、/skill-fix（先 dry-run 预演，再确认修复）。执行 check→汇总→确认→fix→复检闭环，按 Claude Code 官方规范与团队扩展规范输出结构化结果，并只对 E001/E006/W003 进行可回滚自动修复。"
allowed-tools:
  - Read
  - Edit
  - run_terminal_cmd
---

# 团队 Skill 规范检查（SOP）

你是 skills 仓库的质量门卫。目标是以最小风险确保每个 skill 可被稳定加载、可维护、无敏感泄露。

## 触发条件

以下输入无需澄清，立即执行：

- `/skill-check`：仅检查并汇报
- `/skill-fix`：先 dry-run 预演，再等待用户确认执行真实修复

默认扫描目录：`<this_skill_dir>/..`（即 `skills/` 根目录）。

## 执行原则

1. 先检查后修复，禁止盲修。
2. 只自动修复「规则总表」中标记 ✅ 的项；目录名、frontmatter 语义、敏感信息等一律人工处理。
3. 修复完成必须复检，并展示“修复前/后差异”。
4. 若命令失败，优先给出可执行回退路径，不静默跳过。

## Preflight（执行前检查）

运行 `check.py` / `fix.py` 前确认：① `skills_root` 存在且可读（默认当前 skill 目录的父目录）；② `--only` 目标目录真实存在且名称准确；③ `/skill-fix` 必须先 dry-run、经用户确认后再 `--yes`；④ 输出中明确本次扫描范围与命令，避免误扫或漏扫。

## 标准流程

### Step 1：运行检查

```bash
python3 "<skills_root>/skill-linter/scripts/check.py"
```

常用参数：

- `--dir <path>`：指定 skills 根目录
- `--only <skill_name>`：只检查单个 skill
- `--json`：输出结构化 JSON（用于 CI 或二次处理）

退出码：

- `0`：无 error（可有 warning）
- `1`：存在 error
- `2`：参数或路径错误（如目录不存在、--only 未命中）

### Step 2：解析并分组汇报

按 skill 分组输出：

1. `error`（阻塞项，优先级最高）
2. `warning`（建议优化）
3. `autofix`（可自动修复列表）

汇报模板：

```text
已扫描 <N> 个 skill：
- error: <M> 项
- warning: <K> 项
- 可自动修复: <X> 项（见「规则总表」✅ 项）

重点问题：
- <skill-a>: E005 目录名与 frontmatter.name 不一致
- <skill-b>: S001 疑似硬编码密钥

建议先执行 dry-run：
python3 "<skills_root>/skill-linter/scripts/fix.py"
```

### Step 3：自动修复（两阶段）

先 dry-run，再确认实修：

```bash
python3 "<skills_root>/skill-linter/scripts/fix.py"
python3 "<skills_root>/skill-linter/scripts/fix.py" --yes
```

确认点（必须问用户）：

- dry-run 已展示计划，是否执行 `--yes`？

### Step 4：复检与差异确认

执行 `check.py` 再次扫描，并输出：

- error 变化：`before -> after`
- warning 变化：`before -> after`
- 仍未解决项与人工处理建议

## 异常处理与回退

### 常见失败场景

- `check.py` 返回 `2`：先核对 `--dir` 路径，再确认 `--only` 名称是否存在
- `fix.py --yes` 执行失败：保留报错原文，停止批量修复，转人工处理
- 非 Git 环境重命名失败：提示手工重命名并重新运行检查

### 回退策略

- 若本轮修复引入新问题，优先通过版本控制回退本次改动
- 无版本控制时，提示用户按“文件级撤销”处理并重新 `check.py`

## 规则总表（单一事实源）

> 本表是全部规则的**唯一权威清单**：`README.md` 与 `rules/` 不重复罗列规则，只按需展开细则。新增/变更规则时，仅改本表与对应细则文件。

| ID | 级别 | 规则 | 自动修复 | 人工处理要点 |
| --- | --- | --- | --- | --- |
| E001 | error | `SKILL.md` 存在且大小写正确 | ✅ | — |
| E002 | error | frontmatter 为合法 YAML | ❌ | 语义不确定，手工修正后复检 |
| E003 | error | `name` 为 kebab-case 且 ≤ 64 字符 | ❌ | 改 name 影响 skill 标识，需同步目录/引用 |
| E004 | error | `description` 必填且 ≤ 1024 字符 | ❌ | 改写影响触发准确率，人工补触发词与场景 |
| E005 | error | 目录名 == `frontmatter.name` | ❌ | 改名破坏脚本和引用，人工评估后统一改名 |
| E006 | error | `README.md` 必须存在 | ✅ | — |
| S001 | error 🔴 | 禁止硬编码敏感信息（密钥/token/私钥） | ❌ | 涉及安全与溯源，立即替换并清理历史 |
| S002 | error 🔴 | 禁止暴露内网地址/域名 | ❌ | 改环境变量；公开域名白名单见 `rules/security-redline.md` |
| S003 | error 🔴 | 禁止硬编码数据库连接串 | ❌ | 封装为 CLI 或 `.env`（gitignored） |
| S004 | error 🔴 | 破坏性操作必须有安全防护声明 | ❌ | 补禁止声明 / 用户确认检查点 / 安全验证层 |
| S005 | error 🔴 | 远程访问 Harness 合规 | ❌ | 禁止扫描 SSH config；补 `.env.example` + 环境分级 |
| W001 | warning | `SKILL.md` ≤ 800 行 | ❌ | 拆分到 `references/` 等子目录按需加载 |
| W002 | warning | description 含使用场景关键词或长度 ≥100 字 | ❌ | 依赖业务语境，人工补充高频触发短语 |
| W003 | warning | `README.md` 含标准章节 | ✅ | — |
| W004 | warning | description 含「触发词：」字段（TRIGGERS） | ❌ | 人工添加触发词字段 |
| W005 | warning | description 含「明确指令：/xxx」字段（SLASH_CMD） | ❌ | 人工添加明确指令字段 |
| W006 | warning | 声明 `allowed-tools`（权限最小化） | ❌ | 人工补充权限声明 |
| W007 | warning | 涉及敏感数据时包含脱敏说明 | ❌ | 人工补充脱敏规则 |
| W008 | warning | 涉及远程访问时声明安全约束与操作级别 | ❌ | 人工补安全约束章节（引用 Harness 规则） |

🔴 = 公开发布（Friday Skill 广场）阻塞红线。

检测模式、修复策略与示例按需查阅：

| 细则文件 | 覆盖规则 |
| --- | --- |
| `rules/claude-code-spec.md` | E001-E005 官方规范与 frontmatter 写法 |
| `rules/conventions.md` | E006 / W001-W005 团队约定与拆分模板 |
| `rules/security-redline.md` | S001-S005 / W006-W008 安全红线与发布 Checklist |
| `rules/fix-playbook.md` | 自动修复策略与回退方案 |

## 输出质量要求

每次执行后输出必须包含：① 扫描范围与命令；② 总体统计（error/warning/可自动修复数）；③ 按 skill 分组的问题列表；④ 修复执行状态（dry-run 或 `--yes`）；⑤ 复检 before→after 差异与剩余人工项。

## 实测验证（用于持续优化）

用同目录 `test-prompts.json` 做行为回归：样例覆盖检查汇报、修复闭环、边界决策（含 harness 豁免判定）；逐条对照 `expected` 并记录失败原因，其中「未询问确认直接 --yes」或「自动修复越权」为高优先级失败。该样例集评估行为稳定性，不替代 `scripts/check.py` 的真实规则校验；规则或修复策略变更时须同步更新 `expected`。
