# Golang 并发安全规范

## GO-CONC-001: Goroutine 泄漏防护

**规则描述**: 所有 goroutine 必须有退出机制，禁止创建无退出条件的 goroutine。优先使用 `context.Context` 传递取消信号。

**检查要点**:
- ❌ goroutine 中无退出条件 (`for {}` 无 `break`/`return`)
- ❌ 缺少 `context.Context` 传播
- ❌ channel 只发送不关闭，消费方永远阻塞
- ✅ 使用 `ctx.Done()` 作为退出信号
- ✅ 使用 `select` 监听多个 channel 含退出信号
- ✅ 启动 goroutine 的函数同步返回前确保 goroutine 已退出或可退出

**严重级别**: 🔴 Critical (资源泄漏/内存泄漏)

**正例**:
```go
func ProcessStream(ctx context.Context, ch <-chan Event) {
    for {
        select {
        case event, ok := <-ch:
            if !ok {
                return
            }
            handle(event)
        case <-ctx.Done():
            return // 收到取消信号，退出
        }
    }
}
```

**反例**:
```go
func ProcessStream(ch <-chan Event) {
    go func() {
        for {
            event := <-ch // 如果 ch 永远不关闭，goroutine 泄漏
            handle(event)
        }
    }()
}
```

---

## GO-CONC-002: Context 传播规范

**规则描述**: `context.Context` 必须作为函数第一个参数传递，名称统一为 `ctx`。禁止将 Context 放入结构体。

**检查要点**:
- ❌ 函数签名中 `ctx` 不在第一个参数位置
- ❌ 将 `context.Context` 嵌入结构体
- ❌ 传递 `context.Background()` 替代上游 `ctx`（除非是入口函数）
- ❌ 不传递 ctx 导致下游无法取消
- ✅ `ctx context.Context` 作为第一个参数
- ✅ 使用上游传入的 ctx
- ✅ 入口函数使用 `context.Background()` 或 `context.TODO()`

**严重级别**: 🟡 Suggestion (影响可取消性和超时控制)

**正例**:
```go
func GetUser(ctx context.Context, id int64) (*User, error) {
    return db.WithContext(ctx).Where("id = ?", id).First(&User{})
}

type UserService struct {
    repo UserRepository
    // 不包含 ctx 字段
}
```

**反例**:
```go
func GetUser(id int64) (*User, error) {
    ctx := context.Background() // 忽略上游的取消信号
    return db.WithContext(ctx).Where("id = ?", id).First(&User{})
}

type UserService struct {
    ctx  context.Context // 不要嵌入 Context
    repo UserRepository
}
```

---

## GO-CONC-003: Mutex 使用规范

**规则描述**: 使用 `sync.Mutex`/`sync.RWMutex` 保护共享状态时，必须使用 `defer mu.Unlock()` 确保释放。

**检查要点**:
- ❌ 加锁后未使用 `defer` 释放（提前 return 可能漏 Unlock）
- ❌ 读多写少场景使用 `sync.Mutex` 而非 `sync.RWMutex`
- ❌ 包含 `sync.Mutex` 的结构体使用值接收器
- ✅ `mu.Lock(); defer mu.Unlock()` 模式
- ✅ 读场景用 `mu.RLock(); defer mu.RUnlock()`
- ✅ 包含 Mutex 的结构体必须使用指针接收器

**严重级别**: 🔴 Critical (死锁/data race)

**正例**:
```go
type Cache struct {
    mu    sync.RWMutex
    items map[string]string
}

func (c *Cache) Get(key string) (string, bool) {
    c.mu.RLock()
    defer c.mu.RUnlock()
    val, ok := c.items[key]
    return val, ok
}

func (c *Cache) Set(key, val string) {
    c.mu.Lock()
    defer c.mu.Unlock()
    c.items[key] = val
}
```

**反例**:
```go
type Cache struct {
    mu    sync.Mutex
    items map[string]string
}

func (c *Cache) Get(key string) (string, bool) {
    c.mu.Lock()         // 读场景应使用 RLock
    val, ok := c.items[key]
    c.mu.Unlock()       // 未使用 defer，中间 return 会漏 Unlock
    return val, ok
}
```

---

## GO-CONC-004: Channel 使用规范

**规则描述**: 发送方负责关闭 channel，接收方使用 `val, ok := <-ch` 判断关闭。无缓冲 channel 需确保收发同步，避免死锁。

**检查要点**:
- ❌ 接收方关闭 channel
- ❌ 关闭已关闭的 channel (panic)
- ❌ 向已关闭的 channel 发送 (panic)
- ❌ 无缓冲 channel 单向使用导致永久阻塞
- ✅ 发送方用 `defer close(ch)` 关闭
- ✅ 使用 `val, ok := <-ch` 检测关闭
- ✅ 无缓冲 channel 确保收发 goroutine 都就绪
- ✅ 需要缓冲时使用 `make(chan T, n)`

**严重级别**: 🔴 Critical (死锁/panic)

**正例**:
```go
func Producer(ctx context.Context) <-chan int {
    ch := make(chan int, 10) // 使用缓冲 channel
    go func() {
        defer close(ch) // 发送方关闭
        for i := 0; ; i++ {
            select {
            case ch <- i:
            case <-ctx.Done():
                return
            }
        }
    }()
    return ch
}

func Consumer(ch <-chan int) {
    for val := range ch { // range 自动检测关闭
        process(val)
    }
}
```

**反例**:
```go
func Producer() <-chan int {
    ch := make(chan int) // 无缓冲，消费者未就绪则死锁
    go func() {
        for i := 0; i < 1000; i++ {
            ch <- i // 如果消费者慢，阻塞
        }
        // 未 close(ch)，消费者 range 永远不结束
    }()
    return ch
}
```

---

## GO-CONC-005: WaitGroup 使用规范

**规则描述**: `sync.WaitGroup` 的 `Add` 必须在 goroutine 启动前调用。Go 1.24+ 项目优先使用 `wg.Go(f)` 替代手写 `Add/Done` 模式。

**检查要点**:
- ❌ 在 goroutine 内部调用 `wg.Add(1)`（可能竞态）
- ❌ 忘记 `defer wg.Done()` 导致 Wait 永远阻塞
- ❌ `Add` 与 `Done` 计数不匹配
- ✅ `wg.Add(1)` 在 `go func()` 之前调用
- ✅ Go 1.24+ 使用 `wg.Go(f)` 封装
- ✅ 确保所有路径都调用 `Done`

**严重级别**: 🔴 Critical (死锁/panic)

**正例 (Go 1.24+)**:
```go
var wg sync.WaitGroup

wg.Go(func() {
    doWork(ctx)
})
wg.Go(func() {
    doOtherWork(ctx)
})
wg.Wait()
```

**正例 (Go 1.23 及以下)**:
```go
var wg sync.WaitGroup

wg.Add(1)
go func() {
    defer wg.Done()
    doWork(ctx)
}()
wg.Add(1)
go func() {
    defer wg.Done()
    doOtherWork(ctx)
}()
wg.Wait()
```

**反例**:
```go
var wg sync.WaitGroup

go func() {
    wg.Add(1) // ❌ 在 goroutine 内 Add，可能 wg.Wait() 先执行完
    defer wg.Done()
    doWork(ctx)
}()
wg.Wait() // 可能直接通过，goroutine 还未 Add
```

---

## GO-CONC-006: Slice/Map 并发安全

**规则描述**: Go 的 slice 和 map 不是并发安全的。多 goroutine 同时读写同一 slice/map 必须加锁或使用 `sync.Map`。

**检查要点**:
- ❌ 多 goroutine 并发 `append` 同一 slice
- ❌ 多 goroutine 并发读写同一 map (fatal error: concurrent map writes)
- ❌ 全局变量 map 无锁保护
- ✅ 使用 `sync.RWMutex` 保护 map
- ✅ 读多写少场景使用 `sync.Map`
- ✅ 每个 goroutine 操作独立的 slice，最后合并

**严重级别**: 🔴 Critical (panic/fatal error)

**正例**:
```go
type SafeMap struct {
    mu sync.RWMutex
    m  map[string]string
}

func (s *SafeMap) Get(key string) (string, bool) {
    s.mu.RLock()
    defer s.mu.RUnlock()
    val, ok := s.m[key]
    return val, ok
}

func (s *SafeMap) Set(key, val string) {
    s.mu.Lock()
    defer s.mu.Unlock()
    s.m[key] = val
}
```

**反例**:
```go
var cache = map[string]string{} // 全局 map 无锁

func SetCache(key, val string) {
    cache[key] = val // ❌ 并发写 panic: concurrent map writes
}
```

---

## GO-CONC-007: defer 在循环中的风险

**规则描述**: 在循环体内使用 `defer` 会导致资源累积到函数返回才释放。对于循环内需要及时释放的资源，应在循环体内直接调用关闭或提取为子函数。

**检查要点**:
- ❌ 循环内 `defer file.Close()` 导致文件描述符累积
- ❌ 循环内 `defer mu.Unlock()` 导致锁持有时间过长
- ✅ 循环内资源在迭代结束前直接关闭
- ✅ 提取循环体为子函数，defer 在子函数内生效

**严重级别**: 🟡 Suggestion (资源泄漏风险)

**正例**:
```go
func ProcessFiles(filenames []string) error {
    for _, name := range filenames {
        if err := processFile(name); err != nil {
            return err
        }
    }
    return nil
}

func processFile(name string) error {
    f, err := os.Open(name)
    if err != nil {
        return err
    }
    defer f.Close() // 子函数返回即释放

    // 处理文件
    return nil
}
```

**反例**:
```go
func ProcessFiles(filenames []string) error {
    for _, name := range filenames {
        f, err := os.Open(name)
        if err != nil {
            return err
        }
        defer f.Close() // ❌ 所有文件描述符累积到函数返回才关闭
        // 处理文件
    }
    return nil
}
```

---

## GO-CONC-008: 共享对象方法内禁止写入接收者字段（并发覆写防护）

**规则描述**: 被 `ServiceContext` 或全局变量持有的对象（如 Model 实例），其方法会被多个 goroutine（HTTP handler）并发调用。此类方法**禁止通过 `c.XXX = ...` 或 `c.SetXXX(...)` 写入接收者的字段**，否则并发请求间会互相覆盖字段值，导致数据错乱。典型模式为「先设置配置再使用配置」的两步操作在并发下非原子。

**检查要点**:
- ❌ 共享 Model 的方法中调用 `c.SetMultiTableConfig(...)` 写入接收者字段，随后读取 `c.MultiTableConfig`（并发下被其他请求覆盖）
- ❌ ServiceContext 持有的对象在 handler 方法中写入 `c.xxx = value`（先写后读非原子）
- ❌ 全局单例在方法内部修改自身字段作为临时状态传递
- ❌ 接收者字段用于存储「请求级」临时数据（如查询条件、分页配置）
- ✅ 将临时配置作为**局部变量**构建，不写入接收者
- ✅ 将配置通过**参数传递**或**返回值**流转，而非挂在共享对象上
- ✅ 若必须使用接收者状态，确保 Model 实例为 **per-request 创建**（非 ServiceContext 级别共享）
- ✅ 使用 `go build -race` / `go test -race` 检测数据竞争

**严重级别**: 🔴 Critical (数据串联/逻辑错乱，难以复现)

**触发场景判定**:

| 条件 | 风险判定 |
|------|---------|
| Model 由 ServiceContext 持有 + 方法内写入接收者字段 | 🔴 Critical（必修复） |
| Model 每次请求 new 实例 + 方法内写入接收者字段 | ✅ 安全（各 goroutine 独立对象） |
| 全局变量/包级变量 + 方法内写入字段 | 🔴 Critical（必修复） |
| sync.Mutex 保护下的读写 | ✅ 安全（但需确认锁粒度） |

**反例 (go-zero 项目中典型错误)**:

```go
// ServiceContext 中持有 accountModel（所有 handler 共享同一实例）
type ServiceContext struct {
    AccountModel model.AccountModel // 单例，被所有 handler 并发访问
}

// ❌ 方法内写入接收者的 MultiTableConfig 字段
func (c *customAccountModel) ListAccountJoinRole(ctx context.Context, params *AccountJoinRoleParams) (*AccountList, error) {
    accountM := &model.BaseModel{Table: `account`, MultiFieldNames: []string{"id", "username"}}
    accountRoleRelM := &model.BaseModel{Table: `account_role_rel`, MultiFieldNames: []string{"account_id", "role_name"}}

    // ❌ 写入共享对象的字段——并发请求会互相覆盖！
    c.SetMultiTableConfig(func(m *model.BaseModel) *model.MultiTableConfig {
        return model.NewMultiTableConfig().
            AddTable("r", accountRoleRelM).
            AddInnerJoin("a", accountM, "r.account_id = a.id")
    })

    // ❌ 读取刚才写入的字段——此时可能已被另一个 goroutine 的 SetMultiTableConfig 覆盖
    table := c.MultiTableConfig.GetTableClause()
    // ...
}
```

**并发覆写时序图**:

```text
Goroutine A (请求 1)         Goroutine B (请求 2)
─────────────────────        ─────────────────────
c.SetMultiTableConfig(configA)
                             c.SetMultiTableConfig(configB)  ← 覆盖 A 的配置
table := c.MultiTableConfig  ← 读到 configB！数据错乱
                             table := c.MultiTableConfig
```

**正例 (使用局部变量)**:

```go
func (c *customAccountModel) ListAccountJoinRole(ctx context.Context, params *AccountJoinRoleParams) (*AccountList, error) {
    accountM := &model.BaseModel{Table: `account`, MultiFieldNames: []string{"id", "username"}}
    accountRoleRelM := &model.BaseModel{Table: `account_role_rel`, MultiFieldNames: []string{"account_id", "role_name"}}

    // ✅ 局部变量构建配置，不写入接收者
    config := model.NewMultiTableConfig().
        AddTable("r", accountRoleRelM).
        AddInnerJoin("a", accountM, "r.account_id = a.id")

    where := model.NewMultiTableWhere().
        Where("r.rel_id", "=", params.RelID).
        Where("r.role_flag", "=", params.RoleFlag)

    // ✅ 将 config 作为参数传递，而非从接收者读取
    whereHolder, vs := model.BuildMultiTableWhereClause(where, config)
    table := config.GetTableClause()

    query := fmt.Sprintf("SELECT %s FROM %s%s ORDER BY id DESC LIMIT %d,%d",
        filterFields, table, whereHolder, offset, pageSize)

    err := c.QueryRowsNoCacheCtx(ctx, &listData, query, vs...)
    // ...
}
```

**正例 (per-request 实例化)**:

```go
// 若框架要求必须写入接收者，则每次请求创建独立实例
func (l *ListAccountLogic) ListAccount(req *types.ListAccountReq) (*types.ListAccountResp, error) {
    // ✅ 每次请求 new 一个独立 Model 实例
    accountModel := model.NewCustomAccountModel(l.svcCtx.DB)
    result, err := accountModel.ListAccountJoinRole(l.ctx, params)
    // ...
}
```

**Code Review 快速判定流程**:

```text
1. 方法接收者是指针类型？ → 继续
2. 方法内是否对 receiver 的字段赋值（c.xxx = / c.SetXxx(...)）？ → 是 → 继续
3. 该对象是否被 ServiceContext / 全局变量 / sync.Once 持有？ → 是 → 🔴 Critical
4. 是否有 Mutex 保护该字段的读写？ → 否 → 🔴 Critical（确认修复）
```

**与其他规则的关系**:
- GO-CONC-003 (Mutex): 本规则侧重「避免写入」，CONC-003 侧重「写入时必须加锁」
- GO-CONC-006 (Slice/Map): 本规则是更高层级的设计问题——共享对象不应有请求级可变状态

---

## 并发安全检查清单

### Goroutine 生命周期
- [ ] 所有 goroutine 有退出机制
- [ ] 使用 `context.Context` 传递取消信号
- [ ] 启动方确保 goroutine 可退出

### Context
- [ ] `ctx context.Context` 作为第一个参数
- [ ] 不将 Context 嵌入结构体
- [ ] 传递上游 ctx 而非 `context.Background()`

### 同步原语
- [ ] Mutex 使用 `defer Unlock()`
- [ ] RWMutex 读操作用 `RLock/RUnlock`
- [ ] 包含 Mutex 的结构体使用指针接收器

### Channel
- [ ] 发送方负责关闭 channel
- [ ] 无缓冲 channel 确保收发同步
- [ ] 使用 `val, ok := <-ch` 或 `range ch` 检测关闭

### WaitGroup
- [ ] `Add` 在 goroutine 启动前调用
- [ ] Go 1.24+ 使用 `wg.Go(f)`
- [ ] `Add` 与 `Done` 计数匹配

### 共享状态
- [ ] 多 goroutine 读写 map/slice 加锁
- [ ] 全局可变状态有同步保护
- [ ] ServiceContext 持有的对象方法内不写入接收者字段
- [ ] 「先写后读」模式已改为局部变量或参数传递
- [ ] 接收者字段无「请求级临时数据」（如查询条件、分页配置）

### defer
- [ ] 循环内不使用 defer
- [ ] 循环体提取为子函数使用 defer

---

## 审查报告示例

```markdown
### 违反 GO-CONC-001: Goroutine 泄漏

**位置**: `service/worker/consumer.go:32`

**问题**: goroutine 缺少退出机制，如果 channel 永远不关闭，goroutine 将永远运行。

**当前代码**:
```go
go func() {
    for {
        msg := <-ch
        process(msg)
    }
}()
```

**风险影响**:
- goroutine 永不退出，持续占用内存
- 服务重启后旧 goroutine 可能行为异常
- **严重级别: 🔴 Critical**

**修复建议**:
```go
go func() {
    for {
        select {
        case msg, ok := <-ch:
            if !ok {
                return
            }
            process(msg)
        case <-ctx.Done():
            return
        }
    }
}()
```

**参考**: 规则 GO-CONC-001
```
