# Claude Code Skill 官方规范

Claude Code（以及兼容 Catpaw）对 skill 有如下硬性约定。违反任一条即可能导致 skill 无法被自动加载、描述无法被 Agent 识别，或触发器失效。

## 1. 目录与文件命名

- 每个 skill 必须独占一个目录，不允许多个 skill 共享目录。
- 目录名即 skill 的"对外 ID"，Agent 通过目录名定位 skill。
- 目录名必须与 frontmatter 中的 `name` 字段**完全一致**。不一致时 Agent 可能无法索引或索引到错误位置。
- 目录名规范：kebab-case，仅允许小写字母、数字、连字符 `-`；必须以字母开头；正则：`^[a-z][a-z0-9-]*$`；长度 ≤ 64。

## 2. SKILL.md 入口文件

- 必须存在 `SKILL.md`（大写），位于 skill 目录根级。
- 不接受 `skill.md`、`Skill.md`、`SKILL.MD` 等其他大小写形式。
- `SKILL.md` 必须以 YAML frontmatter 开头，使用 `---` 三短横分隔符包裹。

最小示例：

```markdown
---
name: my-skill
description: 一段描述 skill 用途、适用场景、触发条件的文字。
---

# My Skill

...
```

## 3. frontmatter 必需字段

| 字段 | 必需 | 长度限制 | 说明 |
| --- | --- | --- | --- |
| `name` | 是 | ≤ 64 | kebab-case，= 目录名 |
| `description` | 是 | ≤ 1024 | 说明 skill 的用途、使用场景、触发条件；Agent 据此决定是否加载此 skill |

可选字段（Claude Code 不强制，团队可自定义）：`version`、`tags`、`languages`、`author` 等。

`description` 写法建议：

- 第一句话说明 skill 能做什么。
- 补充"何时使用（Use when / 当用户...）"信息。
- 包含触发词（TRIGGERS）：逗号分隔的关键词，覆盖口语表达、中英文、缩写、系统名词、命令斜杠。格式：`触发词：关键词1、关键词2、/xxx-cmd`。
- 包含明确指令（SLASH_CMD）：斜杠命令格式，说明直接触发时的行为。格式：`明确指令：/xxx-cmd（直接触发本 skill，立即进入 xxx 流程）`。
- 包含 Do NOT use for：说明不该触发的场景。格式：`Do NOT use for 场景1、场景2`。
- 字数建议 ≥ 100 字，避免过短导致 Agent 识别失败。

## 4. YAML 语法约束

- 使用 `key: value` 单行格式最安全。
- 值含冒号 `:` 或换行时，用单/双引号包裹：`description: "支持 a:b 这种内容"`。
- 避免使用复杂 YAML 特性（锚点、合并、多行字符串等），本 linter 的 frontmatter 解析器仅支持单行 key-value。

## 5. 常见违规示例

```markdown
---
Name: My-Skill              # 错：大小写错误、非 kebab-case
description:                # 错：description 为空
---
```

```
my_skill/                   # 错：下划线
├── skill.md                # 错：小写
```

```markdown
---
name: foo
description: 略              # 错：描述过短，缺少触发词和明确指令
---
```

## 6. 参考资料

- Claude Code 官方 skill 文档（search: `Claude Code skills SKILL.md frontmatter`）
- 仓库内示例：`skill-evals/SKILL.md`
