# 自动修复手册

`scripts/fix.py` 的修复白名单严格限定在低风险项 **E001 / E006 / W003**。完整规则清单与自动修复边界以 [SKILL.md](../SKILL.md) 的「规则总表」为唯一权威来源，本文件不重复罗列，仅说明每项修复的详细策略、回退方案与失败处理。

## E001: 文件名大小写修复

默认流程：

1. 检测到同目录下存在 `skill.md` 且不存在 `SKILL.md`。
2. 若目录属于 git 仓库，优先 `git -C <dir> mv skill.md SKILL.md`，保留 git 历史和 rename 检测。
3. 若非 git 仓库或 `git mv` 失败，退回两步文件系统 rename：`skill.md` → `.__skill_md_tmp_<pid>` → `SKILL.md`，规避 macOS HFS+ 大小写不敏感文件系统上的 no-op 行为。
4. 任一步骤失败时恢复原文件，stdout 输出错误。

回退：手工 `git mv SKILL.md skill.md`（不推荐）。

## E006: README 骨架生成

触发：skill 目录下缺少 `README.md`。

生成模板：

```markdown
# <name>

## 简介

<description>  # 从 SKILL.md frontmatter.description 自动填充，缺失时留 TODO

## 使用场景

<!-- TODO: 描述典型使用场景、触发词、适用范围 -->

## 快速开始

<!-- TODO: 补充安装、运行、示例用法 -->

## 相关文件

- [SKILL.md](SKILL.md): Agent 指令入口
```

注意：

- 仅在 `README.md` 不存在时生成，已存在则跳过（避免覆盖人工内容）。
- 生成后依然保留所有 TODO 标记，提示工程师补全。

## W003: README 章节补全

触发：`README.md` 存在但缺少以下之一或多项：

- 一级标题（`^# \S` 正则匹配）
- 简介/概述/定位章节（关键词：简介 / 概述 / 定位 / overview / introduction）
- 使用场景/用法章节（关键词：使用场景 / 场景 / 用途 / usage / when to use）
- 快速开始/用法章节（关键词：快速开始 / 快速上手 / 用法 / getting started / quick start / quickstart）

修复策略：

- 缺一级标题 → 在文件开头插入 `# <dir_name>\n\n`
- 缺其他章节 → 在文件末尾追加对应的 `## <章节名>\n\n<!-- TODO: ... -->`
- 保留原有内容，不做替换。
