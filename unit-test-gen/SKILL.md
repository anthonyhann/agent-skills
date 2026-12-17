---
name: unit-test-gen
description: "分析项目代码，识别全部业务场景和 8 类边际场景，生成可直接运行的三层测试文件（单元/集成/API HTTP）：先输出场景分析报告（人工确认），再生成并运行验证。支持 --level unit|integration|api（逗号多选）按需裁剪测试层级，未指定默认语言包 manifest 声明的全部层级；语言能力由语言包 manifest 自声明，主流程语言无关，已接入 Go（unit）与 PHP/Yaf（三层）。项目约定从 .knowledge/tests/ 知识包注入。触发词：生成单元测试、写测试、补测试、unit test、集成测试、API测试、接口测试、测试覆盖率低。明确指令：/unit-test-gen（完整分析+生成流程）"
triggers: 生成单元测试、写单元测试、帮我加测试、测试覆盖不够、补测试、分析测试场景、generate unit test、write test、add test coverage、unit test、测试覆盖率低、帮我测一下、这段代码需要测试、生成集成测试、写集成测试、integration test、写API测试、API test、接口测试、写接口测试、帮我写测试、test-gen、unit-test-gen、unit-test-gen、test-gen、单元测试生成
slash-cmd: /unit-test-gen [文件路径|目录|项目根目录] [--level unit|integration|api(,…)] — 触发完整分析+生成流程（--level 可逗号多选指定层级，无指定默认语言支持的全部层级）；/test-improve [文件路径] — 触发局部补充模式
not: "端到端测试/e2e（不属于本 skill；请求链路对账用 e2e-tester）、只解释代码逻辑（直接提问）、性能压测/QPS测试（用 go test -bench 或专用工具）、查看覆盖率报告（Go: go tool cover -html；PHP: phpunit --coverage-html）、仅微调已有测试断言值（不新增场景，直接用 /test-improve 入口 B，不触发完整流程）、TDD 红绿循环/测试先行/先写失败测试再实现（用 tdd）"
allowed-tools: Read（读取源码/辅助材料/知识库文档/语言包 manifest）, Write（生成测试文件、基础设施文件）, Edit（追加/修改已有测试文件）, Bash（运行语言包声明的测试命令与工具链，如 go test/mockery/phpunit/docker exec）
---

# unit-test-gen — 三层测试生成（薄 harness）

> 本文件是流程唯一指令源（SSOT）：语言包发现机制、Step 骨架、占位符规则——**主流程语言无关**。语言检测信号与层级能力由各语言包 `references/{lang}/manifest.md` 自声明（规范见 `references/common/language-manifest.md`），语言机制文件按 manifest 按需加载，项目约定经知识包注入（预检 2），均不在此重复。

## 三层测试体系

| 层 | 定义 | 机制文件 |
|----|------|------|
| 第一层 单元测试 | 纯逻辑方法，Mock 全部外部调用 | 各语言包 manifest `level_files` 路由 |
| 第二层 集成测试 | SQL 初始化数据 → 枚举场景 → 完整 Service/Model 链路，仅 Mock 第三方 API | 同上 |
| 第三层 API HTTP 测试 | HTTP 请求走完整 Controller 链路（init → initAccount → checkLogin → Action → result，链路机制见语言包 `api.md`） | 同上 |

---

## 入口预检（所有入口执行前必走）

**预检 1：自我定位（防兄弟 skill 错位加载）**

被 "test-gen / unit-test-gen / test-gen / 单元测试生成" 引用时，确认加载 **本 skill**（slash-cmd=/unit-test-gen）。三层测试（含 API 业务链路、分支逻辑、入参校验）与存量代码补测均由本 skill 承担——不是 `tdd`（TDD 红绿循环：先写失败测试再写实现，输入是 AC/PRD/契约而非源码），也不是 `e2e-tester`（request_id 链路对账，不验证业务返回值），也不是 `api-tester-debug`。解析不到本 skill 时**追问用户确认**，禁止自动回退。

**预检 2：项目测试知识包注入（L3，强烈推荐）**

按 `references/common/knowledge-integration.md` 执行（知识包形态、消费规则、降级路径的唯一规范）：`/knowledge-wiki ask test "<目标模块名>" [--level <层级>]` 取得项目测试知识包；指定了 `--level` 时仅按所选层级聚合（省 token）。后续 Step 2-6 以知识包为项目级数据源；缺失/冲突处理见该文件 §4（**禁止脑补数值**）。

**预检 3：层级参数解析（--level，入口 A 专用）**

用户指令含 `--level <值>` 时解析（无则走默认规则）：

1. 合法枚举 `unit` | `integration` | `api`（与知识包 `test_level` 枚举一致，逗号分隔、忽略大小写与前后空格）；非法值（如 `e2e`、`l2`）→ **停止，追问**：说明合法枚举并请用户重新指定，禁止猜测映射（`e2e` 属 e2e-tester，不是本 skill 第三层）
2. 与语言包 manifest `levels` 做交集校验（算法与标准措辞唯一定义：`references/common/language-manifest.md` §4）：**优先运行** `bash scripts/level-intersect.sh <目标目录> <层级列表>`（§4 的确定性实现；代码片段场景用 `--manifest <路径>`，脚本不可用时按 §4 手工执行）并**逐字转述脚本输出的标准提示/裁剪标注**——**空集** → 停止（禁止静默降级），标准提示逐字：`停止：{lang} 语言包仅支持 {levels}，不支持 {请求层级}，请调整 --level 后重试`；**部分交集** → 按交集继续
3. 结果记为「目标层级集合」，贯穿 Step 3-6 按此过滤

**默认规则（未指定 --level）**：目标层级集合 = manifest `levels` 全集；Step 3 场景报告逐层标注适用性（如 Controller 无单元层意义、纯工具类无 API 层意义），用户在既有确认点裁剪，不生成无意义层产物

**预检 4：目标有效性检查**

有明确目标（文件路径/目录/代码片段）→ 继续；无 → **停止，追问**：请提供目标（单文件 `service/order.go` / `application/models/Delivery.php`；目录 `internal/payment/`；整个项目 `.`）。

**预检 5：语言包发现与加载**（信号语义与字段规范唯一定义：`references/common/language-manifest.md` §3；各语言信号与能力以其 manifest 为唯一权威源）

1. 匹配：按各语言 manifest 检测信号匹配（代码片段按语法特征）；**全部未命中** → 列出已接入语言清单（§6 索引）并明确不支持，不降级猜测
2. 加载：命中语言 `manifest.md`（能力声明）→ `core.md`（语言通用机制）→ 按「目标层级集合」加载 `level_files` 声明的层级文件
3. 运行 `bash scripts/check-deps.sh <目标目录>`（自动发现语言并委托 `scripts/{lang}/check-deps.sh`；环境参数见语言脚本头注释）

**预检 6：测试层级判断**：优先级 `--level` 显式指定 > 用户关键词 > 自动判断（关键词映射与自动判断规则见对应语言包 `core.md` 层级路由节）。

**预检 7：意图分流**：改进/完善/补充/修改 + 已有测试 → 入口 B（局部补充）；生成/新增/加/写/帮我测 + 测试 → 入口 A（完整流程）。

---

## 入口 A：完整生成流程（/unit-test-gen）

> 新增测试、覆盖率不足、分析测试场景。执行 Step 1-6。

```
Step1 源码+辅助材料 → Step2 代码分析 → Step3 场景清单 → [用户确认]
  → Step4 基础设施检查 → Step5 测试代码 → Step6 运行验证
```

## 入口 B：局部补充模式（/test-improve）

> "改进已有测试 / 补充缺失用例 / 完善测试"，不走完整流程。

```
已有测试文件 → 提取已覆盖场景 → 重新分析源码（Step 2）→ 对照 8 类边际场景找缺口
  → [用户确认缺口摘要] → 追加缺口用例到已有文件末尾 → 运行验证
```

## Step 1：定位源码与辅助材料

1. 定位项目类型与目标范围内源文件（排除测试文件）
2. 尝试读取辅助材料（任一不存在则降级不中止）：PRD/需求文档、接口文档、DB Schema、已有测试文件（风格参考）、项目知识包（预检 2 已注入）
3. 粘贴代码片段 → 直接进入 Step 2
- 输出：源码文件列表 + 可用辅助材料清单 + 测试层级建议

## Step 2：深度代码分析

逐文件提取：函数签名（参数/返回/error）；全部分支（if/else、switch、循环）；调用链追踪（递归到第三方库/API 边界，**每 5 层暂停展示调用树询问是否继续**）；DB 读写操作与涉及表；队列调用；认证/会话依赖；语言专项要点（见语言包 `core.md` 及 manifest `level_files` 指向的层级文件，项目特殊行为以知识包 experience 分组为准）。

## Step 3：业务场景与边际场景分析

- 按 `references/common/edge-case-types.md` 8 类边际场景**全部强制覆盖**（8 类标准类目名逐字使用：**A 空值/零值、B 越界/超限、C 并发安全、D 权限/越权、E 外部依赖失败、F 数据一致性、G 性能边界、H 业务规则边界**；每类至少 1 条用例；不适用的类别按护栏 R1 N/A 豁免标注「<类别原名>：N/A——理由」，保留类别原名不计违规；知识包 checklist/experience 分组的本地化实例优先）；仅对「目标层级集合」内的层级展开场景分析
- 集成/API 层额外输出：数据构建步骤、Mock 拦截点、预期错误码（**取自知识包**）、认证场景划分；未选层级仅一句话标注「已按 --level 跳过」及后续如需补测的入口
- 输出格式：`templates/common/stage1-report.md`，含各层适用性标注（默认全层模式）或层级裁剪说明（--level 模式）

## Step 4：测试基础设施检查（仅集成/API；单元测试跳过）

- 目标层级集合不含 integration/api 时本步整体跳过
- 文件存在性与能力清单**以知识包 data 分组为准**（构建器实体清单、Mock 能力清单）；知识包缺失时按语言包对应层级机制文件（manifest `level_files` 指向）检查：缺文件 → 参考该文件生成基础设施，缺能力 → 按该文件扩展模式生成扩展代码

## Step 5：生成测试代码文件

- 只为「目标层级集合」内的层级生成测试文件（语言机制文件也只加载对应层：如 `--level unit` 只读 `php/unit.md`）
- 代码模式与规范：**只看对应语言文件**（语言包 `core.md` + manifest `level_files` 声明的所选层级文件）；占位符模板按语言取 `templates/{lang}/`（manifest `templates` 字段），报告模板取 `templates/common/`
- 业务数值（错误码、mock tag、数据阈值等）从知识包取值填占位符；知识包缺失 → 保留占位符 + 「需人工确认」标注
- 命名：按语言包 core.md 命名规范
- 展示将生成的文件列表（路径 + 用例数 + 覆盖场景摘要），等用户确认后写入

## Step 6：运行验证

- 只运行「目标层级集合」内已生成的测试（知识包 env 分组按层级取对应命令）
- 运行命令**逐字取自知识包 env 分组，禁止自行拼接/臆造**（消费规则见 `knowledge-integration.md` §3）；知识包缺失时按语言包 manifest `runner` 字段的默认命令，并标注需人工确认
- 通过 → 交付报告（`templates/common/stage2-report.md`）；失败 → 诊断修复最多 3 轮（编译/语法 → 修导入类型；DB 连接 → 查配置；依赖缺失 → 扩展构建器/Mock；断言失败 → 调整预期或数据）
- 运行环境不可用（如容器未启动）→ 降级：提示启动方式；无法启动 → 标记"已生成未验证"并在报告注明

---

## 占位符填充规则

| 占位符组 | 来源 | 示例 |
|--------|------|------|
| `{Module}` `{ClassName}` `{Method}` `{method}` `{TestName}` `{ServiceClass}` `{serviceMethod}` `{controller}` `{action}` | 源码推导 | `Service/Delivery/` → `Delivery`；`doSend()` → `DoSend`/`doSend`；`quickSendAction` → `quickSend` |
| `{success_errno}` `{unauthorized_errno}` `{param_error_errno}` | **L3 知识包 env/rules** | 知识包约定错误码 |
| `{mock_tag}` 及数据阈值类 | **L3 知识包 experience/data** | 项目 mock tag、ID 阈值 |
| `{runner}` `{bootstrap_path}` 及容器/路径类 | **L3 知识包 env** | 知识包运行命令组件 |
| `{author}` | `git config user.name`，默认 `AI 助手` | — |

## 操作级别与安全约束（W008）

| 级别 | 本 skill 实际操作 | 确认机制 |
|------|-----------------|----------|
| L1 只读 | 读源码/辅助材料/知识包、代码分析、调用链追踪 | 直接执行 |
| L2 本地写入 | 生成测试文件与基础设施（Write/Edit）、运行语言包声明的测试命令与工具链（如 go test / mockery / phpunit / docker exec，仅测试容器内执行测试） | Step 3 报告确认 + Step 5 写入前确认（既有检查点） |
| L3 危险 | 无 | 不执行 DELETE/DROP/TRUNCATE 等破坏性 SQL、不重启服务、不访问生产环境 |

- 测试涉及的 DB 读写仅发生在项目测试环境，范围由知识包 env 分组的运行命令界定；禁止对生产库执行任何操作
- `docker exec` 仅用于在已启动的测试容器内运行测试命令（如 phpunit），不修改容器配置与镜像

## 护栏与异常

- 护栏规则集（R1-R18，含优先级与违规处理）：`references/common/guardrail-rules.md`
- 异常处理（各 Step 正文已含处理细节的，此处仅指路）：

| 步骤 | 失败场景 | 处理 |
|------|---------|------|
| 预检 2 | 知识包缺失 / 与源码冲突 | `knowledge-integration.md` §4（降级 L2 生成 / 以源码为准+标注冲突） |
| Step 1 | 路径不存在 / 辅助材料缺失 | 提示确认路径 / 降级继续 |
| Step 2 | 代码语法错误 | 报告文件和行号 |
| Step 3 | 某类边际场景无法识别 | 展示风险提示 + 手动测试方案 |
| Step 4 | 基础设施缺失 / 能力不足 | 按 Step 4 语言规范扩展 |
| Step 5/6 | 编译/运行失败 | Step 6 诊断修复（≤3 轮） |
| Step 6 | 运行环境不可用 | 降级"已生成未验证"（manifest `runner` 为本地命令的语言不受影响，可直接运行） |
| 全局 | 工具链自动安装失败 | 按语言包 core.md 工具链节手动处理（含 mock 手写 fallback 模板指引） |

## 诚实边界

- 并发竞争（C 类）和性能边界（G 类）无法仅靠静态测试保证，必须附手动测试方案
- 调用链追踪到第三方库时停止，第三方库内部逻辑不分析
- 生成代码基于静态分析，复杂动态逻辑（反射、运行时类型断言）可能遗漏
- 集成/API 测试依赖项目运行环境（如 Docker），环境不可用时无法运行验证
- 覆盖率 ≥80% 是行覆盖率目标，不等于业务逻辑 100% 正确
- 知识包未注入时，项目级约定（错误码/阈值/命令）基于语言规范生成，需人工确认
