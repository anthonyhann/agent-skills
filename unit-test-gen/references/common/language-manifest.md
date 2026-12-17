# 语言包能力声明规范（manifest）

> 本文件是语言包能力声明的**唯一规范**：manifest 字段 schema、检测信号语义、`--level` 交集算法。SKILL.md 主流程只消费 manifest，不出现任何具体语言的判定逻辑；新语言接入**零改主流程**。

## 1. 语言包结构

每个语言包由三部分组成（`{lang}` 为语言目录名，与 `references/{lang}/`、`templates/{lang}/`、`scripts/{lang}/` 一致）：

```
references/{lang}/manifest.md   ← 能力声明（本规范约束的对象，必选）
references/{lang}/core.md       ← 语言通用机制规范（必选，始终加载）
references/{lang}/{level}.md    ← 各层级机制文件（可选，按 manifest level_files 声明）
templates/{lang}/               ← 占位符模板（可选）
scripts/{lang}/check-deps.sh    ← 依赖检查脚本（必选，由 scripts/check-deps.sh 委托）
```

## 2. manifest 字段 schema

```markdown
---
lang: {lang}                    # 语言目录名（与三件套目录一致）
display: {展示名}                # 面向用户的语言/框架名（如 "Go（1.25）"）
detect_dirs: [{目录}, ...]      # 目录信号：所列目录**全部存在**才命中
detect_files: [{文件}, ...]     # 文件信号：所列文件**任一存在**即命中
levels: [{level}, ...]          # 支持的测试层级，取值 ⊆ {unit, integration, api}
level_files:                    # 层级 → 附加机制文件（相对 references/{lang}/；core.md 始终加载不在此列）
  {level}: [{file}.md]
templates: templates/{lang}/    # 模板目录（无则省略）
scripts: scripts/{lang}/        # 脚本目录
runner: {默认运行命令}           # 知识包缺失时的语言默认命令（LLM 消费；依赖项目环境时可指向层级文件占位形态）
---
```

**字段约束**：

- `levels`：与知识包 `test_level` 枚举（unit | integration | api）对齐，禁止发明新层级
- `level_files`：键必须是 `levels` 的子集；某层无附加文件时省略该键或置空数组
- `detect_dirs` / `detect_files`：至少声明一种信号；两种信号语义见 §3

## 3. 语言检测信号语义

| 信号 | 命中条件 | 优先级 |
|------|---------|--------|
| `detect_dirs` | 所列目录**全部存在**（如 Yaf 特征 `application/` + `conf/`） | **先判** |
| `detect_files` | 所列文件**任一存在**（如 `go.mod`、`composer.json`） | 后判 |

- 同一 manifest 内：dirs 命中即该语言，不再看 files（如 PHP：Yaf 目录特征优先于 composer.json）
- 跨语言：按语言目录名排序逐个匹配（现有语言信号互斥，无冲突场景）
- 粘贴代码片段（无目录可探测）：按语法特征匹配语言包，无法判断时追问用户
- **全部未命中**：列出各 manifest 的 `display` 告知当前已接入语言，明确不支持，禁止降级猜测

## 4. `--level` 交集算法（主流程预检 3 消费）

```
目标层级集合（用户 --level 解析结果） ∩ 语言包 manifest levels
├── 全交集（或用户未指定，取 manifest levels 全集）→ 按该集合执行
├── 部分交集 → 按交集继续，场景报告显式标注被裁剪层级及原因（非静默降级）
└── 空集 → 停止，并输出标准提示（措辞确定化，供下游与回归用例断言）：
    停止：{lang} 语言包仅支持 {levels}，不支持 {请求层级}，请调整 --level 后重试
```

- 未指定 `--level` 时：目标层级集合 = manifest `levels` 全集
- 裁剪标注格式：`⚠️ {level} 层已按语言能力声明裁剪（{lang} 仅支持 {levels}）`
- **确定性参考实现**：`scripts/level-intersect.sh`（主流程预检 3 优先调用；输出措辞与本节逐字一致，代码片段场景传 `--manifest <路径>`；改本节措辞时同步改脚本输出）

## 5. 新语言接入 checklist

1. 新建 `references/{lang}/manifest.md`（按 §2 schema 填写，复制任一现有 manifest 改）
2. 新建 `references/{lang}/core.md`（语言通用机制：工具链、命名、Mock、运行命令）
3. 按 `levels` 新建对应层级机制文件（如 `{level}.md`），并登记进 `level_files`
4. 新建 `templates/{lang}/`（占位符模板，可选）与 `scripts/{lang}/check-deps.sh`（依赖检查）
5. 验证：`bash scripts/check-deps.sh <该语言项目目录>` 能自动发现并委托；`--level` 交集算法按 §4 生效

**接入后无需改动**：SKILL.md、scripts/check-deps.sh、README 文件索引（通用机制自动生效）。

## 6. 已接入语言包索引

| 语言包 | manifest | levels | 说明 |
|--------|----------|--------|------|
| Go | `references/golang/manifest.md` | unit | mockery + go test，Go 1.25 |
| PHP | `references/php/manifest.md` | unit, integration, api | PHPUnit（Yaf+QFramework / 通用） |
