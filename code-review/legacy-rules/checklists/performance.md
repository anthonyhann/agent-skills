# 性能问题检测清单

## 🎯 检测目标

识别可能导致系统性能下降、响应缓慢、资源耗尽的代码模式和实践。

---

## 🗄️ 数据库性能问题

### PERF-DB-001: N+1 查询问题
**检查要点**:
- 循环中执行数据库查询
- 关联数据未使用 JOIN 或预加载
- 导致大量数据库往返

**严重级别**: 🔴 Critical (高并发场景)

**检测场景**:
```go
// ❌ 严重性能问题: N+1 查询
func GetOrdersWithUsers(orderIDs []int64) ([]*OrderWithUser, error) {
    orders, _ := orderModel.FindMany(orderIDs)
    var result []*OrderWithUser
    for _, order := range orders {
        // 循环中查询,N+1 问题
        user, _ := userModel.FindOne(order.UserID)
        result = append(result, &OrderWithUser{
            Order: order,
            User:  user,
        })
    }
    return result, nil
}

// ✅ 优化: 批量查询
func GetOrdersWithUsers(orderIDs []int64) ([]*OrderWithUser, error) {
    orders, _ := orderModel.FindMany(orderIDs)
    
    // 收集所有用户ID
    userIDs := make([]int64, 0, len(orders))
    for _, order := range orders {
        userIDs = append(userIDs, order.UserID)
    }
    
    // 批量查询用户
    users, _ := userModel.FindMany(userIDs)
    userMap := make(map[int64]*User)
    for _, user := range users {
        userMap[user.ID] = user
    }
    
    // 组装结果
    var result []*OrderWithUser
    for _, order := range orders {
        result = append(result, &OrderWithUser{
            Order: order,
            User:  userMap[order.UserID],
        })
    }
    return result, nil
}
```

**性能影响**:
- 100 个订单需要执行 101 次查询 (1次查订单 + 100次查用户)
- 优化后只需 2 次查询
- **响应时间减少 90% 以上**

**Benchmark 建议**:
```go
func BenchmarkGetOrdersWithUsers(b *testing.B) {
    orderIDs := []int64{1, 2, 3, ..., 100}
    b.ResetTimer()
    for i := 0; i < b.N; i++ {
        GetOrdersWithUsers(orderIDs)
    }
}
```

---

### PERF-DB-002: 缺少索引
**检查要点**:
- WHERE 条件字段未建索引
- 排序字段未建索引
- JOIN 字段未建索引

**严重级别**: 🔴 Critical

**检测场景**:
```sql
-- ❌ 全表扫描,性能极差
SELECT * FROM orders 
WHERE user_id = 123 
  AND status = 'pending' 
ORDER BY created_at DESC 
LIMIT 20;

-- ✅ 添加复合索引
CREATE INDEX idx_orders_user_status_created 
ON orders(user_id, status, created_at DESC);
```

**性能影响**:
- 无索引: 10万条记录扫描耗时 500ms+
- 有索引: 查询耗时 < 10ms
- **性能提升 50 倍以上**

---

### PERF-DB-003: SELECT * 查询
**检查要点**:
- 使用 `SELECT *` 查询所有字段
- 只需要部分字段却查询全部
- 传输大量不必要的数据

**严重级别**: 🟡 Suggestion

**检测场景**:
```go
// ❌ 查询所有字段,包括大文本字段
orders, _ := db.Query("SELECT * FROM orders WHERE user_id = ?", userID)

// ✅ 只查询需要的字段
orders, _ := db.Query(`
    SELECT id, order_no, amount, status, created_at 
    FROM orders 
    WHERE user_id = ?
`, userID)
```

**性能影响**:
- 减少网络传输量
- 减少内存占用
- 提升查询速度 10-30%

---

### PERF-DB-004: 大事务
**检查要点**:
- 事务持续时间过长
- 事务中包含网络请求
- 事务锁定大量数据

**严重级别**: 🔴 Critical

**检测场景**:
```go
// ❌ 大事务,锁定时间过长
func ProcessOrders(orderIDs []int64) error {
    return db.Transaction(func(tx *sql.Tx) error {
        for _, orderID := range orderIDs {
            order, _ := getOrder(tx, orderID)
            
            // ❌ 事务中调用外部服务
            err := sendEmailNotification(order.UserEmail)
            if err != nil {
                return err
            }
            
            updateOrderStatus(tx, orderID, "processed")
        }
        return nil
    })
}

// ✅ 缩小事务范围
func ProcessOrders(orderIDs []int64) error {
    var orders []*Order
    
    // 事务只包含数据库操作
    err := db.Transaction(func(tx *sql.Tx) error {
        for _, orderID := range orderIDs {
            order, _ := getOrder(tx, orderID)
            orders = append(orders, order)
            updateOrderStatus(tx, orderID, "processing")
        }
        return nil
    })
    
    // 事务外发送通知
    for _, order := range orders {
        go sendEmailNotification(order.UserEmail)
    }
    
    return err
}
```

**性能影响**:
- 减少锁持有时间
- 降低死锁概率
- 提升并发处理能力

---

## 🔄 循环与迭代问题

### PERF-LOOP-001: 循环中调用外部服务
**检查要点**:
- 循环中发起 HTTP 请求
- 循环中调用 RPC 服务
- 导致性能线性下降

**严重级别**: 🔴 Critical

**检测场景**:
```go
// ❌ 循环中调用 RPC,性能极差
func GetUserProfiles(userIDs []int64) ([]*Profile, error) {
    var profiles []*Profile
    for _, userID := range userIDs {
        // 每次循环都发起 RPC 调用
        profile, err := userRpc.GetProfile(ctx, userID)
        if err != nil {
            continue
        }
        profiles = append(profiles, profile)
    }
    return profiles, nil
}

// ✅ 使用批量接口
func GetUserProfiles(userIDs []int64) ([]*Profile, error) {
    // 一次性获取所有用户资料
    return userRpc.BatchGetProfiles(ctx, userIDs)
}
```

**性能影响**:
- 100 个用户: 100 次 RPC 调用,耗时 5000ms+
- 批量接口: 1 次 RPC 调用,耗时 50ms
- **性能提升 100 倍**

---

### PERF-LOOP-002: 重复计算
**检查要点**:
- 循环中重复计算相同值
- 未缓存计算结果
- 不变量在循环内计算

**严重级别**: 🟡 Suggestion

**检测场景**:
```php
// ❌ 循环中重复计算
foreach ($orders as $order) {
    // strlen() 每次循环都执行
    if (strlen($config->get('api.key')) > 0) {
        processOrder($order);
    }
}

// ✅ 提取循环不变量
$apiKey = $config->get('api.key');
$hasApiKey = strlen($apiKey) > 0;

foreach ($orders as $order) {
    if ($hasApiKey) {
        processOrder($order);
    }
}
```

---

### PERF-LOOP-003: 字符串拼接
**检查要点**:
- 循环中使用 `+` 或 `.` 拼接字符串
- 每次拼接创建新字符串对象
- 导致大量内存分配

**严重级别**: 🟡 Suggestion

**检测场景**:
```go
// ❌ 循环中拼接字符串
func BuildHTML(items []string) string {
    html := "<ul>"
    for _, item := range items {
        html += "<li>" + item + "</li>" // 每次都创建新字符串
    }
    html += "</ul>"
    return html
}

// ✅ 使用 strings.Builder
func BuildHTML(items []string) string {
    var builder strings.Builder
    builder.WriteString("<ul>")
    for _, item := range items {
        builder.WriteString("<li>")
        builder.WriteString(item)
        builder.WriteString("</li>")
    }
    builder.WriteString("</ul>")
    return builder.String()
}
```

**性能影响**:
- 1000 个元素: 时间复杂度 O(n²) vs O(n)
- 内存分配减少 90%

---

## 🚀 并发与 Goroutine 问题

### PERF-CONC-001: 无限制创建 Goroutine
**检查要点**:
- 循环中无限制创建 goroutine
- 未使用 worker pool
- 可能导致 OOM

**严重级别**: 🔴 Critical

**检测场景**:
```go
// ❌ 无限制创建 goroutine
func ProcessItems(items []Item) {
    for _, item := range items {
        go processItem(item) // 10万个元素 = 10万个 goroutine
    }
}

// ✅ 使用 worker pool
func ProcessItems(items []Item) {
    runner := threading.NewTaskRunner(100) // 限制 100 并发
    for _, item := range items {
        item := item
        runner.Schedule(func() {
            processItem(item)
        })
    }
    runner.Wait()
}
```

**性能影响**:
- 10万 goroutine 占用内存 2GB+
- 100 goroutine 占用内存 < 10MB
- **内存占用减少 99%**

---

### PERF-CONC-002: Channel 阻塞
**检查要点**:
- 使用无缓冲 channel 导致阻塞
- Channel 容量设置不合理
- 死锁风险

**严重级别**: 🟡 Suggestion

**检测场景**:
```go
// ❌ 无缓冲 channel,容易阻塞
func Producer() chan int {
    ch := make(chan int) // 无缓冲
    go func() {
        for i := 0; i < 1000; i++ {
            ch <- i // 如果消费者慢,会阻塞
        }
        close(ch)
    }()
    return ch
}

// ✅ 使用缓冲 channel
func Producer() chan int {
    ch := make(chan int, 100) // 缓冲 100
    go func() {
        for i := 0; i < 1000; i++ {
            ch <- i // 缓冲未满不会阻塞
        }
        close(ch)
    }()
    return ch
}
```

---

## 💾 内存使用问题

### PERF-MEM-001: 大对象频繁分配
**检查要点**:
- 循环中分配大对象
- 未使用对象池
- GC 压力大

**严重级别**: 🟡 Suggestion

**检测场景**:
```go
// ❌ 频繁分配大 buffer
func ProcessRequests(requests []*Request) {
    for _, req := range requests {
        buf := make([]byte, 1024*1024) // 每次分配 1MB
        process(req, buf)
    }
}

// ✅ 使用 sync.Pool 复用 buffer
var bufferPool = sync.Pool{
    New: func() interface{} {
        return make([]byte, 1024*1024)
    },
}

func ProcessRequests(requests []*Request) {
    for _, req := range requests {
        buf := bufferPool.Get().([]byte)
        process(req, buf)
        bufferPool.Put(buf) // 归还到池中
    }
}
```

**性能影响**:
- 减少 GC 压力
- 减少内存分配
- 提升吞吐量 20-50%

---

### PERF-MEM-002: 内存泄漏
**检查要点**:
- Goroutine 泄漏
- 大对象未释放
- 全局变量无限增长

**严重级别**: 🔴 Critical

**检测场景**:
```go
// ❌ Goroutine 泄漏
func StartWorker() {
    ch := make(chan int)
    go func() {
        for {
            select {
            case n := <-ch:
                process(n)
            // 缺少退出机制,goroutine 永远不会结束
            }
        }
    }()
}

// ✅ 提供退出机制
func StartWorker(ctx context.Context) {
    ch := make(chan int)
    go func() {
        for {
            select {
            case n := <-ch:
                process(n)
            case <-ctx.Done():
                return // 可以退出
            }
        }
    }()
}
```

---

## 🌐 网络与 I/O 问题

### PERF-IO-001: 同步阻塞调用
**检查要点**:
- 串行调用多个服务
- 未使用并发调用
- 响应时间累加

**严重级别**: 🔴 Critical

**检测场景**:
```go
// ❌ 串行调用,响应时间累加
func GetDashboard(userID int64) (*Dashboard, error) {
    user, _ := userRpc.GetUser(ctx, userID)           // 100ms
    orders, _ := orderRpc.GetOrders(ctx, userID)      // 150ms
    points, _ := pointRpc.GetPoints(ctx, userID)      // 80ms
    // 总耗时: 330ms
    
    return &Dashboard{User: user, Orders: orders, Points: points}, nil
}

// ✅ 并发调用
func GetDashboard(userID int64) (*Dashboard, error) {
    var user *User
    var orders []*Order
    var points int64
    var wg sync.WaitGroup
    
    wg.Add(3)
    go func() {
        defer wg.Done()
        user, _ = userRpc.GetUser(ctx, userID)
    }()
    go func() {
        defer wg.Done()
        orders, _ = orderRpc.GetOrders(ctx, userID)
    }()
    go func() {
        defer wg.Done()
        points, _ = pointRpc.GetPoints(ctx, userID)
    }()
    
    wg.Wait()
    // 总耗时: max(100ms, 150ms, 80ms) = 150ms
    
    return &Dashboard{User: user, Orders: orders, Points: points}, nil
}
```

**性能影响**:
- 响应时间从 330ms 降至 150ms
- **性能提升 54%**

---

### PERF-IO-002: 缺少连接池
**检查要点**:
- 每次请求创建新连接
- 未复用连接
- 连接建立开销大

**严重级别**: 🔴 Critical

**检测场景**:
```go
// ❌ 每次都创建新连接
func QueryUser(userID int64) (*User, error) {
    db, _ := sql.Open("mysql", dsn) // 每次都创建连接
    defer db.Close()
    
    var user User
    err := db.QueryRow("SELECT * FROM users WHERE id = ?", userID).Scan(&user)
    return &user, err
}

// ✅ 使用连接池
var db *sql.DB // 全局连接池

func init() {
    db, _ = sql.Open("mysql", dsn)
    db.SetMaxOpenConns(100)
    db.SetMaxIdleConns(10)
}

func QueryUser(userID int64) (*User, error) {
    var user User
    err := db.QueryRow("SELECT * FROM users WHERE id = ?", userID).Scan(&user)
    return &user, err
}
```

**性能影响**:
- 连接建立耗时从 50ms 降至 0ms
- 吞吐量提升 10 倍以上

---

## 🎨 算法与数据结构问题

### PERF-ALGO-001: 低效算法
**检查要点**:
- 使用 O(n²) 算法
- 未使用合适的数据结构
- 可以优化为 O(n) 或 O(log n)

**严重级别**: 🟡 Suggestion

**检测场景**:
```go
// ❌ O(n²) 算法查找重复
func FindDuplicates(items []string) []string {
    var duplicates []string
    for i := 0; i < len(items); i++ {
        for j := i + 1; j < len(items); j++ {
            if items[i] == items[j] {
                duplicates = append(duplicates, items[i])
                break
            }
        }
    }
    return duplicates
}

// ✅ O(n) 算法使用 map
func FindDuplicates(items []string) []string {
    seen := make(map[string]bool)
    duplicateSet := make(map[string]bool)
    
    for _, item := range items {
        if seen[item] {
            duplicateSet[item] = true
        } else {
            seen[item] = true
        }
    }
    
    var duplicates []string
    for item := range duplicateSet {
        duplicates = append(duplicates, item)
    }
    return duplicates
}
```

**性能影响**:
- 1万条数据: O(n²) = 1亿次操作 vs O(n) = 1万次操作
- **性能提升 10000 倍**

---

## 📊 性能问题报告模板

```markdown
### 性能问题 #1: [问题标题]

**问题类型**: [N+1查询/循环调用/算法效率/内存泄漏]

**严重级别**: 🔴 Critical / 🟡 Suggestion

**位置**: `文件路径:行号`

**问题描述**:
[详细描述性能问题]

**当前实现**:
```[language]
[有性能问题的代码]
```

**性能分析**:
- **时间复杂度**: O(?)
- **空间复杂度**: O(?)
- **预期耗时**: [在典型数据量下的耗时]
- **资源占用**: [内存/CPU/网络]

**性能影响**:
- **影响场景**: [高并发/大数据量/关键路径]
- **用户体验**: [页面卡顿/超时/失败]
- **系统影响**: [资源耗尽/雪崩/服务降级]

**优化方案**:
```[language]
[优化后的代码,附带注释说明]
```

**优化效果**:
- **响应时间**: [优化前] → [优化后]
- **资源占用**: [优化前] → [优化后]
- **性能提升**: [xx%]

**Benchmark 建议**:
```[language]
[性能测试代码示例]
```

**验证方法**:
- [ ] 压力测试
- [ ] 性能对比测试
- [ ] 资源监控

**参考规则**: PERF-XXX-001
```

---

## 🔧 性能优化工具

### Golang
- `pprof`: CPU 和内存分析
- `trace`: 执行追踪
- `go test -bench`: 基准测试
- `go-wrk`: HTTP 压测

### PHP
- `Xdebug`: 性能分析
- `Blackfire`: APM 工具
- `ab`, `siege`: HTTP 压测

### 通用
- `top`, `htop`: 系统资源监控
- `iotop`: I/O 监控
- MySQL `EXPLAIN`: 查询分析

---

## 🎯 优化优先级

1. **立即优化** (响应时间 > 1s):
   - N+1 查询
   - 循环中的 RPC 调用
   - 无限制 goroutine 创建
   - 内存泄漏

2. **近期优化** (响应时间 200ms-1s):
   - 缺少索引
   - 串行调用改并发
   - 算法优化

3. **长期优化** (响应时间 < 200ms):
   - 字符串拼接
   - 对象池
   - 缓存优化

---

**重要提醒**: 性能优化前先做 benchmark,避免过早优化。优化后要对比性能提升,确保改进有效。
