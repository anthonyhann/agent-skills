# Golang 设计模式与惯用法

## GO-PATTERN-001: Accept Interfaces, Return Structs

**规则描述**: 函数参数接受接口类型，返回具体结构体类型。这让调用方只需满足最小接口约束，同时获得具体类型的完整信息。

**检查要点**:
- ❌ 函数参数接受具体结构体（过度约束调用方）
- ❌ 函数返回接口类型（隐藏实现细节，限制调用方）
- ✅ 参数使用接口（调用方可灵活传入任何实现）
- ✅ 返回具体类型（调用方可直接使用完整 API）

**严重级别**: 🟡 Suggestion

**正例**:
```go
type UserReader interface {
    GetUser(id int64) (*User, error)
}

// 参数接受接口
func GetUserName(reader UserReader, id int64) (string, error) {
    user, err := reader.GetUser(id)
    if err != nil {
        return "", err
    }
    return user.Name, nil
}

// 返回具体结构体
func NewFileReader(path string) *FileReader {
    return &FileReader{path: path}
}
```

**反例**:
```go
// 参数要求具体类型，无法替换为 mock
func GetUserName(reader *PostgresReader, id int64) (string, error) {
    user, err := reader.GetUser(id)
    // ...
}

// 返回接口，调用方无法访问具体方法
func NewReader(path string) UserReader {
    return &FileReader{path: path}
}
```

---

## GO-PATTERN-002: 小接口原则

**规则描述**: 接口应保持精简（1-3 个方法）。如果接口方法超过 3 个，考虑拆分为多个小接口。接口在使用方定义，而非实现方。

**检查要点**:
- ❌ 定义包含 5+ 方法的大接口
- ❌ 接口定义在实现包中
- ❌ 只有一个实现且无 mock 需求的接口（过度抽象）
- ✅ 1-3 个方法的小接口
- ✅ 接口定义在使用方包中
- ✅ 多个实现时才抽象接口

**严重级别**: 🟡 Suggestion

**正例**:
```go
// 在使用方定义小接口
package handler

type UserGetter interface {
    GetUser(id int64) (*User, error)
}

type OrderLister interface {
    ListOrders(userID int64) ([]*Order, error)
}

// 组合使用
type UserService struct {
    users  UserGetter
    orders OrderLister
}
```

**反例**:
```go
// 在实现方定义大接口
package repository

type Repository interface {
    GetUser(id int64) (*User, error)
    ListUsers(filter UserFilter) ([]*User, error)
    CreateUser(user *User) error
    UpdateUser(user *User) error
    DeleteUser(id int64) error
    GetOrder(id int64) (*Order, error)
    ListOrders(userID int64) ([]*Order, error)
    // ... 20 个方法
}
```

---

## GO-PATTERN-003: Functional Options 模式

**规则描述**: 需要灵活配置的结构体使用 functional options 模式，替代大量参数或配置结构体。

**检查要点**:
- ❌ 构造函数参数超过 5 个
- ❌ 使用 `Config` 结构体但大部分字段可选
- ❌ 多个 `NewXxxWithYyy` 变体构造函数
- ✅ 使用 `type Option func(*Xxx)` 定义选项
- ✅ 提供默认值 + `WithXxx` 选项函数
- ✅ `NewXxx(opts ...Option)` 构造

**严重级别**: 🟡 Suggestion

**正例**:
```go
type Option func(*Server)

func WithPort(port int) Option {
    return func(s *Server) { s.port = port }
}

func WithTimeout(timeout time.Duration) Option {
    return func(s *Server) { s.timeout = timeout }
}

func WithLogger(logger Logger) Option {
    return func(s *Server) { s.logger = logger }
}

func NewServer(opts ...Option) *Server {
    s := &Server{
        port:    8080,       // 默认值
        timeout: 30 * time.Second,
        logger:  defaultLogger,
    }
    for _, opt := range opts {
        opt(s)
    }
    return s
}

// 使用
server := NewServer(
    WithPort(9090),
    WithTimeout(10*time.Second),
)
```

**反例**:
```go
// 参数过多
func NewServer(port int, timeout time.Duration, logger Logger, maxConn int, readOnly bool) *Server {
    // ...
}

// 多个构造函数变体
func NewServer(port int) *Server { ... }
func NewServerWithTimeout(port int, timeout time.Duration) *Server { ... }
func NewServerWithLogger(port int, logger Logger) *Server { ... }
```

---

## GO-PATTERN-004: 依赖注入

**规则描述**: 使用构造函数注入依赖，避免在结构体内部创建依赖或使用全局变量。

**检查要点**:
- ❌ 结构体内部 `init()` 或方法内创建依赖
- ❌ 使用全局变量作为依赖
- ❌ 隐式依赖（函数内部直接访问外部资源）
- ✅ 构造函数 `NewXxx(dep Dep)` 显式注入
- ✅ 依赖通过接口定义，方便替换和测试
- ✅ 依赖作为结构体字段存储

**严重级别**: 🟡 Suggestion

**正例**:
```go
type UserService struct {
    repo   UserRepository
    logger Logger
}

func NewUserService(repo UserRepository, logger Logger) *UserService {
    return &UserService{
        repo:   repo,
        logger: logger,
    }
}
```

**反例**:
```go
type UserService struct{}

func (s *UserService) GetUser(id int64) (*User, error) {
    db := getGlobalDB()     // ❌ 全局变量
    logger := globalLogger  // ❌ 全局变量
    // ...
}
```

---

## GO-PATTERN-005: 错误哨兵值与自定义错误

**规则描述**: 包级别预定义错误变量供 `errors.Is` 判断，复杂错误场景使用自定义错误类型配合 `errors.As`。

**检查要点**:
- ❌ 使用 `fmt.Errorf` 创建错误后用字符串比较判断
- ❌ 每处都 `errors.New("same message")` 创建新实例
- ✅ 包级别 `var ErrXxx = errors.New("xxx")` 哨兵值
- ✅ 自定义错误类型实现 `error` 接口
- ✅ 使用 `errors.Is(err, ErrXxx)` 判断

**严重级别**: 🟡 Suggestion

**正例**:
```go
// 哨兵错误
var (
    ErrNotFound     = errors.New("not found")
    ErrUnauthorized = errors.New("unauthorized")
)

// 自定义错误类型
type OrderError struct {
    OrderID int64
    Code    string
    Message string
}

func (e *OrderError) Error() string {
    return fmt.Sprintf("order %d: %s: %s", e.OrderID, e.Code, e.Message)
}

// 使用
func ProcessOrder(id int64) error {
    if !exists(id) {
        return ErrNotFound
    }
    if !authorized(id) {
        return &OrderError{OrderID: id, Code: "AUTH_001", Message: "no permission"}
    }
    return nil
}

// 调用方判断
err := ProcessOrder(123)
if errors.Is(err, ErrNotFound) {
    // 处理未找到
}
var orderErr *OrderError
if errors.As(err, &orderErr) {
    // 访问 OrderID, Code 等字段
}
```

---

## GO-PATTERN-006: 避免接口污染

**规则描述**: 不要为每个结构体都定义接口。接口存在的意义是让不同实现可以互换，如果只有一个实现且不需要 mock，则不需要接口。

**检查要点**:
- ❌ 每个结构体都配一个接口（"I" 前缀反模式）
- ❌ 接口只有一个实现且不会被替换
- ❌ 在实现包定义接口而非使用方
- ✅ 有多个实现时才定义接口
- ✅ 测试需要 mock 时定义接口
- ✅ 接口定义在使用方

**严重级别**: 🟡 Suggestion

**反例**:
```go
// 每个结构体都配接口，过度抽象
type IUserService interface { ... }
type UserService struct {} // 唯一实现

type IOrderService interface { ... }
type OrderService struct {} // 唯一实现
```

**正例**:
```go
// 只在有需要时定义接口
// handler 包需要 mock user 查询，定义小接口
package handler

type UserGetter interface {
    GetUser(id int64) (*User, error)
}

// order 包不需要接口，直接使用结构体
package order

type Service struct {
    repo OrderRepository // 这是需要 mock 的，有接口
}
```

---

## 设计模式检查清单

### 接口设计
- [ ] 接口方法数 ≤ 3
- [ ] 接口定义在使用方
- [ ] 多个实现或需要 mock 时才定义接口
- [ ] 参数接受接口、返回具体类型

### 构造与配置
- [ ] 参数过多时使用 functional options
- [ ] 依赖通过构造函数注入
- [ ] 不使用全局变量或 init() 创建依赖
- [ ] 提供合理的默认值

### 错误设计
- [ ] 包级别定义哨兵错误值
- [ ] 复杂错误使用自定义类型
- [ ] 使用 `errors.Is`/`errors.As` 判断
- [ ] 不使用字符串比较判断错误

---

## 审查报告示例

```markdown
### 违反 GO-PATTERN-002: 接口过大

**位置**: `service/repository/interfaces.go:15`

**问题**: Repository 接口包含 15 个方法，应拆分为多个小接口。

**当前代码**:
```go
type Repository interface {
    GetUser(id int64) (*User, error)
    CreateUser(user *User) error
    GetOrder(id int64) (*Order, error)
    // ... 12 more methods
}
```

**建议修改**:
```go
type UserReader interface {
    GetUser(id int64) (*User, error)
}

type UserWriter interface {
    CreateUser(user *User) error
}

type OrderReader interface {
    GetOrder(id int64) (*Order, error)
}
```

**参考**: 规则 GO-PATTERN-002
```
