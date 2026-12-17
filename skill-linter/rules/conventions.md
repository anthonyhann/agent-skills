# 团队团队 Skill 扩展约定

在 Claude Code 官方规范之上，团队团队对本仓库内的 skill 附加以下扩展约定，用以保证可维护性、降低 Agent 上下文消耗、杜绝敏感信息泄露。

## 1. 必须随附 README.md

- 每个 skill 目录下必须存在 `README.md`（人读文档），与 `SKILL.md`（Agent 指令）职责分离。
- `SKILL.md` 面向 Agent，以指令/流程为主；`README.md` 面向工程师，以定位、安装、运行、贡献为主。
- `README.md` 推荐章节：
  - 一级标题（`# <skill-name>`）
  - **简介 / 概述 / 定位**：说明 skill 要解决什么问题
  - **使用场景 / 用法 / Usage**：典型触发词、适用/不适用的场景
  - **快速开始 / 快速上手 / Quick Start**：最短路径跑起来

linter 会对上述三类章节做启发式检查（关键词匹配不区分大小写），缺失时给出 `W003` warning。

## 2. SKILL.md 单文件大小约束与拆分模板

- `SKILL.md` 是每次 Agent 启动 skill 时强制加载到上下文的内容，行数膨胀会显著挤占 token 预算。
- 建议值：**≤ 500 行**（推荐目标，日常应优先满足）。
- 强制上限：**800 行**。超过触发 `W001` warning。
- 超出建议处理方式（按推荐度排序）：
  1. 将"参考资料/示例/模板/清单"拆到 `references/`、`examples/`、`checklists/` 子目录，在 `SKILL.md` 里用相对链接引用，Agent 按需读取。
  2. 将脚本从 `SKILL.md` 代码块里挪到 `scripts/` 目录，只保留调用说明。
  3. 将规则细则拆到 `rules/` 子目录。
- 参考本 skill 自身结构：`SKILL.md` 做薄索引，细则放 `rules/`，脚本放 `scripts/`。

### 2.1 标准拆分模板（可直接套用）

当 `SKILL.md > 500` 行时，按以下模板拆分：

```
<skill-name>/
├── SKILL.md                 # 薄索引：场景、触发词、流程、边界、引用（建议 100~500 行）
├── README.md                # 人读文档
├── references/
│   ├── 01-workflow.md       # 详细流程与分支
│   ├── 02-cases.md          # 典型案例与排查样例
│   └── 03-commands.md       # 命令模板与参数说明
├── rules/
│   ├── policy.md            # 规则主文档
│   └── checklists.md        # 检查清单
├── scripts/
│   └── *.py/*.sh            # 可执行脚本
└── examples/
    └── *.md                 # 输入输出示例
```

`SKILL.md` 仅保留以下内容：

1. 使用场景与触发词
2. 工作边界（能做/不能做）
3. 标准流程（5~8 步）
4. 输出格式要求
5. 对 `references/` `rules/` `scripts/` 的导航链接

## 3. 目录名 == frontmatter.name

- 现网已知违例：`mysql-table-creator-skill/` 目录 + `name: mysql-table-from-desc` 不一致。

## 4. description 必须包含触发信息

- `description` 决定 Agent 何时选择该 skill，仅写"XX 工具"不够。写法规范（触发词 / 明确指令 / NOT for 的标准格式）统一维护在 [claude-code-spec.md](claude-code-spec.md) 第 3 节，本文件不重复。
- linter 启发式：
  - `W002`：长度 ≥ 100 或**包含**任一关键词（`当用户 / 使用场景 / 触发词 / 适用于 / use when / when the user / trigger / 触发条件`）即通过
  - `W004`：description 包含"触发词"字样即通过
  - `W005`：description 包含"明确指令：/xxx"格式即通过

## 5. 与 sync-skills.sh 协作

## 6. 公开发布安全红线

安全红线（S001-S005 / W006-W008）的检测模式、白名单、修复方式与发布 Checklist 统一维护在 [security-redline.md](security-redline.md)（单一事实源），本文件不重复。规则清单见 [SKILL.md](../SKILL.md) 的「规则总表」。
