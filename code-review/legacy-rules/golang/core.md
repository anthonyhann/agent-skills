# Golang 核心规范

## GO-CORE-001: 代码直接表达想法

**规则描述**: 编译器不读注释和设计文档,很多工程师亦如此。用代码直接表达想法更加具有确定语义。保持简单和清晰,使逻辑显而易见,移除代码中的晦涩不清。

**检查要点**:
- ❌ 过度使用缩写导致语义不明
- ❌ 变量命名过于简短 (t, x, i 用于非迭代场景)
- ❌ 逻辑复杂但无注释说明
- ✅ 函数名清晰表达意图
- ✅ 变量名具有业务含义

**正例**:
```go
func CalculateTotalPrice(items []Item) float64 {
    total := 0.0
    for _, item := range items {
        total += item.Price * float64(item.Quantity)
    }
    return total
}
```

**反例**:
```go
func calc(i []Item) float64 {
    t := 0.0
    for _, x := range i {
        t += x.P * float64(x.Q)  // P 和 Q 含义不明
    }
    return t
}
```

---

## GO-CORE-002: 不过度设计

**规则描述**: more code、more test、more risk。避免不必要的抽象和复杂性。遵循 YAGNI 原则。

**检查要点**:
- ❌ 为未来需求提前设计抽象层
- ❌ 过多的接口定义但只有单一实现
- ❌ 复杂的设计模式用于简单场景
- ✅ 当前需求的最简实现
- ✅ 只在有多个实现时才抽象接口

**正例**:
```go
func GetUserByID(id int64) (*User, error) {
    return db.Query("SELECT * FROM users WHERE id = ?", id)
}
```

**反例**:
```go
type UserRepository interface {
    GetByID(id int64) (*User, error)
}

type UserRepositoryImpl struct {
    db Database
    cache Cache
    logger Logger
}

func (r *UserRepositoryImpl) GetByID(id int64) (*User, error) {
    // 多层抽象和包装,但只有一个实现
}
```

---

## GO-CORE-003: 尽早捕获错误

**规则描述**: 尽早暴露问题有利于避免诡异的运行时崩溃。广泛使用断言,编译期检查优先于运行时检查。

**检查要点**:
- ❌ 使用 interface{} 延迟类型检查
- ❌ 参数验证放在函数深处
- ❌ 忽略边界条件检查
- ✅ 函数开头进行参数验证
- ✅ 使用具体类型而非 interface{}

**正例**:
```go
func ProcessOrder(orderID int64) error {
    if orderID <= 0 {
        return fmt.Errorf("invalid order ID: %d", orderID)
    }
    // 处理逻辑
    return nil
}
```

**反例**:
```go
func ProcessOrder(orderID interface{}) error {
    id := orderID.(int64) // 可能 panic
    // 处理逻辑
    return nil
}
```

---

## GO-CORE-004: 按一致的风格编码

**规则描述**: 好的编码风格一定是一致的。使用 `gofmt`/`gofumpt` 进行代码格式化。

**检查要点**:
- ❌ 不同文件使用不同命名风格
- ❌ 大括号位置不一致
- ❌ 导入语句未分组
- ✅ 使用 `gofmt` 格式化所有代码
- ✅ 使用 `goimports` 管理导入

**工具检查命令**:
```bash
gofmt -s -w .
goimports -w .
gci write -s standard -s default -s "prefix(github.com/your-org)" .
```

---

## GO-CORE-005: 面向读而非写编程

**规则描述**: 读代码的时间会比写代码多得多,所以编码时优先考虑可读性。

**检查要点**:
- ❌ 过度优化牺牲可读性
- ❌ 使用魔法数字而非常量
- ❌ 复杂的单行表达式
- ✅ 使用有意义的变量名
- ✅ 拆分复杂逻辑为多步骤
- ✅ 添加必要的注释说明

**正例**:
```go
func IsUserActive(user *User) bool {
    return user.Status == StatusActive && 
           user.DeletedAt == nil &&
           user.ExpiredAt.After(time.Now())
}
```

**反例**:
```go
func IsUserActive(u *User) bool {
    return u.Status == 1 && u.DeletedAt == nil && u.ExpiredAt.After(time.Now())
}
```

---

## GO-CORE-006: 空 Slice 声明

**规则描述**: 对于只需声明类型不需分配内存的数据结构如空 slice,使用 `var t []string` 而不是 `[]string{}`。

**检查要点**:
- ❌ 使用 `[]string{}` 声明空 slice
- ✅ 使用 `var users []string` 声明 nil slice
- ✅ nil slice 可用于 `== nil` 判断
- ✅ nil slice 在 JSON 中序列化为 `null`

**正例**:
```go
var users []string // nil slice,未分配内存

if users == nil {
    fmt.Println("slice 未初始化")
}
```

**反例**:
```go
emptyUsers := []string{} // 分配了内存

if emptyUsers == nil {  // 永远为 false
    fmt.Println("这行永远不会执行")
}
```

---

## GO-CORE-007: Slice 判空

**规则描述**: 判断 slice 是否为空,使用 `len()` 而不是 `nil`。

**检查要点**:
- ❌ 使用 `slice == nil` 判空
- ✅ 使用 `len(slice) == 0` 判空
- ✅ `len()` 可以同时处理 nil slice 和空 slice

**正例**:
```go
var users []string

if len(users) == 0 {
    fmt.Println("没有用户数据") // 正确处理 nil 和空 slice
}
```

**反例**:
```go
var users []string

if users == nil {
    fmt.Println("没有用户数据") // 无法处理空 slice
}
```

---

## GO-CORE-008: 随机数生成安全性

**规则描述**: 生成密钥使用 `crypto/rand` 而不是 `math/rand`。

**检查要点**:
- ❌ 使用 `math/rand` 生成密钥或 token
- ❌ 使用时间戳作为随机数种子
- ✅ 使用 `crypto/rand` 生成安全随机数
- ✅ 检查 `rand.Read()` 的错误返回

**正例**:
```go
import "crypto/rand"

func GenerateRandomKey(keyLength int) ([]byte, error) {
    key := make([]byte, keyLength)
    _, err := rand.Read(key)
    if err != nil {
        return nil, fmt.Errorf("生成密钥失败: %v", err)
    }
    return key, nil
}
```

**反例**:
```go
import (
    "math/rand"
    "time"
)

func GenerateRandomKey(keyLength int) []byte {
    rand.Seed(time.Now().UnixNano()) // 不安全
    key := make([]byte, keyLength)
    for i := range key {
        key[i] = byte(rand.Intn(256))
    }
    return key
}
```

---

## GO-CORE-009: 接口实现返回类型

**规则描述**: 实现接口的函数应该返回具体的结构体或指针或 error,避免返回 interface{}。

**检查要点**:
- ❌ 返回 `interface{}`
- ❌ 返回 `any` (Go 1.18+)
- ✅ 返回具体类型或 error
- ✅ 使用类型断言时用 comma-ok 模式

**正例**:
```go
type Reader interface {
    Read() (*Data, error)
}

type FileReader struct{}

func (f *FileReader) Read() (*Data, error) {
    return &Data{}, nil
}
```

**反例**:
```go
type Reader interface {
    Read() interface{} // 返回 interface{} 不够具体
}

type FileReader struct{}

func (f *FileReader) Read() interface{} {
    return &Data{}
}
```

---

## GO-CORE-010: 接收者类型选择

**规则描述**: 选择方法中使用值接收器还是指针接收器。如果拿不定主意,使用指针。包含 `sync.Mutex` 的必须使用指针。

**检查要点**:
- ❌ 包含 Mutex 使用值接收器
- ❌ 需要修改接收者但用值接收器
- ✅ 包含 Mutex 必须用指针接收器
- ✅ 需要修改接收者用指针接收器
- ✅ 小型不变结构可用值接收器

**正例**:
```go
type Counter struct {
    mu    sync.Mutex
    total int
}

func (c *Counter) Inc() { // 必须使用指针
    c.mu.Lock()
    defer c.mu.Unlock()
    c.total++
}
```

**反例**:
```go
type Counter struct {
    mu    sync.Mutex
    total int
}

func (c Counter) Inc() { // 错误: 值接收器会拷贝 Mutex
    c.mu.Lock()
    defer c.mu.Unlock()
    c.total++ // 修改的是拷贝,不是原对象
}
```

---

## GO-CORE-011: Getter 和 Setter 方法

**规则描述**: 获取成员变量的方法需要增加 `Get` 前缀,设置成员变量的方法需要增加 `Set` 前缀。

**检查要点**:
- ❌ Getter 方法缺少 `Get` 前缀
- ❌ Setter 方法缺少 `Set` 前缀
- ✅ Getter 使用 `GetXxx()` 格式
- ✅ Setter 使用 `SetXxx(value)` 格式

**正例**:
```go
type RedisClient struct {
    addr string
}

func (r *RedisClient) GetAddr() string {
    return r.addr
}

func (r *RedisClient) SetAddr(addr string) {
    r.addr = addr
}
```

**反例**:
```go
type RedisClient struct {
    addr string
}

func (r *RedisClient) Addr() string { // 缺少 Get 前缀
    return r.addr
}

func (r *RedisClient) Addr(addr string) { // 缺少 Set 前缀
    r.addr = addr
}
```

---

## GO-CORE-012: 禁止深层嵌套控制流

**规则描述**: `if/else/for/foreach-like(range)/switch` 嵌套层级不得超过 3 层。超过阈值会显著降低可读性并增加逻辑漏洞风险,应使用卫语句、函数拆分或策略映射重构。

**检查要点**:
- ❌ 连续多层 `if-else` + `for range` 嵌套
- ❌ 在循环内部继续嵌套分支并执行核心业务逻辑
- ❌ 单个函数承担过多分支路径
- ✅ 使用早返回 (guard clause) 降低缩进层级
- ✅ 将复杂分支拆分为独立函数
- ✅ 使用 map/策略模式替代超长条件链

**正例**:
```go
func HandleOrder(order *Order) error {
    if order == nil {
        return errors.New("order is nil")
    }

    if !order.IsPaid {
        return errors.New("order not paid")
    }

    return processPaidOrder(order)
}

func processPaidOrder(order *Order) error {
    for _, item := range order.Items {
        if item.Quantity <= 0 {
            return fmt.Errorf("invalid quantity: %d", item.Quantity)
        }
        // 业务处理
    }
    return nil
}
```

**反例**:
```go
func HandleOrder(order *Order) error {
    if order != nil {
        if order.IsPaid {
            for _, item := range order.Items {
                if item.Quantity > 0 {
                    if item.Stock > item.Quantity {
                        // 五层嵌套,可读性差且容易漏掉分支
                    }
                }
            }
        }
    }
    return nil
}
```

---

## GO-CORE-013: 废弃代码必须标注 @deprecated

**规则描述**: 暂时保留的废弃函数、方法或结构体必须添加 `@deprecated` 标记,并说明替代方案、迁移方式和计划移除时间。无保留价值的废弃代码应直接删除。

**检查要点**:
- ❌ 已废弃接口仍在使用但无任何标记
- ❌ 仅标注“废弃”但无替代方案或迁移提示
- ❌ 长期保留死代码且未说明移除计划
- ✅ 注释中包含 `@deprecated` + 替代 API
- ✅ 明确迁移建议和预期下线时间
- ✅ 仅在兼容窗口内保留废弃实现

**正例**:
```go
// @deprecated 请使用 CreateOrderV2。旧接口将在 2026-06-30 移除。
// 迁移提示: 将 caller 中的 promo 字段改为 promotions 列表。
func CreateOrderV1(req *CreateOrderReq) (*Order, error) {
    return nil, errors.New("deprecated api")
}
```

**反例**:
```go
// 老接口,先留着
func CreateOrderV1(req *CreateOrderReq) (*Order, error) {
    // ...
}
```

---

## GO-CORE-014: 使用 sync.WaitGroup.Go 封装 goroutine

**规则描述**: 在 Go 1.24+ 中,`sync.WaitGroup` 新增了 `Go` 方法,等价于常见的 `Add(1) + go func() { defer Done(); f() }()` 模式。对于需要配合 `WaitGroup` 管理生命周期的 goroutine,优先使用 `wg.Go(f)` 封装,可以减少遗漏 `Add/Done` 导致的死锁和资源泄漏风险,让并发意图更清晰。

**说明摘录** (来自标准库注释,节选):

```go
// Go calls f in a new goroutine and adds that task to the [WaitGroup].
// When f returns, the task is removed from the WaitGroup.
//
// The function f must not panic.
func (wg *WaitGroup) Go(f func()) {
    wg.Add(1)
    go func() {
        defer wg.Done()
        f()
    }()
}
```

**检查要点**:
- ❌ 在使用 `sync.WaitGroup` 的同时,手动书写下面模式且 Go 版本已升级到 1.24+:
  - `wg.Add(1); go func() { defer wg.Done(); doSomething() }()`
- ❌ 多处重复出现手写 `Add/Done` 模式,易出现忘记 `Done`、`Add` 时机错误等问题
- ✅ 对于无返回值、只需要执行任务的 goroutine,优先将逻辑封装为 `func()`,使用 `wg.Go(f)`
- ✅ 若任务可能 panic,在传入 `wg.Go` 前自行包装恢复逻辑,确保 `f` 本身不 panic

**严重级别**: 🟡 Suggestion (建议改进,提升并发安全性与可读性)

**正例**(Go 1.24+ 项目):

```go
var wg sync.WaitGroup

wg.Go(func() {
    doWork(ctx)
})

wg.Go(func() {
    if err := handleTask(ctx); err != nil {
        log.Printf("handle task failed: %v", err)
    }
})

wg.Wait()
```

**在需要统一 panic 恢复时的正例**:

```go
func safe(f func()) func() {
    return func() {
        defer func() {
            if r := recover(); r != nil {
                log.Printf("goroutine panic recovered: %v", r)
            }
        }()
        f()
    }
}

var wg sync.WaitGroup
wg.Go(safe(func() {
    doWork(ctx)
}))
wg.Wait()
```

**反例**(在已经使用 Go 1.24+ 时仍手写模式):

```go
var wg sync.WaitGroup

wg.Add(1)
go func() {
    defer wg.Done()
    doWork(ctx) // 模式重复手写,未来维护时容易遗漏 Done 或错误调整 Add 时机
}()

wg.Wait()
```

---

## GO-CORE-015: 禁止修改 validate:"required" 标记的结构体指针入参字段

**规则描述**: 当函数接收带有 `validate:"required"` 等校验标签的结构体指针参数时,**禁止**在函数内部直接修改该指针入参的字段。在 HTTP/RPC 并发请求处理链路中,框架可能将同一请求对象分发给多个 goroutine,直接修改入参字段会产生隐式副作用和 data race,导致程序发生 panic 故障。若业务确需覆盖修改,必须使用局部变量承接或加并发锁保护。同时,若已声明局部变量赋值,后续逻辑却绕过该变量直接操作原对象,应消除冗余变量,保持数据流一致。

**严重级别**: 🔴 Critical (并发安全 / panic 风险)

**检查要点**:
- ❌ 函数内部直接对 `validate:"required"` 入参指针的字段进行赋值 (`in.Field = value`)
- ❌ 已声明局部变量但后续逻辑绕过它,直接读写原入参字段,导致数据流不一致
- ❌ 并发请求场景下修改共享的请求结构体字段,未使用任何同步原语
- ✅ 使用局部变量承接入参字段值,所有后续逻辑统一使用局部变量
- ✅ 若业务确需修改入参字段,使用 `sync.Mutex` 或 `sync.RWMutex` 保护写操作
- ✅ 对于需要传递修改后值的场景,构造新的结构体而非修改原入参

**正例 1** (局部变量承接,不修改入参):
```go
// ListOrders 查询订单列表
// in 是带 validate:"required" 的请求结构体指针,不可修改
func (l *ListOrdersLogic) ListOrders(in *types.ListOrdersReq) (*types.ListOrdersResp, error) {
    where := l.svcCtx.DB.Model(&model.Order{})

    channelTag := in.ChannelTag
    if channelTag == "" && in.Source != "" {
        channelTag = in.Source // 仅修改局部变量,不触碰入参
    }
    if channelTag != "" {
        where = where.Where("channel_tag = ?", channelTag) // 统一使用局部变量
    }

    // ...
    return resp, nil
}
```

**正例 2** (业务确需修改入参时,使用并发锁保护):
```go
type SafeReq struct {
    mu  sync.Mutex
    Req *types.CreateOrderReq
}

func (s *SafeReq) SetChannelTag(tag string) {
    s.mu.Lock()
    defer s.mu.Unlock()
    s.Req.ChannelTag = tag
}

func (s *SafeReq) GetChannelTag() string {
    s.mu.Lock()
    defer s.mu.Unlock()
    return s.Req.ChannelTag
}
```

**反例 1** (修改入参字段 + 冗余局部变量):
```go
func (l *ListOrdersLogic) ListOrders(in *types.ListOrdersReq) (*types.ListOrdersResp, error) {
    where := l.svcCtx.DB.Model(&model.Order{})

    channelTag := in.ChannelTag          // 声明了局部变量
    if channelTag == "" && in.Source != "" {
        in.ChannelTag = in.Source         // BUG: 直接修改入参字段,并发下 data race
    }
    if in.ChannelTag != "" {              // 绕过局部变量,直接读原对象
        where = where.Where("channel_tag = ?", in.ChannelTag)
    }
    // channelTag 变量被创建后从未被真正使用,冗余且误导

    // ...
    return resp, nil
}
```

**反例 2** (无锁修改入参字段,并发请求触发 panic):
```go
// 多个 goroutine 可能并发调用此函数,共享同一 in 对象
func ProcessRequest(in *types.BatchReq) error {
    if in.Limit == 0 {
        in.Limit = 100    // 并发写: 多个 goroutine 同时修改,触发 data race → panic
    }
    if in.Offset < 0 {
        in.Offset = 0     // 同上
    }
    return doQuery(in)
}

// 正确做法: 使用局部变量
func ProcessRequest(in *types.BatchReq) error {
    limit := in.Limit
    if limit == 0 {
        limit = 100
    }
    offset := in.Offset
    if offset < 0 {
        offset = 0
    }
    return doQueryWithParams(limit, offset)
}
```

---

## GO-CORE-016: Context First 参数规范

**规则描述**: 函数需要 `context.Context` 时，`ctx` 必须作为第一个参数。这是 Go 社区的核心约定，确保超时和取消信号能在调用链中传播。

**检查要点**:
- ❌ `ctx` 不在第一个参数位置
- ❌ 函数签名中 `ctx` 放在 `req` 之后
- ✅ `func Xxx(ctx context.Context, req *XxxReq) (*XxxResp, error)`
- ✅ 即使当前不需要超时，也为未来预留 ctx 参数位

**严重级别**: 🟡 Suggestion (违反 Go 惯例)

**正例**:
```go
func GetUser(ctx context.Context, id int64) (*User, error) {
    return db.WithContext(ctx).Where("id = ?", id).First(&User{})
}
```

**反例**:
```go
func GetUser(id int64, ctx context.Context) (*User, error) {
    // ctx 不在第一个位置
}

func GetUser(id int64) (*User, error) {
    // 缺少 ctx，无法传递超时/取消
}
```

---

## GO-CORE-017: Slice 预分配

**规则描述**: 已知 slice 最终大小或可估算大小时，使用 `make([]T, 0, cap)` 预分配容量，避免 append 引发多次扩容和内存拷贝。

**检查要点**:
- ❌ 循环中 `append` 到未预分配的 slice，且已知目标大小
- ❌ 从其他集合转换时未预分配
- ✅ 已知大小时 `make([]T, 0, len(src))`
- ✅ 可估算时 `make([]T, 0, estimatedCap)`

**严重级别**: 🟡 Suggestion (性能)

**正例**:
```go
ids := make([]int64, 0, len(orders))
for _, order := range orders {
    ids = append(ids, order.UserID)
}
```

**反例**:
```go
var ids []int64 // 未预分配，append 可能多次扩容
for _, order := range orders {
    ids = append(ids, order.UserID)
}
```

---

## GO-CORE-018: 字符串拼接使用 strings.Builder

**规则描述**: 循环中拼接字符串使用 `strings.Builder`，避免 `+=` 拼接导致 O(n²) 时间复杂度。

**检查要点**:
- ❌ 循环中 `s += "xxx"` 拼接
- ❌ 循环中 `fmt.Sprintf` 拼接长字符串
- ✅ 使用 `var builder strings.Builder`
- ✅ 使用 `builder.WriteString()`

**严重级别**: 🟡 Suggestion (性能)

**正例**:
```go
func BuildQuery(conditions []string) string {
    var builder strings.Builder
    builder.WriteString("SELECT * FROM users WHERE ")
    for i, cond := range conditions {
        if i > 0 {
            builder.WriteString(" AND ")
        }
        builder.WriteString(cond)
    }
    return builder.String()
}
```

**反例**:
```go
func BuildQuery(conditions []string) string {
    query := "SELECT * FROM users WHERE "
    for i, cond := range conditions {
        if i > 0 {
            query += " AND " // 每次都创建新字符串，O(n²)
        }
        query += cond
    }
    return query
}
```

---

## GO-CORE-019: Path Traversal 防护

**规则描述**: 处理用户提供的文件路径时，必须使用 `filepath.Clean` 清理路径并验证不超出预期目录。

**检查要点**:
- ❌ 直接使用用户输入拼接到文件路径
- ❌ 未检查路径是否包含 `..`
- ✅ `filepath.Clean(userPath)` 清理路径
- ✅ `strings.HasPrefix(cleaned, allowedPrefix)` 验证路径前缀
- ✅ 使用白名单限制可访问目录

**严重级别**: 🔴 Critical (安全漏洞)

**正例**:
```go
func ReadUserFile(userPath string) ([]byte, error) {
    baseDir := "/var/app/data"
    cleaned := filepath.Clean(filepath.Join(baseDir, userPath))
    
    // 验证路径未超出 baseDir
    if !strings.HasPrefix(cleaned, baseDir+string(os.PathSeparator)) {
        return nil, fmt.Errorf("path traversal detected")
    }
    
    return os.ReadFile(cleaned)
}
```

**反例**:
```go
func ReadUserFile(userPath string) ([]byte, error) {
    // 直接拼接用户输入，可能传入 "../../../etc/passwd"
    return os.ReadFile("/var/app/data/" + userPath)
}
```

---

## 审查建议

当发现违反核心规范的代码时:

1. **明确指出违反的规则编号** (如 GO-CORE-001)
2. **引用正例和反例对比**
3. **说明影响** (可读性/性能/安全性)
4. **提供具体修复建议**

**报告格式示例**:
```markdown
### 违反 GO-CORE-001: 变量命名不清晰

**位置**: `service/api/handler/order.go:45`

**问题**: 使用了过度缩写的变量名,导致代码意图不明确。

**当前代码**:
```go
func proc(o *Ord) err {
    t := o.Amt * o.Qty
    return db.Save(t)
}
```

**建议修改**:
```go
func ProcessOrder(order *Order) error {
    totalAmount := order.Amount * order.Quantity
    return db.Save(totalAmount)
}
```

**参考**: 规则 GO-CORE-001
```
