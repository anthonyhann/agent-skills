# L3 项目测试知识库集成规范

> 本文件是 unit-test-gen 与项目知识库（knowledge-wiki `.knowledge/` 体系）集成的**唯一规范**：调用方式、知识包消费规则、统一拆录标准、降级路径。
>
> **核心原则：标准与规范是项目无关的，所有项目一套**——拆录标准（第 5 节）定义在此处（全局 skill，随 skill 版本统一升级）；文档 schema / test_kind 五分类 / 索引与聚合机制定义在 knowledge-wiki skill（同样是全局统一）。各项目的 `.knowledge/tests/` 只是该标准下的**项目实例**，不各自发明规范。

## 1. 项目测试知识包的形态

项目级测试知识存放在目标项目仓库的 `.knowledge/tests/` 目录（由 knowledge-wiki skill 治理），每篇文档 frontmatter 遵循统一 schema：

```yaml
type: test
test_kind: [env | rules | checklist | experience | data]  # 五分类
test_level: [unit | integration | api | all]              # 本 skill 第三层用 api（非 e2e）
scope: [global | <模块名>]
```

> **test_level 语义区分（重要）**：`api` = API HTTP 接口测试（本 skill 第三层，Controller 链路验证接口契约）；`e2e` = 端到端链路对账类测试（`e2e-tester`，request_id 链路追踪）。二者互不互换，本 skill 注入/录入一律用 `api`。

| test_kind | 承载内容 | 对应本 skill 消费点 |
|-----------|---------|-------------------|
| **env** | 运行环境与命令（容器、bootstrap、可直接复制的运行命令） | Step 6 运行验证的**唯一命令来源** |
| **rules** | 编写规范（命名、Mock 策略、数据约束、错误码约定） | Step 5 生成约束 |
| **checklist** | 生成检查清单（选层判定、必覆盖场景） | Step 3 场景分析 + Step 5 自检 |
| **experience** | 坑点经验（历史踩坑、阈值、特殊行为） | Step 2/3 分析时规避 |
| **data** | 测试数据与基础设施（构建器实体清单、Mock 能力清单、组件 API） | Step 4 基础设施检查 |

## 2. 注入方式（预检 2 执行）

进入生成流程前，按目标模块与层级执行知识包聚合：

```
/knowledge-wiki ask test "<目标模块名>" [--level unit|integration|api]
```

- 模块名不确定时用 `--level` + `global` 范围兜底：`ask test "<语言/框架关键词>" --level <层级>`
- 输出按 test_kind 五分组：**env 置顶** → rules → checklist → experience → data，每条带 `[来源: tests/{slug}]`

## 3. 知识包消费规则（后续步骤的数据源）

| 流程步骤 | 消费分组 | 规则 |
|---------|---------|------|
| Step 2 深度分析 | experience | 项目特殊行为（分表路由、租户注入、模式开关）作为分析必查项 |
| Step 3 场景分析 | checklist + experience | 项目本地化边际场景优先于通用 8 类示例 |
| Step 4 基础设施检查 | data | 构建器实体清单/Mock 能力清单判断是否需扩展；缺失文件清单以此为准 |
| Step 5 生成代码 | rules | 命名/断言/Mock/错误码约定**必须与知识包一致**（R9/R10/R13/R17 的取值来源） |
| Step 6 运行验证 | env | 运行命令**逐字取自 env 分组**，禁止自行拼接或臆造 |
| 交付报告 | env | stage2 报告中「运行测试」节直接引用 env 分组命令 |

## 4. 降级路径（知识包缺失时）

1. **项目无 `.knowledge/` 目录**：跳过预检 2，仅按 L2 语言规范（`references/{lang}/`，语言包经 manifest 发现）生成，交付报告标注：
   > ⚠️ 未注入项目测试知识（项目未初始化知识库）。生成基于语言通用规范，运行命令与业务约定需人工确认。建议：`/knowledge-wiki in <测试规范文档>` 录入后重新生成。
2. **`ask test` 返回 0 命中**：同上降级，但提示更精确的录入建议（按 test_kind 缺失分类提示）。
3. **知识包与源码冲突**：以源码实际行为为准，同时在交付报告中标注冲突项，建议用户 `health audit` 更新知识库。
4. **禁止脑补**：知识包缺失的数值（错误码、阈值、容器名），宁可留给占位符 + 待确认标注，不得编造（对齐 knowledge-wiki 核心不变量 C1）。

## 5. 统一拆录标准（跨项目，所有项目一套）

任何项目接入时遵循同一套标准。包含三部分：

### 5.1 职责边界（防内容越界，SSOT）

| 内容类型 | 归属 | 禁止 |
|---------|------|------|
| 语言级测试规范（各语言编写模式、Mock/断言用法、框架机制抽象） | **skill L2**（`references/{lang}/`，全局共享、随 skill 升级） | 禁止整段复制进项目库（多处维护会腐烂） |
| 三层测试模型、8 类边际场景定义 | **skill L2**（`references/common/`） | 同上 |
| 项目实例值（容器名、errno 约定、数据阈值、mock tag、实体清单、项目内测试组件 API 与文件路径、运行命令） | **项目 L3**（`.knowledge/tests/`） | 禁止写入其他项目的值 |

项目库文档应自包含项目实例；对通用机制的描述以「一句话概括 + 指向 skill L2」为准，不整段复述。

### 5.2 统一命名与粒度

- slug：`test-{level}-{主题}`，`{level}` = unit | integration | api（与 test_level 枚举一致）
- 推荐拆分粒度（每层最多 4 篇，避免巨型文档）：
  - `test-{level}-env`：运行环境与命令（test_kind: env）
  - `test-{level}-rules`：编写规范（test_kind: rules + checklist，含生成自检清单）
  - `test-{level}-pitfalls`：坑点经验（test_kind: experience）
  - `test-{level}-infra`：基础设施与数据清单（test_kind: data）
- 跨层通用知识（如三层选层判定）：不带 level，如 `test-three-layer-selection`

### 5.3 项目接入 checklist（新项目照做）

1. 项目根 `/knowledge-wiki init`（如未初始化）
2. 按 5.1 边界盘点：项目测试环境命令 → env；项目约定值 → rules；历史踩坑 → pitfalls；测试基础设施能力清单 → data
3. 按 5.2 粒度录入（`/knowledge-wiki in`，type=test），设置 `test_level` 与 `scope`
4. 录入后 `/knowledge-wiki health audit <slug>` 确认升级 active
5. 验证：`/unit-test-gen` 分析阶段能通过 `ask test` 命中并注入

参考实现：saas 项目 `.knowledge/tests/`（11 篇，unit/integration/api 三层全覆盖）。
