# Go 命名规范（团队基线）

> 本模板是 [SKILL.md 命名基线](../SKILL.md#命名基线) N1–N14 的示例、决策清单与来源说明，**不另立规则**。凡本模板与 SKILL.md 冲突，以 SKILL.md 为准。
>
> 适用范围：`go-lib`（共享库）、`api`（开放平台业务服务），以及基于 go-zero 的新服务。

## 1. 适用优先级

遇到命名分歧时按以下顺序裁决：

1. 用户确认的接口契约、已发布 API、数据库字段与 JSON 契约；
2. 同包、同文件、同类型的既有命名；
3. `SKILL.md` 的 N1–N14；
4. Google / Uber / Go 官方通用规范；
5. 本模板示例。

**禁止为追求风格统一而修改已发布契约。** 重命名必须作为独立变更，评估调用方、生成代码、JSON/DB 兼容性与文档同步（R15）。

## 2. 五条总原则

1. **一致性优先于“更规范”**：同一包、同一文件、同一类型内不得混用两套命名。
2. **作用域决定长度**：局部变量短（`i`、`c`、`b`），包级/导出标识符长且有语义；接收者 1–2 个字母。
3. **缩写同大小写**：`ID/URL/HTTP/API/RPC/TTL` 不得写成 `Id/Url/Http/Api/Rpc/Ttl`；团队按包/文件既有基线落地（见第 6 节）。
4. **名字说明“是什么/做什么”**，不说明“怎么实现”：避免 `doProcessData2`、`handleIt`、`tmp`、`data1`。
5. **存量豁免、增量约束**：不批量重命名旧 API；新增代码遵循本基线；触碰旧文件时保持局部一致。

## 3. N 规则索引

完整规则定义见 [SKILL.md 命名基线](../SKILL.md#命名基线)。本表只做定位，便于评审时引用。

| ID | 主题 | 一句话 |
|---|---|---|
| N1 | 包名 | 全小写、领域化；不新增泛化包 |
| N2 | 文件名 | 手写 `snake_case.go`；生成文件保留生成器命名 |
| N3 | 标识符 | 导出 `PascalCase`、未导出 `camelCase`；不占用预声明标识符 |
| N4 | 缩写 | 同一标识符内一致；按包/文件既有基线；不混用 |
| N5 | 接口 | 共享契约 `IXxx`；单包角色接口可用名词 |
| N6 | 接收者 | 1–2 个字母、同类型一致；禁止 `this/self` |
| N7 | 函数/方法 | `MixedCaps`；`Get` 用于跨层/有 I/O；构造函数 `NewXxx` |
| N8 | 常量/枚举 | `PascalCase`；枚举带前缀、显式赋值 |
| N9 | 错误 | `ErrXxx`/`errXxx`；错误类型后缀 `Error`；码常量 `PascalCase` |
| N10 | 字段/tag | 字段 `PascalCase`；JSON/DB tag snake_case；布尔/时间/金额规则 |
| N11 | 业务对象/文件 | command/entity/model/test/mock 的固定后缀 |
| N12 | 导入 | gci 分组；只在冲突/歧义时别名 |
| N13 | 日志 key | 标识符 `PascalCase`，字符串值 `UPPER_SNAKE` |
| N14 | 存量与变更 | 不因风格改公开契约；重命名独立评估 |

## 4. 分类示例

### 4.1 包与目录（N1）

**正例**：`go-lib` 的 `cache`、`redis`、`queue`、`xqueue`、`sender`、`response`、`model`、`consts`；`api` 的 `service/api`、`service/merchant`、`service/order`、`service/delivery`。

```text
go-lib/
├── cache/
├── redis/
├── xqueue/
└── model/

api/service/
├── api/
├── merchant/
└── order/
```

**反例**：

```text
go-lib/utils2/        # 已有 utils，再建同义泛化包
go-lib/common/        # 无语义
go-lib/helper/        # 什么都往里放
go-lib/order_service/ # 包名不用下划线；且 service 冗余
```

**既有例外**：`lib`、`utils`、`consts`、`types`、`model` 是团队既有命名空间，**保留不改**；但不要在这些包下继续新增无归属的工具函数。新工具优先落到 `service/lib/<领域>` 或 `utils/<领域>`（R23）。

### 4.2 文件名（N2）

| 类型 | 规则 | 正例 |
|---|---|---|
| 手写 Go 源文件 | `snake_case.go` | `base_model.go`、`request_log.go`、`access_token_command.go` |
| 测试文件 | `*_test.go`；单元测试可用 `*_unit_test.go` | `access_token_command_test.go`、`multi_access_token_unit_test.go` |
| 生成文件 | 保留 `*_gen.go` / `*.pb.go` 与生成标记 | `orders_model_gen.go`、`api.pb.go` |
| 配置 | `kebab-case.yaml` | `channel-open-api.yaml` |
| 目录 | 全小写，优先单数领域名 | `service/order/model` |

文件名不是 Go 标识符，允许下划线；**包名**不允许下划线。生成文件不手改名、不手改内容（R4/R10）。

### 4.3 类型、接口与接收者（N3/N5/N6）

**接口正例**（共享契约）：

```go
// go-lib/model/base_model.go
type IBaseModel interface { /* ... */ }

// go-lib/api/client.go
type IClient interface {
    Call(ctx context.Context, method, cmd, token string, data any) (*RawResponse, error)
}

// api/service/api/lib/logic/commands/base_command.go
type ICommand interface {
    Validate() (ckToken bool, err error)
    Run() (resp any, err error)
}
```

**单包角色接口**可以用名词（接口本身就是产品时）：

```go
// go-lib/cache/cache.go
type Cache interface {
    Get(key string) (any, bool)
    Set(key string, val any, ttl time.Duration) error
}

// go-lib/cache/serializer.go
type Serializer interface { /* ... */ }
```

**反例**：

```go
type IUserServiceInterface interface{} // 重复 I + Interface
type UserServiceInterface interface{}  // 实现方仅为 mock 造接口
type baseModelImpl struct{}            // 实现类型与接口同名/带 Impl
```

**接收者**：

```go
func (b *BaseModel) Insert(...)       // b = BaseModel
func (c *Client) Call(...)            // c = Client
func (rl *RequestLog) Flush()         // rl = RequestLog
func (m *Merchant) GetID() int64      // m = Merchant
```

禁止 `func (this *X)`、`func (self *X)`、`func (me *X)`；同类型所有方法使用同一接收者名；未使用时省略接收者名，不写 `_`。`*.pb.go` 生成代码的接收者保持生成器原样。

### 4.4 函数、构造函数与 `Get`（N7）

```go
// 构造函数：导出 NewXxx，返回具体类型
func NewBaseModel(cachedConn sqlc.CachedConn, table string, primaryField string, rowModel any, opts ...ModelOption) *BaseModel

// 包内主类型可用 New（包名已提供上下文）
func New(conf *Config) (*Client, error) // redis.New / api.New

// 私有构造函数：newXxx
func newAccessTokenCommand(ctx context.Context, svcCtx interface{}, req *types.Request) commands.ICommand

// 工厂/接口是产品时，可以返回接口（例外）
func NewSender(conf *SenderConf) (ISender, error)
```

`Get` 的使用边界：

```go
// 跨层/有 I/O/可能失败：保留 GetXxx
func (o *accessTokenCommand) GetIsvIdAndKey(key string) (int64, string, error)
resp, err := o.SvcCtx.ApiRpc.GetAuthCodeInfo(o.Ctx, req)

// 既有访问器：保持局部一致
func (b *BaseModel) GetTableName() string

// 新增纯内存简单访问器：优先名词式（Google 建议）
func (s *Stats) Counts() int
```

**反例**：同一类型里既有 `GetCount()` 又有 `Count()`；为纯字段访问器新增 `GetGetXxx`；用 `Get` 命名有明显副作用的操作。

### 4.5 常量与枚举（N8）

```go
// 标识符 PascalCase；值按契约
const (
    OK              uint32 = 200
    InvalidToken    uint32 = 401001
    PermissionDenied uint32 = 403001
)

// 业务枚举：类型 + 前缀 + 显式值
type OrderStatus string

const (
    OrderStatusCreated    OrderStatus = "created"
    OrderStatusConfirm    OrderStatus = "confirm"
    OrderStatusDelivering OrderStatus = "delivering"
)

// 数值枚举：0 表示未设置/默认时保留 0；0 是有效业务值时注释说明
const (
    StatusFail   = 0 // 失败（有效业务值）
    StatusNormal = 1 // 正常
    MonitorTypeOrderMeal = 2
)
```

**反例**：

```go
const MAX_RETRY = 3          // 不用 UPPER_SNAKE
const kMaxBufferSize = 1024  // 不用 k 前缀
const Twelve = 12            // 名字只是值的复述
```

查询哨兵值（如 `-1` 表示“不过滤”）必须具名并在定义处注释（R20）。

### 4.6 错误（N9）

```go
// 哨兵错误：导出 ErrXxx，未导出 errXxx
var ErrNotFound = sqlx.ErrNotFound
var errNotFound = errors.New("not found")

// 自定义错误类型：后缀 Error
type CodeError struct {
    Code     int    `json:"code"`
    Message  string `json:"message"`
    Internal string `json:"-"`
}

// 错误码常量：PascalCase + 领域号段
const (
    BadRequest       uint32 = 400001
    ParamInvalid     uint32 = 400002
    InvalidToken     uint32 = 401001
    PermissionDenied uint32 = 403001
)
```

对外消息统一走 `xerr.MapErrMsg(consts.XXX)`；新增代码不再复制 `ErrMsgXxx`（仓库内该模式已标记 `Deprecated`）。内部错误字符串小写、无句号；用户可见的中文消息按产品文案，不受此限。包装错误用 `%w` 保留链，边界按 R8 映射领域码/传输码。

### 4.7 字段、tag 与单位（N10）

```go
type Order struct {
    ID        int64  `db:"id" json:"id"`
    SourceId  string `db:"source_id" json:"source_id"` // api 既有基线
    Ctime     int64  `db:"ctime" json:"ctime"`         // Unix 秒
    Utime     int64  `db:"utime" json:"utime"`         // Unix 秒
    Amount    int64  `db:"amount" json:"amount"`       // 金额，单位：分
    IsMerge   bool   `db:"is_merge" json:"is_merge"`
    NeedInvoice bool `db:"need_invoice" json:"need_invoice"`
}
```

- JSON/DB tag 一律 snake_case，**不随 Go 字段缩写变化**；Go 字段是 `SourceId` 还是 `SourceID`，tag 都是 `source_id`。
- 布尔字段优先 `IsXxx`、`HasXxx`、`NeedXxx`、`EnableXxx`；可选三态用 `*bool`（区分“未设置”和 `false`），如 `RetryEnabled *bool`。
- 金额字段沿用契约名 `Amount`/`Price`/`Fee`，必须在注释或文档声明单位；换算唯一入口 `service/lib/utils.FenToYuan`（R23）。新增字段若单位容易混淆，字段名带 `Fen`/`Yuan`。
- 时间字段沿用表字段 `Ctime`/`Utime`，值为 Unix 秒；不要在同一结构体混用 `CreateTime`。

### 4.8 业务对象、command、entity、model、测试（N11）

```text
service/api/api/channel/open/internal/logic/commands/channel/
├── access_token_command.go          # <action>_command.go
├── access_token_command_test.go     # 同源测试
├── shop_bind_command.go
└── rider_track_points_command.go
```

```go
// command 注册常量：<Action>，值 <action>，不加 Command 后缀
const AccessToken = "access_token"

func init() {
    commands.RegisterCommand(libChannel.ServiceNameChannel, AccessToken, newAccessTokenCommand)
}

type accessTokenCommand struct { // 未导出实现类型
    *openCommands.Command
}
```

```text
service/api/api/channel/entity/shop/
└── shop_bind_entity.go              # <action>_entity.go
```

```go
type ShopBindReq struct { ... }       // <Action>Req
type ShopBindResp struct { ... }      // <Action>Resp
```

- entity 类型优先 `<Action>Req`/`<Action>Resp`；同包已有短名（如 `ListReq`）时保持一致，不为统一而改名。
- model：`<table>_model.go` 手写、`<table>_model_gen.go` 生成；生成文件不手改，扩展写手写文件（R10）。
- handler/logic：生成文件保持 goctl 命名（`xxxHandler`、`xxxLogic`），手写 handler 用 `xxxHandler` 小写首字母。
- 测试函数：`Test<Subject>_<Scenario>`，如 `TestBuildLogKey_Empty`、`TestAccessTokenCommand_CodeExpired`；表驱动用 `tests`/`cases` 切片。
- mock：`mockXxx`（如 `mockApiRpc`、`mockMerchantRpc`），不要 `MockXxx`。

**反例**：`RiderTrackPointsCommand` 这类注册常量多了 `Command` 后缀（仓库现存 1 例，新增不再复制）；`claim_apply.go` 这类无 `_command.go` 后缀的新命令文件（R19 要求一接口一 command 文件）。

### 4.9 导入别名与日志 key（N12/N13）

```go
import (
    // 1. standard
    "context"
    "time"

    // 2. default（第三方）
    "github.com/zeromicro/go-zero/core/logx"

    // 3. 团队模块
    liberror "github.com/your-org/go-libs/go-lib/lib/error"
    "github.com/your-org/go-libs/go-lib/lib/logger"
    libConsts "github.com/your-org/go-libs/go-lib/consts"
    "github.com/your-org/go-libs/api-sdk/common/xerr"

    "api/service/api/lib/logic/commands"
    openCommands "api/service/api/api/channel/open/internal/logic/commands"
)
```

- 别名只用于：同名冲突、包名与路径末段不一致、语义不清。别名用 lowerCamelCase（`libConsts`、`openCommands`、`libChannel`）。
- `go-lib` 的 `lib/error` 包必须别名 `liberror`，避免遮蔽内建 `error`；SDK 错误包固定 `xerr`。
- 禁止无意义别名、`.` 导入（测试构造除外）。

```go
// 日志 key：标识符 PascalCase，字符串值 UPPER_SNAKE
const (
    LogPrefixReceive      = "RECEIVE"
    LogSuffixVerifyError  = "VERIFY_ERROR"
    LogKeyBreakerTriggered = "BREAKER_TRIGGERED"
)

key := utils.BuildLogKey(LogPrefixReceive, service, command, LogSuffixVerifyError)
```

禁止在调用点手拼 `"RECEIVE_" + service + ...`；统一经 `BuildLogKey` 校验和拼接（R9）。

## 5. 缩写基线：为什么不是一个仓库一刀切（N4）

这是本规范最重要的取舍。两个仓库的真实分布不同：

| 缩写 | go-lib 主流写法（非测试） | api 手写代码主流写法（排除 `_gen.go`/`.pb.go`） |
|---|---|---|
| ID | `ID` 273 次，`Id` 100 次 | `Id` 3437 次，`ID` 88 次 |
| URL | `URL` 82 次，`Url` 37 次 | `Url` 97 次，`URL` 38 次 |
| API | `API` 12 次，`Api` 6 次 | `Api` 403 次，`API` 13 次 |
| RPC | `RPC` 4 次，`Rpc` 0 次 | `Rpc` 951 次，`RPC` 15 次 |
| ISV | 无 | `Isv` 197 次，`ISV` 3 次 |

结论：

1. **go-lib 公共 API** 以官方基线为主：新导出标识符用 `ID/URL/API/RPC/TTL`。公共库被所有服务引用，缩写一致性收益最高。
2. **api 业务代码** 以包/文件既有基线为主：存量大量使用 `Id/Api/Rpc/Isv`，且与 protobuf/旧 PHP 契约并存；新代码沿用同包写法，避免 6k+ 处 `Id` 旁出现一个新 `ID`。
3. **同一文件、同一类型内禁止混用**：例如 `OrderId` 与 `OrderID` 不能同时出现在一个 struct 或一个文件里。
4. **新包、新仓库、无先例时**用官方基线。
5. **JSON/DB tag 永远 snake_case**：`source_id` 不因 Go 字段写 `SourceId` 还是 `SourceID` 而改变。

如果团队未来决定统一到官方基线，应作为独立重构：先统计调用面、评估公开 API/生成代码/契约兼容性，再按仓库分批改名；不要在业务需求中夹带。

## 6. 团队差异与理由（对照 Go 官方 / Google / Uber）

| 团队做法 | 通用规范 | 保留理由 |
|---|---|---|
| 共享契约接口 `IXxx`（`IBaseModel`、`ICommand`、`ISvcCtx`） | Google 建议接口由使用方定义，优先小接口 | 团队跨层注入、多实现驱动和 command 注册依赖稳定接口；接口本身是产品 |
| 单包接口用名词（`Cache`、`Serializer`） | 接口名通常为角色名 | 与 `IXxx` 并存：共享契约用 I，单包角色用名词；不为统一而改存量 |
| 源文件 `snake_case.go` | 官方不约束文件名（文件名不是标识符） | 团队既有文件命名约定；可读性和检索稳定 |
| `GetXxx` 访问器 | Google 建议不用 `Get` 前缀 | 团队存量 73+ 处、RPC/DB 读取语义明确；新增纯内存访问器才优先名词式 |
| `init()` 注册 command | Uber 建议避免 `init()` | api command 分发模式的既有机制（R19）；只允许做注册，不做 I/O |
| `lib`/`utils`/`consts`/`types` 包 | Google/Uber 不建议 `util/common/lib` | 既有公共命名空间；保留，不新增泛化包 |
| api 的 `Id/Api/Rpc/Isv` | Go 官方要求缩写同大小写 | 6k+ 存量与 protobuf/旧契约；按包/文件基线，禁止混用 |
| `ErrMsgXxx` 消息常量 | 错误变量应 `ErrXxx` | 已标记 `Deprecated`，新代码改用 `xerr.MapErrMsg` |
| 未导出全局 `_` 前缀 | Uber 建议 `_` 前缀 | 团队无此习惯；该规则纯风格，不引入 |

## 7. 从 golang-patterns 吸收的惯用法

`everything-claude-code:golang-patterns` 是通用英文 Go 惯用法清单，**不建议整体搬入** `go-frame`：它与 go-zero 目录结构、api command 模式存在冲突，且大部分内容已由 R 规则覆盖。按以下方式选择性吸收：

### 7.1 已吸收或已映射

| golang-patterns 主题 | 团队落地 |
|---|---|
| 简单、清晰、提前返回 | 通用编码要求；评审检查可读性 |
| 零值可用 | 配置/构造函数默认值；`RetryEnabled *bool` 三态 |
| Accept interfaces, return structs | N5/N7；工厂/接口是产品时例外（`NewSender`） |
| 错误包装 `%w`、`errors.Is/As` | R8 错误分流；内部保留链，边界映射码 |
| 自定义错误类型、哨兵错误 | N9；`CodeError` + `xerr` |
| 不忽略错误 | R9；关键错误必须处理 |
| context 作为第一个参数 | R7/R9；不把 ctx 放进结构体 |
| 有界并发、worker pool、errgroup | R8/W8；`TaskRunner`/`MapReduce` |
| 避免 goroutine 泄漏、channel 有界 | W8；并发必须有界 |
| 预分配 slice、`strings.Builder` | 性能敏感路径按需使用，不作为全局硬规则 |
| 避免 panic 控制流、naked return、混用接收者 | 通用评审项；N6 统一接收者 |

### 7.2 未吸收或不适用

| golang-patterns 主题 | 不吸收原因 |
|---|---|
| `cmd/`、`internal/`、`pkg/` 标准项目布局 | 与 go-zero 的 `service/<domain>/api|rpc|model` 布局冲突；R6 已定义分层 |
| 避免 `init()` | 与 api command 自注册（R19）冲突；仅限制 `init()` 不做 I/O |
| 未导出全局 `_` 前缀 | 团队无既有用法；纯风格，收益低 |
| Functional Options 作为默认 | 团队用配置结构体 + `NewXxx`；仅在参数多且确需可选时使用 |
| `sync.Pool`、微优化作为通用规则 | 性能优化应由基准/火焰图驱动，不做全局要求 |
| `go.uber.org/atomic` | 使用标准库或团队既有封装；不新增 Uber 专属依赖 |
| “绝不在实现方定义接口”绝对化 | 共享库导出的接口是产品；N5 已给出例外 |

### 7.3 合并结论

- **命名规范**：完整吸收并落地为 N1–N14 + 本模板。
- **错误/接口/并发/惯用法**：只吸收与团队规则不冲突的部分，分别落到 R8/N5/N7/N9/W8 和本模板附录。
- **通用项目布局、init 禁用、全局下划线前缀、功能选项默认化**：明确不吸收，避免与 go-zero/api 既有模式打架。

## 8. 提交前命名检查清单

- [ ] 包名全小写、无下划线，不是 `util/common/helper/misc` 等泛化名；新包有明确领域。
- [ ] 手写文件 `snake_case.go`；测试/生成文件后缀正确；生成文件未被手改。
- [ ] 导出/未导出大小写正确；没有用 `error/string/len/cap/new/make/copy/append/close/panic/recover` 等作标识符。
- [ ] 缩写与同包/同文件基线一致；同一文件/类型没有 `Id`/`ID` 混用。
- [ ] 共享接口 `IXxx`，单包角色接口名词化；没有为 mock 新增实现方接口。
- [ ] 接收者 1–2 字母、同类型一致；没有 `this/self/me`。
- [ ] 构造函数 `NewXxx`（或包内 `New`）返回具体类型；`Get` 只用于跨层/有 I/O/既有访问器。
- [ ] 常量 `PascalCase`；枚举有类型和前缀；0 的语义已注释；哨兵值具名。
- [ ] 错误变量 `ErrXxx`/`errXxx`；错误类型后缀 `Error`；新代码使用 `xerr.MapErrMsg`。
- [ ] JSON/DB tag 为 snake_case；布尔/时间/金额字段符合 N10；金额单位已声明且换算走 `FenToYuan`。
- [ ] command/entity/model/test/mock 后缀符合 N11；command 注册常量无多余 `Command` 后缀。
- [ ] 导入按 gci 分组；别名仅在有冲突/歧义时使用；`liberror`/`xerr` 正确。
- [ ] 日志 key 经 `BuildLogKey` 拼接，值以大写字母开头、仅含大写字母/数字/下划线。
- [ ] 未因风格批量改名已发布 API/JSON/DB tag；重命名已单独评估兼容性。

## 9. 参考来源

- Go Code Review Comments：<https://go.dev/wiki/CodeReviewComments>
- Google Go Style Decisions：<https://google.github.io/styleguide/go/decisions>
- Uber Go Style Guide：<https://github.com/uber-go/guide/blob/master/style.md>
- Effective Go：<https://go.dev/doc/effective_go>
- 团队既有约定：`go-lib/CLAUDE.md`、`api/CLAUDE.md` 第 3 节“命名规范”
- 通用惯用法来源：`everything-claude-code:golang-patterns`（本模板第 7 节给出吸收/不吸收结论）
</content>
</Write>
