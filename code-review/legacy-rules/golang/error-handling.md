# Golang 错误处理规范

## GO-ERR-001: 错误必须处理

**规则描述**: 不能丢弃任何有返回 err 的调用,必须全部处理。

**检查要点**:
- ❌ 使用 `_` 忽略 error 返回值
- ❌ 调用返回 error 的函数但不检查
- ✅ 所有 error 都被检查和处理
- ✅ 使用 `fmt.Errorf` 包装错误添加上下文

**严重级别**: 🔴 Critical (可能导致运行时崩溃)

**正例**:
```go
func ProcessFile(filename string) error {
    file, err := os.Open(filename)
    if err != nil {
        return fmt.Errorf("打开文件失败: %w", err)
    }
    defer file.Close()
    
    data, err := io.ReadAll(file)
    if err != nil {
        return fmt.Errorf("读取文件失败: %w", err)
    }
    
    // 处理数据
    return nil
}
```

**反例**:
```go
func ProcessFile(filename string) {
    file, _ := os.Open(filename) // ❌ 忽略了错误
    defer file.Close()
    
    data, _ := io.ReadAll(file) // ❌ 忽略了错误
    
    // 处理数据
}
```

---

## GO-ERR-002: 避免使用 Panic

**规则描述**: 除初始化场景外,其他错误处理避免使用 panic,推荐使用 error 和多返回值处理。

**检查要点**:
- ❌ 业务逻辑中使用 panic
- ❌ 使用 -1、null、空字符串表示错误
- ✅ 使用 error 返回值
- ✅ 使用多返回值 (value, error)
- ✅ 初始化失败可以使用 panic

**严重级别**: 🔴 Critical (可能导致服务崩溃)

**正例**:
```go
// Good: 使用 error 返回
func Lookup(key string) (int, error) {
    if key == "" {
        return 0, fmt.Errorf("key cannot be empty")
    }
    // 查找逻辑
    return value, nil
}
```

**反例**:
```go
// Bad: 使用特殊值表示错误
func Lookup(key string) int {
    if key == "" {
        return -1 // ❌ 使用 -1 表示错误,调用者难以区分
    }
    return value
}

// Bad: 使用 panic
func Lookup(key string) int {
    if key == "" {
        panic("key cannot be empty") // ❌ 不应该使用 panic
    }
    return value
}
```

---

## GO-ERR-003: 错误处理提前返回

**规则描述**: 为避免正常处理逻辑缩进,对于需要中止当前操作的错误,应当在处理后提前退出 return。

**检查要点**:
- ❌ 错误处理使用深层嵌套
- ❌ 使用 `if err == nil` 包裹正常逻辑
- ✅ 错误检查后立即 return
- ✅ 正常逻辑保持最外层,无深层嵌套

**严重级别**: 🟡 Suggestion (影响可读性)

**正例**:
```go
func ProcessOrder(orderID int64) error {
    order, err := GetOrder(orderID)
    if err != nil {
        return fmt.Errorf("获取订单失败: %w", err)
    }
    
    if order.Status != StatusPending {
        return fmt.Errorf("订单状态不正确: %s", order.Status)
    }
    
    // 正常处理逻辑,没有深层嵌套
    return ProcessPayment(order)
}
```

**反例**:
```go
func ProcessOrder(orderID int64) error {
    order, err := GetOrder(orderID)
    if err == nil {
        if order.Status == StatusPending {
            // 正常处理逻辑,但嵌套过深
            return ProcessPayment(order)
        } else {
            return fmt.Errorf("订单状态不正确: %s", order.Status)
        }
    } else {
        return fmt.Errorf("获取订单失败: %w", err)
    }
}
```

---

## GO-ERR-004: 统一错误码定义

**规则描述**: 使用统一的错误码定义,避免硬编码错误码。

**检查要点**:
- ❌ 硬编码错误码字符串
- ❌ 使用魔法数字作为错误码
- ✅ 使用 `xerr.NewErrCodeMsg` 创建错误
- ✅ 引用 `consts` 包中的错误码常量

**严重级别**: 🟡 Suggestion

**正例**:
```go
import (
    goLibConst "github.com/your-org/go-libs/go-lib/consts"
    "github.com/your-org/go-libs/api-sdk/common/xerr"
)

func ValidateToken(token string) error {
    if token == "" {
        return xerr.NewErrCodeMsg(goLibConst.PermissionDenied, "token 无效")
    }
    return nil
}
```

**反例**:
```go
func ValidateToken(token string) error {
    if token == "" {
        return fmt.Errorf("error code: 1001, token 无效") // ❌ 错误码不统一
    }
    return nil
}
```

---

## GO-ERR-005: 错误返回值位置

**规则描述**: 多返回值时,如果其中包括错误类型的返回值,错误需要放在最后一个返回。

**检查要点**:
- ❌ error 不在最后一个返回值位置
- ✅ error 始终作为最后一个返回值

**严重级别**: 🔴 Critical (违反 Go 惯例)

**正例**:
```go
func Insert(data any, fields *[]string) (sql.Result, error) {
    // 实现
    return result, nil
}

func GetUser(id int64) (*User, error) {
    // 实现
    return user, nil
}
```

**反例**:
```go
func Insert(data any, fields *[]string) (error, sql.Result) {
    // ❌ error 不在最后
    return nil, result
}
```

---

## GO-ERR-006: Panic 恢复机制

**规则描述**: 在初始化部分或公共逻辑部分,通过 recover 捕获可能出现的 panic。

**检查要点**:
- ❌ HTTP handler 未使用 recovery 中间件
- ❌ goroutine 中未处理 panic
- ✅ 使用 `httpr.RecoveryMiddleware`
- ✅ 在可能 panic 的 goroutine 中使用 defer-recover

**严重级别**: 🔴 Critical (可能导致服务崩溃)

**正例**:
```go
// 引入中间件
server.Use(httpr.RecoveryMiddleware)

// 或者手动实现
func safeHandler(handler http.HandlerFunc) http.HandlerFunc {
    return func(w http.ResponseWriter, r *http.Request) {
        defer func() {
            if err := recover(); err != nil {
                log.Printf("panic recovered: %v", err)
                http.Error(w, "Internal Server Error", http.StatusInternalServerError)
            }
        }()
        handler(w, r)
    }
}
```

**反例**:
```go
func handler(w http.ResponseWriter, r *http.Request) {
    // ❌ 没有 panic 恢复机制
    result := processRequest(r) // 如果 panic,整个服务崩溃
    w.Write([]byte(result))
}
```

---

## GO-ERR-007: 错误类型检查

**规则描述**: 使用 `errors.Is` 和 `errors.As` 进行错误类型检查,不要使用字符串比较。

**检查要点**:
- ❌ 使用 `err.Error() == "..."` 比较错误
- ❌ 使用字符串包含判断错误类型
- ✅ 使用 `errors.Is(err, target)` 检查错误
- ✅ 使用 `errors.As(err, &target)` 获取特定错误类型

**严重级别**: 🟡 Suggestion

**正例**:
```go
import (
    "errors"
    "testing"
)

func ProcessOrder(orderID int64) error {
    order, err := GetOrder(orderID)
    if err != nil {
        // ✅ 使用 errors.Is 检查错误类型
        if errors.Is(err, ErrNotFound) {
            return ErrOrderNotFound
        }
        return err
    }
    // 处理订单
    return nil
}
```

**反例**:
```go
func ProcessOrder(orderID int64) error {
    order, err := GetOrder(orderID)
    if err != nil {
        // ❌ 使用字符串比较
        if err.Error() == "not found" {
            return ErrOrderNotFound
        }
        return err
    }
    return nil
}
```

---

## GO-ERR-008: 错误包装

**规则描述**: 使用 `fmt.Errorf` 和 `%w` 包装错误,添加上下文信息,便于调试。

**检查要点**:
- ❌ 直接返回原始错误,丢失上下文
- ❌ 使用 `%v` 而非 `%w` 包装错误
- ✅ 使用 `%w` 包装错误保留错误链
- ✅ 添加有意义的上下文信息

**严重级别**: 🟡 Suggestion

**正例**:
```go
func GetUserInfo(userID int64) (*UserInfo, error) {
    user, err := userModel.FindOne(ctx, userID)
    if err != nil {
        // ✅ 包装错误,添加上下文
        return nil, fmt.Errorf("failed to find user %d: %w", userID, err)
    }
    
    profile, err := profileModel.FindOne(ctx, user.ProfileID)
    if err != nil {
        // ✅ 包装错误,添加上下文
        return nil, fmt.Errorf("failed to find profile for user %d: %w", userID, err)
    }
    
    return &UserInfo{User: user, Profile: profile}, nil
}
```

**反例**:
```go
func GetUserInfo(userID int64) (*UserInfo, error) {
    user, err := userModel.FindOne(ctx, userID)
    if err != nil {
        return nil, err // ❌ 直接返回,丢失上下文
    }
    
    profile, err := profileModel.FindOne(ctx, user.ProfileID)
    if err != nil {
        // ❌ 使用 %v,错误链断裂
        return nil, fmt.Errorf("failed to find profile: %v", err)
    }
    
    return &UserInfo{User: user, Profile: profile}, nil
}
```

---

## 错误处理检查清单

在代码审查时,按以下清单逐项检查:

### 错误检查
- [ ] 所有返回 error 的函数调用都被检查
- [ ] 没有使用 `_` 忽略 error
- [ ] 错误检查后立即处理 (return/log)

### 错误创建
- [ ] 使用 `xerr.NewErrCodeMsg` 创建业务错误
- [ ] 错误码引用 `consts` 包常量
- [ ] 避免硬编码错误信息

### 错误传播
- [ ] 使用 `%w` 包装错误
- [ ] 添加有意义的上下文信息
- [ ] error 作为最后一个返回值

### 错误判断
- [ ] 使用 `errors.Is` 检查错误类型
- [ ] 使用 `errors.As` 提取具体错误类型
- [ ] 避免字符串比较

### Panic 处理
- [ ] 业务逻辑不使用 panic
- [ ] HTTP handler 有 recovery 中间件
- [ ] 长期运行的 goroutine 有 recover

---

## 审查报告示例

```markdown
### 违反 GO-ERR-001: 忽略错误检查

**位置**: `service/api/handler/order.go:78`

**问题**: 调用 `userModel.FindOne` 但使用 `_` 忽略了错误,可能导致空指针异常。

**当前代码**:
```go
user, _ := l.svcCtx.UserModel.FindOne(l.ctx, req.UserId)
totalAmount := user.Balance * 0.1 // 如果 user 为 nil,这里会 panic
```

**风险影响**: 
- 当用户不存在时,`user` 为 nil,访问 `user.Balance` 会导致服务崩溃
- 严重级别: 🔴 Critical

**修复建议**:
```go
user, err := l.svcCtx.UserModel.FindOne(l.ctx, req.UserId)
if err != nil {
    if errors.Is(err, model.ErrNotFound) {
        return nil, xerr.NewErrCodeMsg(consts.RecordNotFound, "用户不存在")
    }
    return nil, fmt.Errorf("查询用户失败: %w", err)
}
totalAmount := user.Balance * 0.1
```

**参考**: 规则 GO-ERR-001
```
