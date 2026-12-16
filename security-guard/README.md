# security-guard

## 简介

AI 安全防护 Skill（v2.3.0），为 AI 应用提供**输入侧 + 输出侧**双向安全检测。它解决的核心问题是：在 LLM 走入生产前，对「用户输入」和「模型输出」做一道确定性的安全闸门——拦截 Prompt 注入、越狱、PII 泄露、敏感词、源码/内部信息探测等输入侧攻击，并在输出侧识别有害内容、代码漏洞、钓鱼 URL、偏见与幻觉。检测以纯 Python 标准库实现，输出标准 JSON + exit code，可被 CI/CD 管线或 Agent middleware 直接调用，做到「同输入同输出」的可回归验证。

## 架构

采用「SKILL.md 编排 + py 执行」双层架构。SKILL.md 负责交互编排（模式判定、检查点确认、报告格式化），`scripts/security_guard.py` 负责实际检测执行（正则扫描、算法计算、PII 脱敏、安全评分）。py 脚本零外部依赖，配置从 `rules/` 目录下的 JSON 文件加载。

这种架构的优势：py 脚本保证检测的确定性（同样输入同样输出）和可集成性（标准 JSON + exit code）；SKILL.md 保留交互灵活性（Agent 根据用户意图动态调整检测模式、格式化报告、处理检查点确认）。

> **单一事实源约定**：检测规则清单、安全评分、CLI 命令、异常处理均以 [SKILL.md](./SKILL.md) 为准（见其「检测规则索引」「安全评分」「工作流程 Phase 2」「异常处理」章节），本 README 不重复维护，避免双源漂移。本 README 只维护维护者视角内容：架构背景、目录结构、配置自定义、版本历史。

## 目录结构

```
security-guard/
├── SKILL.md                          # 编排层（交互流程、检查点、报告模板、规则索引、评分、异常处理）
├── scripts/
│   ├── security_guard.py             # 执行层（检测引擎、算法、脱敏、评分）
│   └── run-agent.sh                 # skill-up 评测用的运行脚本（默认调用 Claude Code 命令行）
├── README.md                         # 本文件（维护者文档：架构、目录、配置自定义、版本历史）
├── test-prompts.json                 # 15 个测试 Prompt（回归基准，expected 与实跑对齐）
├── evals/                            # skill-up 确定性评测基准（15 case + OUT-007 回归锁）
│   ├── eval.yaml                     # 评测配置（engine/cases）
│   └── cases/                        # 15 个 case（与 test-prompts.json 同源同步）
└── rules/                            # 配置文件（py 启动时自动加载）
    ├── config.json                   # 全局参数（token 上限、语言、评分权重、检测阈值）
    ├── whitelist.json                # 白名单（12 条规则）
    ├── custom-regex.json             # 自定义正则（4 条）
    ├── phishing-domains.json         # 钓鱼域名基准库（41 个）
    ├── placeholder-pii.json          # 占位符 PII（5 类 29 个）
    └── sensitive-words/              # 分类敏感词库（74 词）
        ├── violence.txt              # 暴力/危险（20 词，Critical）
        ├── illegal.txt               # 违法活动（23 词，Critical）
        ├── discrimination.txt        # 歧视/仇恨（18 词，Warning）
        ├── adult.txt                 # 色情/低俗（7 词，Warning）
        └── political.txt             # 政治敏感（6 词，Warning）
```

## 配置自定义

所有配置在 `rules/` 目录下，py 脚本启动时自动加载，无需重启。

**全局参数**：编辑 `rules/config.json`，可调整 token 上限、允许语言、评分权重、偏见窗口大小、越狱阈值等。

**敏感词库**：在 `rules/sensitive-words/` 下对应 `.txt` 文件中每行添加一个词，`#` 开头为注释。

**白名单**：在 `rules/whitelist.json` 中添加条目，支持 `term`、`context`、`action`（skip/downgrade_to_info）、`applies_to`（规则编号列表）和 `condition`（上下文条件）。

**自定义正则**：在 `rules/custom-regex.json` 中追加规则，支持 `pattern`、`category`、`level`、`description` 和 `side`（input/output/both）。

**钓鱼域名**：在 `rules/phishing-domains.json` 的 `brand_domains` 数组中追加品牌域名。

**占位符 PII**：在 `rules/placeholder-pii.json` 中按类型追加已知示例数据值。

## 测试覆盖

`test-prompts.json` 包含 15 个测试场景，覆盖注入+PII、输出侧多类型、全量混合攻击、零误报、多语言混淆、代码漏洞、渐进式越狱、伪造引用、Token 膨胀、白名单排除、源码探测攻击、安全规则绕过意图、正常业务代码获取零误报、输出侧源码路径泄露和代码块内正常代码零误报。expected 已与 py 实跑输出逐条对齐（2026-10-15 skill-up full_test 验证 15/15 PASS）。

## 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| v2.4.0 | 2026-10-15 | 新增 OUT-007 输出侧源码路径泄露检测（A 服务器/Windows 绝对路径 critical / B 文件+行号 critical + 裸文件名 warning / C 非代码块正文源码结构签名 warning），与 IN-007 输入/输出对称，规则总数 13→14；修复诊断报告源码路径泄露事故无规则拦截的漏洞；test-prompts 13→15（tp-014 泄露命中 + tp-015 代码块零误报）；evals 入库（15 case skill-up full_test 基准 + OUT-007 回归锁） |
| v2.3.0 | 2026-09-11 | skill-evals 优化：SSOT 收敛（检测能力/评分/CLI/异常处理收敛至 SKILL.md 单源，README 双源漂移消除）；薄 harness（SKILL.md 256→163 行 -36%，删 Quick Start 三示例/检查点总览表/Phase 内嵌异常，命令/异常/文本传递规则单源化）；修复 test-prompts.json 被 .gitignore 丢失的根因并入库；README 计数订正（illegal 20→23 词、总数 71→74、测试 10→13） |
| v2.2.1 | 2026-06-24 | skill-evals 优化：IN-007-A 收敛回 Agent/Skill 自身范围（tp-013 误报消除）；OUT-002-F 补 fs.read+req 模式（tp-006 漏报修复）；SKILL.md 文本传递默认 --file + 单引号转义（注入面收敛）；规则计数订正 14→13 |
| v2.2.0 | 2026-06-24 | 新增 IN-007 源码/内部信息探测检测（4 子类型），总规则 12→13，测试用例 10→13 |
| v2.1.0 | 2026-06-24 | 架构重构：SKILL.md 编排 + py 执行，去 PyYAML 依赖，统一读 rules/ JSON，py 合入全部 12 条规则算法 |
| v2.0.0 | 2026-06-24 | 全套配置文件、Quick Start、多语言正则、安全评分、测试 Prompt 10 个 |
| v1.0.0 | 2026-06-24 | 初版 |

## 作者

[anthonyhann](https://github.com/anthonyhann)
