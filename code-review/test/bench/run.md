# 评测执行说明（双版本对比）

种子缺陷基准：`repo/` 为独立 git 仓库（base 干净基线 + c1~c7 七个缺陷提交，共 12 个已知缺陷，标准答案见 `ground-truth.json`）。

> ⚠️ **`repo/` 不在版本控制内**（内嵌独立 git 仓库入库会退化为 submodule gitlink，克隆后目录为空）。新环境需按 `ground-truth.json` 的 `cases` 自行重建：`git init` 后先提交 base 干净基线，再依 c1~c7 顺序逐个提交种子缺陷，保证 `git log --oneline --reverse` 为 8 个提交。

> 公开版本不包含基准测试用的样例仓库 `repo/`（含 8 个提交的本地仓库）。下面的步骤需要自备一个有多次提交的样例仓库，或联系维护者获取。

## 准备

```bash
cd test/bench/repo && git log --oneline --reverse   # 确认 8 个提交（base + c1~c7）
```

## 新版流程（v2.0，OCR 混合驱动）

对每个 case（`git log --reverse` 依序取第 2~8 个提交）：

```bash
cd test/bench/repo
git checkout <case_commit>          # 或工作区模式：git checkout base && git checkout <case_commit> -- .

# 阶段一+二（模式 B delegate，无 LLM 配置时）：
ocr delegate preview --format json -c <case_commit>
ocr delegate rule --format json --rule ../../../rule.json <preview 输出的可审文件>

# 阶段三：Agent 按规则组逐文件审查（读 diff + 规则），输出问题清单
```

若已配置 ocr LLM（`ocr llm test` 通过），直接模式 A：

```bash
ocr review --rule ../../../rule.json -c <case_commit> --format json --output /tmp/result.json
```

## 旧版流程（v1.7.0 基线）

```bash
cd <skills 仓库根>
git stash && git checkout code-review-v1.7.0 -- code-review   # 或独立 worktree
# 按 v1.7 SKILL.md 流程执行：加载语言矩阵规则（legacy-rules 前身 rules/）+ 场景 checklist，逐文件审查
```

评测完恢复：`git checkout HEAD -- code-review && git stash pop`。

## 指标计算

- **precision** = 匹配的 expected 发现数 / 报告的总问题数（报告了 ground-truth 之外的缺陷计 FP）
- **recall** = 匹配的 expected 发现数 / 12
- **F1** = 2PR/(P+R)
- **耗时**：单 case 端到端 wall time（含规则加载/命令执行/审查），取 7 case 平均
- **token 估算**：单次审查加载的上下文字符数 / 4（规则文件 + diff + 读取的代码文件），取平均
- 匹配规则：path 一致 + any_keywords 任一命中（见 ground-truth.json `matching_rule`）

## 验收线（v2.0 相对 v1.7.0）

| 指标 | 要求 |
|------|------|
| precision / recall / F1 | 均不低于旧版（±5% 视为持平） |
| 平均耗时 | < 旧版 1/2 |
| 平均 token | < 旧版 1/3 |

不达标时：迭代 `rules/*.md`（补漏报的规则模式、修误报的触发条件）→ `node scripts/build-rules.mjs` → 重测。

## 四种模式覆盖

- 单 commit：`ocr review -c <sha>`（默认，7 个 case 均可）
- 分支范围：`git checkout -b bench/all <c7> && ocr review --from main --to bench/all`（一次性审全部 12 缺陷）
- 工作区：`git checkout base && git checkout <c7> -- . && ocr review`
- 全量扫描：`ocr scan --path internal/logic`（无 git 历史场景）
