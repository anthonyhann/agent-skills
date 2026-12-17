---
name: go-frame
description: "go-zero 工程脚手架：契约确认后用 goctl 生成并增量实现 REST/RPC/Model，支持 entity、JWT、Redis、限流、有界并发、输入校验及团队命名规范。触发词：团队Go脚手架、新建API服务、新建RPC服务、goctl生成Model、修改go-zero接口、Go命名规范、命名检查、go-frame。明确指令：/go-frame（别名 /mgf）。使用场景：新建或维护 go-zero 工程，按团队规范生成代码并验证。NOT for：纯框架知识问答（zero-skills）、PRD撰写、线上问题排查或数据库写操作。"
license: MIT
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
---

# go-zero 工程脚手架

> 薄 Harness：本文件是规则与流程的唯一规范源；模板提供实现示例，脚本落实确定性护栏。只加载当前路由所需资源，不一次读取全部模板。骨架生成不等于业务完成。

## 范围与证据

- 先识别目标项目、服务类型、module、契约文件、输出目录及任务模式（方案/生成/实现/验证）；缺信息只追问阻断项。
- **证据优先级**：用户确认的接口文档/契约 → 目标项目实际代码与锁定依赖 → 本文件工程规则 → 模板示例。发现冲突先展示差异并确认，不自行改字段、类型、编号或业务语义。
- 模板的 `App`、`CreateOrderReq`、角色、路径、字段等均为示例，不得当作目标项目事实；替换 `<module>` 使用项目 `go.mod`，已有 message 必须在原 message 内扩展。
- 接口文档请提供完整内容；中间件用现有的文档查询工具查证。拿不到文档时请求完整文档/版本资料，阻断依赖其事实的实现，不猜 API。
- 纯知识问答转 `zero-skills`；纯 PRD 转 `prd-spec`；生产诊断交专用诊断 skill。用户切换范围时停止旧任务，不继续生成。

## 工程规则

以下 R1–R24 为唯一规则定义；工作流、模板和门禁只引用，不另立同名政策。

| ID | 规则 |
|---|---|
| R1 | **Spec-First**：先写/改 `.api`/`.proto`；展示字段、鉴权、diff 及兼容影响，等待用户确认后生成。新项目也先确认业务契约，不用 `api new/rpc new` 绕过。 |
| R2 | **Tool-First**：handler/logic/routes/server/types 等骨架由 goctl 生成，不手造；缺工具可交契约与计划，不报生成成功。无终端按 MCP 路由，但同样遵守确认与覆盖保护。 |
| R3 | **只读环境检查**：先核对工具、模板和 `go.mod`；版本/路径预算取下方 machine policy。已有依赖锁定，不自动 `go get @latest`、安装模板或下载工具链。 |
| R4 | **增量实现**：确认后生成骨架，再实现真实业务及测试；保护已有 logic、配置、svc、中间件、自定义 Model 和未知文件。不依赖“生成器不会覆盖”的口头保证。 |
| R5 | **交付与文档**：输出文件变更、实际校验、阻断及下一步；接口变更同步已有文档。用户要求文档或创建新工程时按文档模板交付 README/API/RPC；其它任务不擅自新建文档。 |
| R6 | **分层**：Handler 仅 Parse→Logic→OkJsonCtx/ErrorCtx；Logic 嵌入 `logx.Logger`、持有 ctx/svcCtx，业务编排经 Model/RPC/场景服务；DB 不在 Logic 直调。entity 是 command 契约，不替代 Model。 |
| R7 | **依赖单例**：ServiceContext 初始化 DB/Redis/RPC/Validator；请求 ctx 按操作传播，不保存在共享客户端中；RPC client 不逐请求创建。 |
| R8 | **错误分流**：REST 用 go-lib `lib.NewCodeError`，固定错误集中 `internal/types/errors.go`；全局处理器用 `errors.As` 识别包装错误。RPC 用 SDK `xerr.NewErrCodeMsg`，核实锁定版本签名与传输转换拦截器，不能假设它天然是 gRPC status。内部 `%w` 保留错误链，对外不泄露细节。 |
| R9 | **日志与异常**：logx/上下文日志包含必要标识和原因；禁 fmt/log.Print，禁输出 Token/密码/明文敏感字段（含框架请求日志）。检查 nil、类型断言、转换和依赖错误，禁止忽略关键错误。 |
| R10 | **Model**：go-lib `IBaseModel/BaseModel` 优先，业务方法传 ctx、用 `Where` 与带 Ctx API；SQL 仅限不能表达的场景且必须参数化。Model 生成强制缓存模式 `-c`；不手改 `_model_gen.go`，扩展 `_model.go`。缓存骨架不保证所有查询命中缓存。 |
| R11 | **缓存预算**：goctl Model 前缀为 `cache:<table>:<field>:`；业务 key 由项目包装器构造 `Prefix:System:Flag:Key`。固定前缀/flag 短而稳定，完整 key/value 上限以 policy 为准，value 建议 512KB 内。超限明确报错/设计裁决，不静默截断；复杂 ID 可在包装器内受控编码。 |
| R12 | **配置**：REST 嵌入 `rest.RestConf`，RPC 嵌入 `zrpc.RpcServerConf`；Config/YAML/ServiceContext 字段成套对应，只引入需要的依赖；环境占位符需实际启用展开并拒绝空密钥。 |
| R13 | **敏感信息**：配置/配置中心注入，禁硬编码凭据；手机号中间四位脱敏、身份证等最小披露；DSN 不落日志、计划或源码，凭据传输只限已确认授权协议。 |
| R14 | **内部文档门禁**：Lion/Mafka/Crane/Squirrel/Cellar/Octo/Rhino 不确定用法先查完整版本文档；无证据不能用模板/经验补接口。 |
| R15 | **契约强一致**：文档、spec、entity 与实现逐字段对账：名称/json tag、类型、必填/存在性、嵌套及响应。模板不能增加用户未要求字段；已发布 proto 不重排、不复用编号，废弃字段 reserved 编号和名称。 |
| R16 | **一 command 一 entity**：`entity/<domain>/<command>_entity.go`；仅结构与场景完全一致才共用，公共视图可独立。绑定/validator 必须匹配实际解码器，存在性与组合校验不能只靠 optional。 |
| R17 | **Redis 场景收口**：业务层调用项目 `lib/redis` 场景方法，flag 在 consts；禁调用点裸命令与完整 key 拼接，允许包装器内部构造。会话/验证码/临时状态有 TTL；锁按所有权原子释放，一次性凭证原子消费；区分未命中与故障，数据缓存可按方案降级，安全凭证 fail-closed。 |
| R18 | **JWT 闭环**：签发→同一凭证验签与白名单核查→账号有效性→登出撤销→exp/TTL。默认 `account_id` 为合法正整数字符串、可选 `account_type`、唯一 `jti`；存量 claim 仅经明确适配与兼容测试。写白名单失败不返回有效签发；撤销失败不报登出成功，原子比较会话后删除以免旧登出撤销新登录。角色在写/读/删 key 中一致。 |
| R19 | **一接口一 command 文件**：命令分发模式项目（`POST /v1/:channel/:command`）每个接口 = 一个独立 `commands/<domain>/<action>_command.go`，`init()` 内自注册 Command；同领域 command 放 `commands/<domain>/` 包；禁止一文件多接口（`*_commands.go` 合并式）。entity 按 R16 与 command 同名对应，command 逐个配同名 `*_command_test.go`（开发阶段即生成）。正反样例见 entity 模板。 |
| R20 | **枚举 consts 先行**：新增业务枚举值先在 `service/consts` 定义并在同 PR 引用；validator oneof 字符串与 consts 同源（对齐知识库枚举字典）；查询哨兵值（-1 表示不过滤类）必须具名。无 consts 定义的字面量进入代码 = 违规。 |
| R21 | **缓存 TTL 档位**：新增读路径先声明缓存策略——go-lib `HGetOrSetWithCallback` 防击穿（仓内正例 `get_dashboard_stats_logic.go:64`）或 model 带键读；TTL 按档位：账号 ≤120s、token/凭证 ≤300s、静态字典 1h、settle 资金/对账域禁缓存。缓存键必须含**数据归属维度**（租户/应用/ISV）前缀，无归属维度裸键 = 违规（跨租户命中即越权）；外部输入入键先 hash；「不存在也是有效结果」的键加短 TTL 空标记防穿透；写后失效沿用 model 传 cache key 惯例，读写键口径必须成对出现（只删不填 = 违规）。 |
| R22 | **统一守卫**：登录态/账号有效性/company 归属校验收口在共享 BaseCommand（或共享 CurrentAccount）；禁止 command 内复制守卫三段式（ctx 取 account_id → 查账号 → 状态校验）；JWT 解析与校验在 BaseCommand.Validate 收口。新服务基座必须引用共享实现，禁止从旧基座复制（manager/ops 双 BaseCommand 为反例）。 |
| R23 | **工具单源**：同构工具（脱敏/校验/日期解析/分页计算/单位换算）全仓一份，落 `service/lib`（现存正例 maskutil / idcheck / UniqueInt64 / FenToYuan）；新建前先检索既有实现，新建同构实现必须在 PR 说明不复用理由；金额换算唯一入口 `service/lib/utils.FenToYuan`。 |
| R24 | **命名基线**：新增包/文件/标识符/常量/错误/业务对象遵循下节 N1–N14；新增前先检索同包/同目录既有命名；存量公开 API、JSON/DB tag 不因风格批量改名；同一文件/类型内禁止混用风格。 |

**契约语法与业务门禁**（同属唯一规范源）：

- `.api` 以 `syntax = "v1"` 开始；每个 handler 有 `@doc`；POST body 用 json、GET query 用 form、路径用 path，不混 json/form。必填 `validate:"required"`，可选字段正确 optional；金额先确认单位，正数 `gt=0`，整数分可 `gte=1`。禁 `any`，命名结构可组合，禁不支持的匿名内联类型。
- `.proto` 用 proto3 和 `option go_package = "./<package>"`；新 message 初始编号从 1 分配，已发布兼容性优先于连续。字段大驼峰是团队约定而非官方命名规范；区分隐式 presence 与 `optional`。
- 表有 `id BIGINT UNSIGNED AUTO_INCREMENT`、`ctime/utime INT` Unix 秒；Go ID 映射与转换按实际值域核查。逻辑删除用独立 `is_deleted` 或明确状态，读/列表/count 一致过滤，禁止业务物理删除；索引 `uk_`/`idx_`，MySQL 主键实际名为 `PRIMARY`。
- 事务在 Model/事务协调服务内，失败回滚；条件扣减/更新检查 RowsAffected，零行不等于成功；分页边界、唯一键竞争、时间戳及缓存失效须验证。
- 对外接口默认认证（JWT/签名），登录等显式公开例外独立分组并防滥用；不以“内网接口”豁免认证。回调 URL 防 SSRF；上传类型白名单、UUID 文件名和路径校验；MQ 消费幂等、失败 retry、不 panic；并发必须有界。
- 测试覆盖正常/参数错误/依赖故障，用表驱动与接口 Mock，错误码必须真正断言。Logic 覆盖率目标 70%，支付/鉴权/限流 90%；不连接生产、不用日志代替断言，不靠 Sleep/执行顺序。RPC 领域错误与传输 status 分层测试。

## 命名基线

N1–N14 与 R1–R24 同属唯一规范源；`templates/naming.md` 只提供正反例、决策清单、缩写基线与 golang-patterns 吸收结论，不另立规则。

| ID | 规则 |
|---|---|
| N1 | **包名**：全小写、无下划线/连字符，按领域命名；禁止新增 `util/common/helper/misc` 泛化包；既有 `lib/utils/consts/types/model` 保留，不因风格批量改名。 |
| N2 | **文件名**：手写 Go 源文件 `snake_case.go`；测试 `*_test.go`（单元测试可用 `*_unit_test.go`）；生成文件保留 `*_gen.go`/`*.pb.go` 与生成标记；配置 `kebab-case.yaml`。文件名不是 Go 标识符，允许下划线；包名不允许。 |
| N3 | **标识符**：导出 `PascalCase`，未导出 `camelCase`；除测试函数外禁止下划线；禁止用 Go 预声明标识符（`error/string/len/cap/new/make/copy/append/close/panic/recover` 等）作变量、参数或字段名。 |
| N4 | **缩写**：同一标识符内大小写一致；官方基线 `ID/URL/HTTP/API/RPC/TTL/UUID/JWT/ISV` 不得写成 `Id/Url/Http/Api/Rpc/Ttl/Uuid/Jwt/Isv`。团队按包/文件既有基线落地：go-lib 公共 API 以官方基线为主，api 业务代码沿用既有 `Id/Api/Rpc/Isv`；同一文件/类型不得混用；新包无先例用官方基线；JSON/DB tag 固定 snake_case，不随 Go 字段缩写变化。 |
| N5 | **接口**：跨层/共享契约用 `IXxx`；单包行为/策略接口可用角色名词（`Cache`、`Serializer`、`WhereCondition`）；不为 mock 在实现方定义接口；实现类型不与接口同名；生成代码保持生成器原样。 |
| N6 | **接收者**：1–2 个字母、取自类型名、同类型一致；禁止 `this/self/me`；未使用则省略，不写 `_`。 |
| N7 | **函数/方法**：`MixedCaps`；`Get` 前缀用于跨层/有 I/O/可能失败的读取及团队既有访问器，新增纯内存简单访问器优先名词式；构造函数 `NewXxx` 返回具体类型（接口是产品/工厂时除外），包内主类型可用 `New`，私有构造函数 `newXxx`。 |
| N8 | **常量/枚举**：标识符 `PascalCase`，禁止 `UPPER_SNAKE`/`k` 前缀；枚举类型 `XxxStatus/XxxType`，成员 `XxxYyy`；业务枚举显式赋值，0 表示未设置/默认时保留 0，0 是有效业务值时必须注释；查询哨兵值必须具名（R20）。 |
| N9 | **错误**：哨兵错误 `ErrXxx`/`errXxx`；自定义错误类型后缀 `Error`（`CodeError`）；错误码常量 `PascalCase` 且落在领域号段；对外消息用 `xerr.MapErrMsg`，新增不再使用 `ErrMsgXxx`；内部错误字符串小写、无句号，用户可见中文消息除外；包装与边界映射按 R8。 |
| N10 | **结构体/字段**：导出字段 `PascalCase`，未导出 `camelCase`；JSON/DB tag snake_case；布尔字段用 `IsXxx/HasXxx/NeedXxx/EnableXxx`，可选三态用 `*bool`；时间字段沿用 `Ctime/Utime`（Unix 秒）；金额字段沿用契约名并在注释/doc 声明单位，换算唯一入口 `FenToYuan`（R23）。 |
| N11 | **业务对象/文件**：command/entity/model 命名沿用 R16/R19/R10；command 注册常量 `<Action>`（值 `<action>`，不加 `Command` 后缀）；entity 优先 `<Action>Req/Resp`，同包既有短名保持一致；model `<table>_model.go` + 生成 `<table>_model_gen.go`；handler/logic 保持 goctl 原样；测试 `<source>_test.go`/`*_unit_test.go`，函数 `Test<Subject>_<Scenario>`；mock `mockXxx`。 |
| N12 | **导入**：按 gci 分组（standard/default/团队模块）；仅在同名冲突、包名与路径末段不一致或语义不清时别名；别名 lowerCamelCase（`libConsts`、`openCommands`）；go-lib error 包必须别名 `liberror`，SDK 错误包用 `xerr`；禁止无意义别名与 `.` 导入（测试除外）。 |
| N13 | **日志 key**：标识符 `PascalCase`，字符串值以大写字母开头、仅含大写字母/数字/下划线（`LogPrefixReceive = "RECEIVE"`），统一经 `BuildLogKey` 拼接；禁止调用点手拼。 |
| N14 | **存量与变更**：不因风格批量重命名已发布公开 API/JSON/DB tag；新增遵循本基线；触碰旧文件保持文件/类型内一致；重命名独立提交、评估兼容并同步文档（R15）。 |

<!-- go-frame-policy -->
```json
{
  "schema_version": 1,
  "goctl_version": "1.10.1",
  "style": "go_zero",
  "template_archive": "doc/1.10.1.tar.gz",
  "template_groups": ["api", "rpc", "model", "mongo", "kube", "docker", "gateway", "newapi"],
  "cache_key_max_bytes": 44,
  "cache_value_max_bytes": 1048576
}
```

脚本读取此块，无默认副本；规则值只在此改。完整 key 预算沿用现有约束，模板短前缀须满足它；真实超限场景先展示取舍，不自行放宽。

## 工作流路由

所有路由都走下节闭环；组合任务共用一次环境检查/契约确认，不重复执行。

| ID | 意图与必要输入 | 按需模板 | 执行落点 |
|---|---|---|---|
| W1 | REST 新服务/接口：服务名、module、路由/字段、鉴权 | api-spec、handler、errors；按需 config/etc-yaml/svc-context | 写/确认 `.api` → `kind=api` → 实现 Logic/错误处理 |
| W2 | RPC 新服务/方法：服务名、module、方法/messages | proto-spec、handler、errors、config | 写/确认 `.proto` → `kind=rpc` → Logic + 错误传输映射 |
| W3 | Model：DDL 或明确 datasource 表范围 | model、svc-context | 优先 `kind=model-ddl`，保留 `model-datasource` 多表能力，按安全约束批准；扩展自定义 Model |
| W4 | 修改接口：原契约、已发布范围、现有逻辑 | 对应 spec、entity（command 项目）、testing | 原 message/字段上改 diff；API validate 或 protoc 校验 → 同生成路由；增量实现不覆盖已有 logic，保护已有幂等/事务，更新测试与已有文档 |
| W5 | JWT：公开/保护范围、账号与角色、会话语义 | jwt、redis、config/etc-yaml、errors | Auth 配置 + `@server(jwt: Auth)` → W1/W4；签发/核查/撤销/过期 |
| W6 | 缓存/锁/状态/凭证：key、TTL、失效与故障策略 | redis、svc-context；需要 DB 时 model | CacheRedis 与 RedisConf 按职责接入；包装器执行 cache-aside（读未命中回源，写后 Del 删除缓存防旧值）与原子场景，Logic 编排 |
| W7 | 限流：身份粒度、窗口/速率、突发、故障策略 | svc-context、errors、redis | 时间窗口 PeriodLimit/令牌桶 TokenLimiter，基础设施适配客户端类型，svc 单例，Logic 调场景方法 |
| W8 | 批处理并发：数量、并发上限、取消/聚合策略 | testing；复杂模式查 zero-skills | TaskRunner `Schedule/Wait` 或 MapReduce `WithWorkers`；传播 ctx、汇总错误，不无限 goroutine |
| W9 | 输入校验：字段/单位/组合与存在性 | api-spec、entity、svc-context、handler | tag → Validator 单例 → Logic `StructCtx`；proto/command 手动校验，失败映射 R8 |

分析现有工程：先读 spec、`go.mod`、结构和已注册路由；`goctl api doc -dir .` 仅作为明确请求的文档输出辅助，不能替代代码证据。

## 执行闭环

`SKILL_ROOT` 为本文件目录，`PROJECT` 为目标工程；命令占位符先替换为已确认的真实路径。计划文件放目标工程之外，避免自身改变工程快照。

1. **澄清/预检（只读）**：读项目证据与本路由模板，执行脚本 preflight；无工具/模板/权限列 BLOCKED，仍可交契约草案，不自动修环境。
2. **契约与计划确认**：展示 spec/diff、字段对账、依赖变化和生成范围；等待确认。脚本 plan 绑定输入、工具、模板与目标快照，显示 owned/protected；不能代替人工同意。
3. **生成/实现**：确认 plan_id 后 apply；在影子工程调用 goctl，检查碰撞/删除后合并，不删除旧文件。已有 protected 文件保留，增量实现不覆盖已有 logic/配置/测试，需人工按 diff 调整 config/svc/Logic；冲突先解决再重新计划。生成文件保持生成标记。
4. **验证/交付**：按下表 G1–G7 检查；执行选定格式验证命令 `go build ./...`、`go vet ./...`、`go test ./...`（或 verify --run-go --run-tests），如需 tidy 显式同意。落实业务与测试后输出真实结果，未运行/SKIP/BLOCKED 不填 PASS。

```bash
python3 "$SKILL_ROOT/scripts/go_frame.py" preflight --project "$PROJECT" --kind api --spec order.api
python3 "$SKILL_ROOT/scripts/go_frame.py" plan --project "$PROJECT" --kind api --spec order.api --plan-file "$PLAN"
# 等用户确认上述契约、影响范围与 plan_id；无 go.mod 需明确 --module
python3 "$SKILL_ROOT/scripts/go_frame.py" apply --plan "$PLAN" --confirm "$PLAN_ID"
python3 "$SKILL_ROOT/scripts/go_frame.py" verify --project "$PROJECT" --run-go --run-tests
```

脚本内固定 argv：API `goctl api go`（先 `goctl api validate`）、RPC `goctl rpc protoc`（含 protoc/plugins）、Model `goctl model mysql ddl -c` 或 `datasource -c`；style/template 来源 policy。无脚本运行能力但可用 MCP 时参照模板，展示等价命令并逐项执行相同护栏。

| 门禁 | 必须验证的规则与证据 |
|---|---|
| G1 安全 | R13/R18 + 认证例外、SSRF/上传、日志脱敏；JWT 写失败/过期/冻结/撤销与并发验证 |
| G2 日志与异常 | R8/R9：错误链、领域码/传输码、nil/转换、依赖失败，不泄漏内部信息 |
| G3 数据库 | R6/R10/R20/R21 + 基础字段、软删除/索引、Ctx、事务零行/回滚、分页/重复键和缓存失效；R20 枚举 consts 定义与引用证据；R21 缓存策略声明 + TTL 档位取值 + 键归属维度证据 |
| G4 中间件 | R7/R11/R17：RPC 复用、key/value/TTL、场景收口/原子性；MQ 幂等与 retry |
| G5 工程分层 | R2/R4/R6/R12/R16/R19/R22/R23：生成/手写边界、svc 依赖、entity/consts/lib-redis 职责、command 文件拆分（一接口一 command），已有业务保护；R22 守卫单源证据（引用共享 BaseCommand 而非复制）；R23 工具单源检索证据（同类实现已存在必须复用） |
| G6 文档与契约 | R14/R15：完整引用证据、字段对账、发布兼容性、文档与实际响应一致 |
| G7 命名基线 | R24 + N1–N14：新增包/文件/接口/常量/错误/业务对象命名证据，同包既有基线检索，无同文件/类型混用；存量豁免说明 |

脚本静态候选仅为审查提示，不证明全部门禁通过。`go mod tidy` 可能改变依赖/需要网络，单独确认后用 `verify --tidy`；常规完整校验对应 tidy/build/vet/`go test ./... -count=1`，无测试应明确报告。测试程序仍可能联网，不能把离线模块参数当 OS 沙箱。

## 安全约束

| 操作级别 | 边界与确认 |
|---|---|
| L1 只读 | preflight/plan/静态 verify，不安装/升级/生成；默认 Model 用本地 DDL |
| L2 本地写入 | apply、业务实现、tidy、文档生成；确认契约/计划/范围后执行，保留现有改动，不擅自提交、stash、切分支或回滚用户文件 |
| L2 远端元数据读取 | datasource 限明确表与授权环境；DSN 从用户指定环境变量读取，不自动发现本机凭据，不执行数据库写入 |
| L3 禁止 | DROP/TRUNCATE/物理 DELETE、生产数据修改、绕过审批、覆盖未知文件；数据库写操作不属于本 skill |

Datasource 保留能力但不是默认：`plan --kind model-datasource --spec <本地范围说明文件> --tables user,order --dsn-env MODEL_DSN --db-env test --remote-approved --plan-file "$PLAN"`。`apply` 额外 `--allow-network --db-env test`；prod 再确认 `--confirm-prod "$PLAN_ID:prod"`，凭据不展示。CLI 可能在进程参数携带 DSN，须在授权环境运行；无法满足最小权限/凭据隔离时停住，使用 DDL 导出替代，不宣称自动防泄漏。

失败分流：env（工具/依赖/模板/认证）→ data（缺契约/导入/版本）→ flow（未确认/计划漂移/冲突）→ runtime（生成/编译/业务）→ eval（断言/执行器）。输出原因、动作与重跑入口；不可用证据不是能力成功。重跑前刷新计划，不自动重试生产连接。

## 按需资源

路径相对本目录。模板只展示实现，不维护独立规则清单；更新规则改上节，必要时同步正例与回归。

| 资源 | 加载条件/用途 |
|---|---|
| [api-spec](templates/api-spec.md) | REST 契约、tag/validate 速查及命名类型组合 |
| [proto-spec](templates/proto-spec.md) | RPC 契约、类型/presence、多维查询与分页 |
| [handler](templates/handler.md) | 薄 Handler、Logic 三要素、REST/RPC 编排；JWT 实现只在 jwt |
| [errors](templates/errors.md) | REST 全局处理、SDK→gRPC 边界及错误码映射 |
| [config](templates/config.md) / [etc-yaml](templates/etc-yaml.md) | 按依赖场景成套配置与环境加载 |
| [svc-context](templates/svc-context.md) | 单例注入、Model/Redis/RPC/Validator/限流装配 |
| [entity](templates/entity.md) | command/entity 文件组织（含一接口一 command 正反样例）、公共结构、绑定与组合校验 |
| [naming](templates/naming.md) | 新增/修改包、文件、接口、命令、常量、错误、字段命名；命名评审或重命名；含缩写基线与 golang-patterns 吸收结论 |
| [model](templates/model.md) | 双文件模式、go-lib Ctx API、事务/分页/重复键 |
| [redis](templates/redis.md) | key/TTL 与缓存/状态/锁/一次性凭证原子场景 |
| [jwt](templates/jwt.md) | 唯一 JWT 标准实现与项目适配点 |
| [testing](templates/testing.md) | 表驱动/Mock、错误码断言、协议/Model/缓存验证 |
| [documentation](templates/documentation.md) | 用户需要的 README/API/RPC，含 command entity 来源 |
| [mcp-zero-guide](templates/mcp-zero-guide.md) | 无终端时 MCP 等价路线，不豁免确认/验证 |
| [troubleshooting](templates/troubleshooting.md) | API 语法、RPC 发现、400/404、Model 未找到 |
| [go_frame.py](scripts/go_frame.py) | preflight/plan/apply/verify，读取本文件 policy |
| [test_go_frame.py](scripts/test_go_frame.py) | 隔离临时工程回归；不访问业务环境 |
| [test_templates.py](scripts/test_templates.py) | 原样抽取模板，真实缓存依赖编译/测试；隔离生成、unsigned ID 边界及 race |
| [test-prompts.json](test-prompts.json) / [eval.yaml](evals/eval.yaml) | 同源能力/边界测试设计与物化用例；不在日常任务加载 |

复杂原理查 [zero-skills](https://github.com/zeromicro/zero-skills)：安装可见时本地按需读 `references/{rest-api,rpc,database,resilience}-patterns.md`、`goctl-commands.md` 和 `troubleshooting/common-issues.md`；否则读官方仓库对应路径。上游不是团队规范替代品。

## 安装与依赖

- 本 skill 按修改版 goctl（1.10.1）的输出编写。使用官方 goctl 时，生成的目录结构可能不同，以实际生成结果为准；修改版的获取方式请向维护者确认。
- 模板以 policy 的归档为准，显式批准后安装到 `~/.goctl/<版本>/`；先检查已有目录，冲突不要覆盖。旧 `mygoctl` 与旧归档仅历史兼容，不推荐新建。

```bash
# 用户确认安装范围后执行；SKILL_ROOT 是本 skill 的绝对目录
mkdir -p "$HOME/.goctl"
tar -xzf "$SKILL_ROOT/doc/1.10.1.tar.gz" -C "$HOME/.goctl"
```

脚本逐文件核对归档与有效模板全部组，并检查 Model 的 go-lib 指纹；不凭单文件存在报就绪。内部包路径：`go-lib/lib`（REST错误）、`go-lib/model`、`go-lib/lib/logger`、`go-lib/redis`、`api-sdk/common/xerr`（RPC领域错误）。已有项目从 `go.mod` 确认签名与版本，新项目选择验证兼容组合；缺依赖先确认固定版本，不用 latest。Go 版本取实际 module/toolchain 声明，私有模块失败检查访问权限/GOPRIVATE/代理；replace 仅用于明确的本地开发，不能冒充依赖修复。

## 验证结果

交付最小结构：**范围/阶段 → 文件变化 → 契约对账/兼容 → G1–G7证据 → 命令 PASS/FAIL/SKIP/BLOCKED → 剩余风险/下一步**。方案/骨架阶段不宣称“实现完成”，不把必做业务留作完成后的建议。

```bash
python3 "$SKILL_ROOT/scripts/go_frame.py" self-check
python3 "$SKILL_ROOT/scripts/test_go_frame.py"
# 显式选择临时工程/本机缓存依赖实测；不安装、不连接业务 DB/Redis
GO_FRAME_REAL_SMOKE=1 python3 "$SKILL_ROOT/scripts/test_go_frame.py"
GO_FRAME_TEMPLATE_SMOKE=1 python3 "$SKILL_ROOT/scripts/test_templates.py"
skill-up validate "$SKILL_ROOT/evals/eval.yaml"
SKILLUP_GO_FRAME_WRAPPER="$SKILL_ROOT/scripts/run-agent.sh" skill-up run "$SKILL_ROOT/evals/eval.yaml" --parallelism 2
```

工程回归、Agent 行为与真实业务验证分别记录；效果评测保持同测试集，环境 ERROR 不进入质量失败。多轮必须真实会话续接，batch 拼接不是时序证明；未支持时明确 BLOCKED。不读取答案/断言来迎合评测，不将一次通过称为零能力损失。
