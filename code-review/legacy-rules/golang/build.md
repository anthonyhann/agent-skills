# Golang 构建错误修复指南

## GO-BUILD-001: 诊断命令序列

**规则描述**: 遇到 Go 构建问题时，按以下顺序执行诊断命令。

**诊断流程**:
```bash
# 1. 编译检查（最基础）
go build ./...

# 2. 静态分析
go vet ./...

# 3. 高级静态检查（如已安装）
staticcheck ./... 2>/dev/null || echo "staticcheck not installed"

# 4. 综合代码检查（如已安装）
golangci-lint run 2>/dev/null || echo "golangci-lint not installed"

# 5. 竞态检测
go build -race ./...

# 6. 模块依赖验证
go mod verify

# 7. 依赖整理
go mod tidy -v
```

**严重级别**: 🟢 Nice to Have (工具链使用指南)

---

## GO-BUILD-002: 常见编译错误速查

**规则描述**: 提供常见 Go 编译错误的快速定位和修复方案。

| 错误信息 | 原因 | 修复方式 |
|---------|------|---------|
| `undefined: X` | 缺少导入、拼写错误、未导出符号 | 添加 import 或修正大小写 |
| `cannot use X as type Y` | 类型不匹配、指针/值混淆 | 类型转换或解引用 |
| `X does not implement Y` | 缺少方法实现 | 实现正确签名的接收者方法 |
| `import cycle not allowed` | 包循环依赖 | 提取共享类型到新包 |
| `cannot find package` | 依赖缺失 | `go get pkg@version` 或 `go mod tidy` |
| `missing return` | 控制流不完整 | 添加 return 语句 |
| `declared but not used` | 未使用变量/导入 | 删除或使用 `_` 接收 |
| `multiple-value in single-value context` | 未处理多返回值 | `result, err := func()` |
| `cannot assign to struct field in map` | map 值不可寻址 | 使用指针 map 或 copy-modify-reassign |
| `invalid type assertion` | 对非接口类型断言 | 只能从 `interface{}` 断言 |

**严重级别**: 🟢 Nice to Have

---

## GO-BUILD-003: 修复策略

**规则描述**: 构建错误修复应遵循最小变更原则，不引入无关重构。

**修复优先级**:
1. **编译错误优先** — 代码必须先能编译
2. **go vet 警告其次** — 修复可疑构造
3. **lint 警告最后** — 风格和最佳实践
4. **每次只修一个** — 修完验证再修下一个

**关键原则**:
- ❌ 不为修复错误而添加 `//nolint`（除非用户明确授权）
- ❌ 不因修复错误而重构不相关代码
- ❌ 不为通过编译而修改函数签名
- ✅ 定位根因而非抑制症状
- ✅ 修复后立即 `go build` 验证
- ✅ 修复后运行 `go test` 确保不引入新问题

**严重级别**: 🟡 Suggestion

---

## GO-BUILD-004: 模块依赖问题

**规则描述**: `go.mod` 相关问题的诊断与修复。

**常见问题与修复**:

```bash
# 检查本地 replace 指令
grep "replace" go.mod

# 查询为何选中某版本
go mod why -m package

# 锁定特定版本
go get package@v1.2.3

# 修复 checksum 问题
go clean -modcache && go mod download

# 整理依赖（移除未使用的、添加缺失的）
go mod tidy
```

**检查要点**:
- ❌ `go.mod` 中有未使用的 `replace` 指令
- ❌ 依赖版本冲突未解决
- ❌ `go.sum` 与 `go.mod` 不一致
- ✅ 定期执行 `go mod tidy`
- ✅ 使用 `go mod verify` 验证依赖完整性

**严重级别**: 🟡 Suggestion

---

## GO-BUILD-005: 停止条件

**规则描述**: 修复构建错误时应设置停止条件，避免无限循环。

**停止条件**:
- 同一错误尝试修复 3 次仍存在 → 停止并报告
- 修复引入的新错误数量 > 修复的错误数量 → 停止并报告
- 错误需要架构级变更 → 停止并报告，等待用户决策

**严重级别**: 🟢 Nice to Have

---

## 构建修复检查清单

### 编译
- [ ] `go build ./...` 通过
- [ ] `go vet ./...` 无警告
- [ ] `go test ./...` 通过

### 依赖
- [ ] `go mod tidy` 已执行
- [ ] `go mod verify` 通过
- [ ] 无未使用的 replace 指令

### 代码质量
- [ ] staticcheck 无新问题
- [ ] golangci-lint 无新问题
- [ ] 修复未引入新警告

---

## 修复报告示例

```text
[FIXED] internal/handler/user.go:42
Error: undefined: UserService
Fix: Added import "project/internal/service"
Remaining errors: 3

[FIXED] internal/handler/api.go:58
Error: missing return at end of function
Fix: Added return statement
Remaining errors: 2

Final: Build Status: SUCCESS | Errors Fixed: 2 | Files Modified: 2
```
