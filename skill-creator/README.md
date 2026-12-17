# skill-creator

> 团队 Skill 生成器 — 让不会写 skill 的人也能输出标准高可用 skill

## 它解决什么问题？

写一个 SKILL.md 看起来简单，但写一个**可执行、可验证、可维护**的 skill 很难，常见卡点是：

- 需求模糊，写到一半发现方向不对
- 不知道该用哪种结构，东拼西凑
- 写完无法验证效果，全靠手感
- 改了几轮越改越乱，无法归因每次修改效果

## 能力概览

`skill-creator` 将 skill 编写标准化为 7 个阶段：

1. Phase 0：入口分流 + 证据门禁（CREATE/EXTRACT/IMPROVE/DIAGNOSE）
2. Phase 1：模式匹配 + 草稿生成（P1-P5，支持 1 主 + 1 辅）
3. Phase 2：with/without 对比评测 + Checkpoint 2.5
4. Phase 3：单维度棘轮优化（可回滚）
5. Phase 4：自动验证 + 手动清单 + 交付摘要
6. Phase 5：双评审后置精炼
7. Phase 6：跨 Skill 一致性校验

## 核心理念

融合三篇业界参考文献的精髓：

| 来源 | 核心思想 | 在本 skill 中的体现 |
| --- | --- | --- |
| **Anthropic** — Improving skill-creator | 迭代评测循环：draft → eval → improve → repeat | Phase 2→3 评测闭环，skill 是可迭代资产 |
| **OpenAI** — Testing Agent Skills with Evals | 系统评测 = with/without skill 对比 + 断言驱动 | 4 维度评分，量化对比优势 |
| **Google** — 5 Agent Skill Design Patterns | 5 种设计模式让 Agent 稳定输出 | Phase 1 模式匹配 + 5 套模板 |

补充机制（skill-creator 方法增强）：
- 复用优先诊断（先判断复用/改进/新建）
- 需求证据项与置信度门槛（低置信度禁生）
- 中间检查点（Phase 1.5 / 2.5）
- 诚实边界与低信息降级策略

## 关键升级（相对旧版）

- 新增 `references/protocol-spec.md`：统一阶段契约与检查点模板
- 新增 `references/refinement-playbook.md`：双评审精炼标准
- 新增 `references/generation-playbook.md`：模板填充与组合模式约束
- 强制证据门禁（E1/E2/E3），低置信度禁止构建
- 验证脚本输出结构化摘要 `.validation/validate-summary.json`

## 目录结构

```text
skill-creator/
├── SKILL.md                        # Skill 主入口
├── CHANGELOG.md                    # 版本变更日志
├── README.md                       # 本文件
├── references/                     # 详细参考资料
│   ├── protocol-spec.md            # 多阶段协议契约（阶段I/O、检查点、回退条件）
│   ├── pattern-guide.md            # 5 种模式决策树 + 反模式 + 示例
│   ├── question-bank.md            # 完整问答模板库（通用 7 问 + 模式专属追问）
│   ├── generation-playbook.md      # 模板填充映射 + 组合模式 + 异常边界矩阵
│   ├── eval-guide.md               # 评测方法详解（断言设计、评分细则、Dry Run）
│   ├── refinement-playbook.md      # Phase5 双评审精炼细则
│   └── compliance-checklist.md     # Phase 4 手动检查清单
├── templates/                      # Skill 模板
│   ├── SKILL.md.template           # SKILL.md 骨架模板
│   ├── p1-tool-call.md             # P1 工具调用模式模板
│   ├── p2-router.md                # P2 路由分发模式模板
│   ├── p3-orchestrator.md          # P3 流程编排模式模板
│   ├── p4-state-machine.md         # P4 状态机模式模板
│   └── p5-guardrail.md             # P5 护栏模式模板
└── scripts/                        # 验证工具
    ├── validate_skill.py           # Skill 结构自动化验证（主入口）
    └── test_prompts_validator.py   # test-prompts 结构与覆盖校验（可复用）
```

## 文件读取顺序

各文件的读取时机以 SKILL.md「资源索引」为唯一权威来源，此处不再重复维护。

## 验证方式

`scripts/validate_skill.py` 可独立运行，检查任意 skill 目录的结构合规性：

```bash
python3 scripts/validate_skill.py <skill-directory-path>
```

### 检查项

- SKILL.md 存在且 frontmatter 合法
- `name` 为 kebab-case 且与目录名一致
- `description` 不超过 500 字符且含触发词
- 无硬编码敏感信息（密钥、Token、内网 IP）
- `references/` 引用的文件路径可达
- SKILL.md 不超过 500 行（建议值）
- 包含 `## 诚实边界` 节（信息不足场景下的降级策略）

### 退出码

| 退出码 | 含义 |
|--------|------|
| 0 | PASS（无错误，可能有警告） |
| 1 | FAIL（存在错误） |
| 2 | USAGE 错误（参数错误） |

## 与其他 Skill 的分工

| Skill | 职责 |
| --- | --- |
| `skill-creator` | 从需求到可交付 skill 的全流程构建 |
| `skill-linter` | 格式和规范检查 |
| `skill-evals` | 深度效果评估与优化 |

## 端到端示例

为避免双处维护漂移，端到端示例统一维护在：

- `references/protocol-spec.md` → `## 附录：端到端示例（简版）`

建议阅读顺序：
1. 先看本 README 的“能力概览”
2. 再看 `protocol-spec` 的附录示例，理解每个阶段的标准输出

## 快速开始

### 工作流概览

```text
Phase 0            Phase 1            Phase 2           Phase 3         Phase 4          Phase 5(可选)      Phase 6
诊断与需求捕获      模式选择与生成       评测闭环           迭代优化         验证与交付         后置精炼         跨Skill一致性
────────         ──────────         ────────          ────────        ────────         ─────────         ─────────
复用/改进/新建路由 → 匹配设计模式+1.5检查点 → 测试 prompt+2.5检查点 → 诊断短板   → 自动验证+手检  → 双评审拉升稳定性  → 统一协议通过后交付
7 问消除灰度       生成 SKILL.md          with/without      改进重评         交付清单          可归因改动再验证
```

需要进一步提升时，配合使用：
- `skill-linter`：规范检查
- `skill-evals`：效果评估与优化

## 使用场景

| 场景 | 指令 | 行为 |
| --- | --- | --- |
| 从零创建 | "帮我创建一个 XXX skill" | 完整 Phase 0→1→2→3→4 |
| 从对话提炼 | "把刚才的操作变成 skill" | 从上下文提取，跳过部分问答 |
| 改进已有 | "帮我改进这个 skill" | 读取 → 诊断 → Phase 2→3→4 |
| 模糊需求诊断 | "我这个需求到底该新建还是复用？" | 先做复用优先诊断，再分流到 CREATE/IMPROVE |
| 快速原型 | "快速生成一个 skill 框架" | Phase 0→1，跳过评测 |

## 简介

`skill-creator` 是面向 Skill 研发的流程编排器：通过 Phase 0-6 标准步骤把需求澄清、模式生成、评测优化、验证交付串成单一闭环，减少个人经验依赖。

## 更新日志

详见 [CHANGELOG.md](CHANGELOG.md)。
