# Golang 测试规范

## GO-TEST-001: Table-Driven Tests

**规则描述**: Go 测试必须使用 table-driven 模式编写，将测试用例定义为结构体切片，用 `t.Run` 创建子测试。

**检查要点**:
- ❌ 每个测试场景写一个独立的 `TestXxx` 函数
- ❌ 测试用例硬编码在逻辑中，无法一目了然
- ✅ 使用 `[]struct{ name string; ... }` 定义用例表
- ✅ `for _, tt := range tests { t.Run(tt.name, ...) }`
- ✅ 包含正常、边界、异常场景

**严重级别**: 🟡 Suggestion

**正例**:
```go
func TestCalculateTotal(t *testing.T) {
    tests := []struct {
        name     string
        items    []Item
        expected float64
    }{
        {"empty items", []Item{}, 0},
        {"single item", []Item{{Price: 10, Quantity: 2}}, 20},
        {"multiple items", []Item{{Price: 10, Quantity: 2}, {Price: 5, Quantity: 3}}, 35},
        {"zero quantity", []Item{{Price: 10, Quantity: 0}}, 0},
    }

    for _, tt := range tests {
        t.Run(tt.name, func(t *testing.T) {
            got := CalculateTotal(tt.items)
            if got != tt.expected {
                t.Errorf("CalculateTotal() = %v, want %v", got, tt.expected)
            }
        })
    }
}
```

**反例**:
```go
func TestCalculateTotalSingle(t *testing.T) {
    got := CalculateTotal([]Item{{Price: 10, Quantity: 2}})
    if got != 20 {
        t.Errorf("expected 20, got %v", got)
    }
}

func TestCalculateTotalEmpty(t *testing.T) {
    got := CalculateTotal([]Item{})
    if got != 0 {
        t.Errorf("expected 0, got %v", got)
    }
}
```

---

## GO-TEST-002: 错误路径测试

**规则描述**: 必须为错误路径编写测试用例，覆盖函数返回 error 的场景。

**检查要点**:
- ❌ 只测试 happy path
- ❌ 错误返回值未校验
- ✅ 使用 `wantErr bool` 字段区分正常/异常用例
- ✅ 验证错误类型使用 `errors.Is`/`errors.As`

**严重级别**: 🟡 Suggestion

**正例**:
```go
func TestParseConfig(t *testing.T) {
    tests := []struct {
        name    string
        input   string
        want    *Config
        wantErr bool
    }{
        {"valid json", `{"host":"localhost"}`, &Config{Host: "localhost"}, false},
        {"invalid json", `{invalid}`, nil, true},
        {"empty input", "", nil, true},
    }

    for _, tt := range tests {
        t.Run(tt.name, func(t *testing.T) {
            got, err := ParseConfig(tt.input)
            if tt.wantErr {
                if err == nil {
                    t.Error("expected error, got nil")
                }
                return
            }
            if err != nil {
                t.Fatalf("unexpected error: %v", err)
            }
            if !reflect.DeepEqual(got, tt.want) {
                t.Errorf("got %+v, want %+v", got, tt.want)
            }
        })
    }
}
```

---

## GO-TEST-003: 并行子测试

**规则描述**: 无状态依赖的子测试应使用 `t.Parallel()` 加速执行。注意捕获 range 变量。

**检查要点**:
- ❌ 子测试无依赖但未使用 `t.Parallel()`
- ❌ range 变量未捕获导致闭包引用问题
- ✅ `tt := tt` 捕获 range 变量
- ✅ 在子测试内调用 `t.Parallel()`

**严重级别**: 🟢 Nice to Have

**正例**:
```go
func TestProcessParallel(t *testing.T) {
    tests := []struct {
        name  string
        input string
    }{
        {"case1", "input1"},
        {"case2", "input2"},
        {"case3", "input3"},
    }

    for _, tt := range tests {
        tt := tt // 捕获 range 变量
        t.Run(tt.name, func(t *testing.T) {
            t.Parallel()
            result := Process(tt.input)
            // 断言...
            _ = result
        })
    }
}
```

---

## GO-TEST-004: 测试辅助函数

**规则描述**: 测试辅助函数必须调用 `t.Helper()`，使用 `t.Cleanup()` 管理资源清理。

**检查要点**:
- ❌ 辅助函数未调用 `t.Helper()`，错误行号定位不准
- ❌ 手动管理资源清理，遗漏清理逻辑
- ✅ 辅助函数开头 `t.Helper()`
- ✅ 使用 `t.Cleanup(func())` 注册清理函数
- ✅ 使用 `t.TempDir()` 替代手动创建临时目录

**严重级别**: 🟡 Suggestion

**正例**:
```go
func setupTestDB(t *testing.T) *sql.DB {
    t.Helper()

    db, err := sql.Open("sqlite3", ":memory:")
    if err != nil {
        t.Fatalf("failed to open database: %v", err)
    }

    t.Cleanup(func() {
        db.Close()
    })

    if _, err := db.Exec(schema); err != nil {
        t.Fatalf("failed to create schema: %v", err)
    }

    return db
}
```

---

## GO-TEST-005: Benchmark 基准测试

**规则描述**: 性能关键路径必须提供 benchmark 测试，使用 `b.ResetTimer()` 排除初始化时间。

**检查要点**:
- ❌ 性能关键代码无 benchmark
- ❌ benchmark 中包含初始化时间
- ❌ 未使用 `-benchmem` 检查内存分配
- ✅ `func BenchmarkXxx(b *testing.B)` 格式
- ✅ `b.ResetTimer()` 排除 setup 时间
- ✅ 运行 `go test -bench=. -benchmem`

**严重级别**: 🟢 Nice to Have

**正例**:
```go
func BenchmarkCalculateTotal(b *testing.B) {
    items := generateTestItems(1000)
    b.ResetTimer()

    for i := 0; i < b.N; i++ {
        CalculateTotal(items)
    }
}

// 不同规模对比
func BenchmarkSortBySize(b *testing.B) {
    sizes := []int{100, 1000, 10000}
    for _, size := range sizes {
        b.Run(fmt.Sprintf("size=%d", size), func(b *testing.B) {
            data := generateRandomSlice(size)
            b.ResetTimer()
            for i := 0; i < b.N; i++ {
                tmp := make([]int, len(data))
                copy(tmp, data)
                sort.Ints(tmp)
            }
        })
    }
}
```

**运行命令**:
```bash
go test -bench=BenchmarkCalculateTotal -benchmem ./...
# 输出示例: BenchmarkCalculateTotal-8   10000   105234 ns/op   4096 B/op   10 allocs/op
```

---

## GO-TEST-006: Fuzz 模糊测试

**规则描述**: 输入解析/校验类函数应使用 fuzz 测试发现边界问题（Go 1.18+）。

**检查要点**:
- ❌ 解析外部输入的函数无 fuzz 测试
- ✅ `func FuzzXxx(f *testing.F)` 格式
- ✅ 使用 `f.Add()` 添加种子语料
- ✅ `f.Fuzz(func(t *testing.T, input string) {...})`

**严重级别**: 🟢 Nice to Have

**正例**:
```go
func FuzzParseJSON(f *testing.F) {
    f.Add(`{"name": "test"}`)
    f.Add(`{"count": 123}`)
    f.Add(`[]`)
    f.Add(`""`)

    f.Fuzz(func(t *testing.T, input string) {
        var result map[string]interface{}
        err := json.Unmarshal([]byte(input), &result)
        if err != nil {
            return // 无效 JSON 是预期行为
        }
        // 解析成功，重新编码应不出错
        _, err = json.Marshal(result)
        if err != nil {
            t.Errorf("Marshal failed after successful Unmarshal: %v", err)
        }
    })
}
```

**运行命令**:
```bash
go test -fuzz=FuzzParseJSON -fuzztime=30s ./...
```

---

## GO-TEST-007: 覆盖率目标

**规则描述**: 按代码重要性设定不同覆盖率目标，关键业务逻辑必须 100% 覆盖。

**覆盖率目标**:

| 代码类型 | 目标覆盖率 |
|---------|-----------|
| 关键业务逻辑 | 100% |
| 公共 API | 90%+ |
| 通用代码 | 80%+ |
| 生成代码 | 排除 |

**检查要点**:
- ❌ 关键业务逻辑无测试
- ❌ 生成的代码（如 mock）未排除
- ✅ `go test -cover ./...`
- ✅ `go test -coverprofile=coverage.out ./...`
- ✅ `go tool cover -func=coverage.out` 查看函数级覆盖

**严重级别**: 🟡 Suggestion

**常用命令**:
```bash
# 基本覆盖率
go test -cover ./...

# 生成覆盖率报告
go test -coverprofile=coverage.out ./...
go tool cover -html=coverage.out    # 浏览器查看
go tool cover -func=coverage.out    # 函数级覆盖

# 带竞态检测的覆盖率
go test -race -coverprofile=coverage.out ./...
```

---

## GO-TEST-008: HTTP Handler 测试

**规则描述**: HTTP handler 使用 `httptest.NewRecorder()` + `httptest.NewRequest()` 测试，不启动真实服务器。

**检查要点**:
- ❌ 测试中启动真实 HTTP 服务器
- ❌ Handler 测试未验证状态码和响应体
- ✅ 使用 `httptest.NewRequest()` 构造请求
- ✅ 使用 `httptest.NewRecorder()` 捕获响应
- ✅ 验证状态码、响应体、Header

**严重级别**: 🟡 Suggestion

**正例**:
```go
func TestHealthHandler(t *testing.T) {
    req := httptest.NewRequest(http.MethodGet, "/health", nil)
    w := httptest.NewRecorder()

    HealthHandler(w, req)

    resp := w.Result()
    defer resp.Body.Close()

    if resp.StatusCode != http.StatusOK {
        t.Errorf("got status %d, want %d", resp.StatusCode, http.StatusOK)
    }
}
```

---

## GO-TEST-009: 接口 Mock

**规则描述**: 依赖的外部服务通过接口抽象，测试时使用 mock 实现。优先手写轻量 mock，避免过度依赖 mock 框架。

**检查要点**:
- ❌ 直接依赖具体实现，无法替换
- ❌ 使用真实数据库/网络进行单元测试
- ✅ 依赖定义为接口
- ✅ 测试中注入 mock 实现
- ✅ mock 使用函数字段模式 `GetXxxFunc func(...) (...)`

**严重级别**: 🟡 Suggestion

**正例**:
```go
// 接口定义
type UserRepository interface {
    GetUser(id string) (*User, error)
}

// 轻量 mock：函数字段模式
type MockUserRepository struct {
    GetUserFunc func(id string) (*User, error)
}

func (m *MockUserRepository) GetUser(id string) (*User, error) {
    return m.GetUserFunc(id)
}

// 测试
func TestUserService(t *testing.T) {
    mock := &MockUserRepository{
        GetUserFunc: func(id string) (*User, error) {
            if id == "123" {
                return &User{ID: "123", Name: "Alice"}, nil
            }
            return nil, ErrNotFound
        },
    }

    svc := NewUserService(mock)
    user, err := svc.GetUserProfile("123")
    if err != nil {
        t.Fatalf("unexpected error: %v", err)
    }
    if user.Name != "Alice" {
        t.Errorf("got name %q, want %q", user.Name, "Alice")
    }
}
```

---

## GO-TEST-010: TDD 工作流

**规则描述**: 遵循 RED-GREEN-REFACTOR 循环：先写失败测试 → 最小实现通过 → 重构保持测试通过。

**检查要点**:
- ❌ 先写实现再补测试
- ❌ 测试永远不失败（无 assert 或 assert 永远通过）
- ✅ 先定义函数签名，用 `panic("not implemented")` 占位
- ✅ 先写测试并确认失败 (RED)
- ✅ 最小实现使测试通过 (GREEN)
- ✅ 重构并确认测试仍通过 (REFACTOR)

**严重级别**: 🟡 Suggestion

**TDD 循环**:
```
RED     → 写一个失败的测试
GREEN   → 写最小代码使测试通过
REFACTOR → 改善代码，保持测试通过
REPEAT  → 继续下一个测试用例
```

---

## 测试检查清单

### 测试结构
- [ ] 使用 table-driven 模式
- [ ] 包含正常/边界/异常场景
- [ ] 错误路径有测试覆盖
- [ ] 无依赖的子测试使用 `t.Parallel()`

### 测试质量
- [ ] 辅助函数调用 `t.Helper()`
- [ ] 资源清理使用 `t.Cleanup()`
- [ ] 临时文件使用 `t.TempDir()`
- [ ] 不在测试中使用 `time.Sleep()`

### 测试覆盖
- [ ] 关键业务逻辑覆盖率 100%
- [ ] 公共 API 覆盖率 90%+
- [ ] 性能关键路径有 benchmark
- [ ] 输入解析函数有 fuzz 测试

### HTTP 测试
- [ ] 使用 httptest 而非真实服务器
- [ ] 验证状态码和响应体
- [ ] 覆盖各种 HTTP 方法和路径

### Mock
- [ ] 依赖通过接口抽象
- [ ] 使用轻量 mock 实现
- [ ] mock 行为与真实实现一致

---

## 审查报告示例

```markdown
### 违反 GO-TEST-001: 未使用 table-driven 测试

**位置**: `service/api/handler/order_test.go`

**问题**: 每个测试场景写成了独立函数，应合并为 table-driven 模式。

**当前代码**:
```go
func TestCreateOrderSuccess(t *testing.T) { ... }
func TestCreateOrderEmptyItems(t *testing.T) { ... }
func TestCreateOrderInvalidAmount(t *testing.T) { ... }
```

**建议修改**:
```go
func TestCreateOrder(t *testing.T) {
    tests := []struct {
        name    string
        req     *CreateOrderReq
        wantErr bool
    }{
        {"success", &CreateOrderReq{...}, false},
        {"empty items", &CreateOrderReq{Items: []Item{}}, true},
        {"invalid amount", &CreateOrderReq{Amount: -1}, true},
    }
    for _, tt := range tests {
        t.Run(tt.name, func(t *testing.T) { ... })
    }
}
```

**参考**: 规则 GO-TEST-001
```
