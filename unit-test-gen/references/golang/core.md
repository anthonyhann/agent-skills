# Go 测试规范（语言机制层）

> 本文件承载 Go 语言级测试规范（版本固化：**Go 1.25**）。语言检测信号与层级能力以 `references/golang/manifest.md` 为唯一权威源（规范见 `common/language-manifest.md`）；项目级约定（运行环境、模块特定规范）从项目测试知识包获取（见 `common/knowledge-integration.md`）。

## 工具链

| 工具 | 用途 | 安装 |
|------|------|------|
| testify | 断言库 | `go get github.com/stretchr/testify` |
| mockery v2 | interface mock 生成 | `go install github.com/vektra/mockery/v2@latest` |
| go test -race | 并发竞争检测（R4） | 内置 |

## GO-TEST-001 黑盒测试包与命名

- 测试文件与被测文件同目录，命名 `{ClassName}_test.go`
- **文件粒度（强制）：一被测单元一测试文件**——被测文件 `xxx_command.go` 对应且仅对应 `xxx_command_test.go`，该命令的全部单测与边际场景用例都写在这一个文件内；禁止按域聚合成 `xxx_commands_test.go` 之类的多单元大文件
- **command 测试配套（强制，命令分发模式项目）**：每个 `*_command.go` 必须配套同名 `*_command_test.go`，覆盖接口能力验收 + 8 类边际场景（R1）；与被测 command 文件一一对应是交付门禁，缺一即中止（R18）
- **生成时机（强制）：开发阶段即生成，禁止 QA 阶段补测**——新增/修改 `*_command.go` 时在其开发阶段（TDD red→green：先写测试见红，实现转绿）同步产出同名 `*_command_test.go`；QA 阶段只做回归与终审，不承担开发测试缺口补测
- **共享测试基建抽 `base_test.go`（强制）**：跨命令复用的测试替身（fake Redis/RPC client、ServiceContext 构造器、fixture 等）集中放在本包唯一的 `base_test.go`，禁止混入单个命令的测试文件
- 优先使用外部测试包 `package {pkg}_test`（黑盒测试）
- 函数命名 `Test{Func}_{场景}`（R6），边际场景标注类型前缀（如 `TestCreateOrder_NilUser` 对应 A 类）

## GO-TEST-002 Table-driven 模式（同函数多场景合并）

```go
func TestValidateOrder(t *testing.T) {
    tests := []struct {
        name    string
        input   OrderInput
        wantErr error
    }{
        {"空用户ID-A空值", OrderInput{UserID: 0}, ErrInvalidUser},
        {"正常下单", OrderInput{UserID: 1, Items: []Item{{SKU: "A", Qty: 1}}}, nil},
        {"负数数量-B越界", OrderInput{UserID: 1, Items: []Item{{SKU: "A", Qty: -1}}}, ErrInvalidQty},
    }
    for _, tt := range tests {
        t.Run(tt.name, func(t *testing.T) {
            err := validateOrder(tt.input)
            assert.ErrorIs(t, err, tt.wantErr)
        })
    }
}
```

## GO-TEST-003 Mock 依赖（mockery 优先，手写 fallback）

```go
// mockery 生成 mocks 包后：
mockRepo := &mocks.MockOrderRepository{}
mockRepo.On("Save", mock.AnythingOfType("Order")).Return(nil)
svc := NewOrderService(mockRepo)
err := svc.CreateOrder(ctx, OrderInput{UserID: 1})
assert.NoError(t, err)
mockRepo.AssertExpectations(t) // 必须验证预期调用
```

mockery 安装/生成失败时手写 fallback（`templates/golang/mock-template.go.tpl`）：struct 内嵌 `mock.Mock`，方法体 `m.Called(args...)` 转发返回值。

## GO-TEST-004 并发场景（C 类，须 -race）

```go
func TestCreateOrder_ConcurrentSubmit(t *testing.T) {
    var wg sync.WaitGroup
    for i := 0; i < 10; i++ {
        wg.Add(1)
        go func() { defer wg.Done(); _ = svc.CreateOrder(ctx, input) }()
    }
    wg.Wait()
    mockRepo.AssertExpectations(t)
}
```

运行时必须 `go test -race`，代码注释标注（R4）。

## GO-TEST-005 性能边界（G 类）

大批量场景使用 `func Benchmark{Func}_{场景}(b *testing.B)`，仅作为 G 类边界用例生成。

> 完整占位符模板见 `templates/golang/test-code-patterns.go.tpl`（table-driven/并发/Benchmark 各场景骨架）。

## 运行与覆盖率（Step 6）

```bash
go test ./... -v -race                                   # 运行
go test ./... -coverprofile=coverage.out && go tool cover -html=coverage.out  # 覆盖率报告（仅当用户查看报告时提示，不主动生成）
```

覆盖率门槛 ≥80%：`bash scripts/golang/check-coverage.sh ./...`（运行命令来源与优先级见 SKILL.md Step 6 与 `common/knowledge-integration.md` §3）。

## 项目知识包待补提示

Go 项目建议录入的 test 文档：`test-unit-env`（如容器内 go test 的运行方式）、`test-unit-pitfalls`（模块特定坑点）。
