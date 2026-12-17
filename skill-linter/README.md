# skill-linter

团队 Claude Code Skill 规范检查与自动修复工具。

## 简介

`skill-linter` 是一个 skill "门卫"，扫描 `skills/` 仓库下所有同级 skill 目录，按 Claude Code 官方规范 + 团队团队扩展约定输出检查报告，并对低风险问题支持一键自动修复。

设计目标：

- 统一仓库内 skill 的文件命名、frontmatter 格式
- 控制 `SKILL.md` 单文件大小，避免挤占 Agent 上下文 token
- 阻断硬编码敏感信息被同步到外部
- 保证每个 skill 都有给人读的 `README.md`

## 使用场景

- 新增 skill 前后的自检
- 仓库巡检，批量发现历史问题
- CI/预提交钩子
- Agent 通过 `/skill-check` `/skill-fix` 指令触发

## 快速开始

```bash
cd /path/to/skills

python3 skill-linter/scripts/check.py

python3 skill-linter/scripts/check.py --json

python3 skill-linter/scripts/check.py --only sql-gen

python3 skill-linter/scripts/fix.py

python3 skill-linter/scripts/fix.py --yes
```

## 规则总览

全部 19 条规则（E/S/W 级别、自动修复边界、人工处理要点）以 [SKILL.md](SKILL.md) 的「规则总表」为**唯一权威清单**，本文件不重复维护，避免多处漂移。

细则按主题拆分：[rules/claude-code-spec.md](rules/claude-code-spec.md)（官方规范）、[rules/conventions.md](rules/conventions.md)（团队约定）、[rules/security-redline.md](rules/security-redline.md)（安全红线单一事实源）、[rules/fix-playbook.md](rules/fix-playbook.md)（修复手册）。

## 退出码约定

退出码语义（0/1/2）以 [SKILL.md](SKILL.md) 「标准流程 Step 1」为唯一权威定义，本文件不重复维护。

## CI 集成示例

```yaml
- name: Skill Lint
  run: python3 skills/skill-linter/scripts/check.py
```

或输出 JSON 供后续解析：

```yaml
- name: Skill Lint (JSON)
  run: python3 skills/skill-linter/scripts/check.py --json > skill-lint.json
```

## 目录结构

```
skill-linter/
├── SKILL.md              # Agent 指令入口
├── README.md             # 本文件
├── scripts/
│   ├── check.py          # 扫描并输出报告
│   └── fix.py            # 自动修复低风险项
└── rules/
    ├── claude-code-spec.md   # Claude Code 官方规范
    ├── conventions.md    # 团队扩展约定
    ├── security-redline.md   # 安全红线（S001-S005/W006-W008）单一事实源
    └── fix-playbook.md       # 自动修复手册
```

## 实现说明

- 纯标准库 Python 3，无第三方依赖
- frontmatter 解析器手写，支持常见 `key: value` 单行格式，不依赖 `pyyaml`
- 敏感信息扫描限定 `.md/.py/.sh/.yaml/.json/.toml/.env/.go/.php/.js/.ts/.vue` 等扩展名，单文件 ≤ 512KB
- 输出终端颜色，`NO_COLOR=1` 或非 TTY 环境下自动降级为纯文本

## 扩展与贡献

如需新增规则：

1. 在 `scripts/check.py` 的 `check_skill()` 中添加检查逻辑，给出新的 `E0xx` / `W0xx` / `S0xx` 编号
2. 在 [SKILL.md](SKILL.md) 的「规则总表」追加一行（规则清单唯一维护处，勿在 README/rules 重复罗列）
3. 在对应细则文件补充说明：官方/结构类 → `rules/claude-code-spec.md` 或 `rules/conventions.md`；安全类 → `rules/security-redline.md`
4. 若可自动修复，在 `scripts/fix.py` 中新增 `fix_xxx()` 函数并加入 `main()` 的分发表，并在 `rules/fix-playbook.md` 补充策略与回退

## 相关文件

- [SKILL.md](SKILL.md)：Agent 指令入口
