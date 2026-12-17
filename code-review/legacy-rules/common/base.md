# 通用基础开发规范

## 🎯 规范说明

本规范包含所有编程语言通用的基础开发原则,适用于 Golang、PHP、Java、JavaScript 等所有语言。这些规则是代码质量的基石,必须在所有项目中遵循。

---

## 一、核心编程原则

### COMMON-CORE-001: KISS 原则 (Keep It Simple, Stupid)

**规则描述**: 保持代码简单,避免不必要的复杂性。简单的代码更容易理解、测试和维护。

**检查要点**:
- ❌ 过度设计,为未来需求预留复杂抽象
- ❌ 使用复杂的设计模式解决简单问题
- ❌ 函数嵌套层次过深 (>4 层)
- ✅ 代码逻辑一目了然
- ✅ 优先使用简单直接的方案

**正例 (Golang)**:
```go
// ✅ 简单直接
func GetUserAge(userID int64) (int, error) {
    user, err := db.Query("SELECT age FROM users WHERE id = ?", userID)
    if err != nil {
        return 0, err
    }
    return user.Age, nil
}
```

**正例 (PHP)**:
```php
// ✅ 简单直接
public function getUserAge(int $userId): int
{
    $user = User::find($userId);
    return $user->age;
}
```

**反例 (过度设计)**:
```go
// ❌ 过度抽象,只有一个实现
type UserAgeProvider interface {
    ProvideAge(context UserContext) AgeResult
}

type DatabaseUserAgeProvider struct {
    repository UserRepository
    cache      CacheManager
    logger     LoggerInterface
}

func (p *DatabaseUserAgeProvider) ProvideAge(ctx UserContext) AgeResult {
    // 复杂的实现
}
```

**适用场景**:
- 新功能开发
- 代码重构
- 问题修复

---

### COMMON-CORE-002: YAGNI 原则 (You Aren't Gonna Need It)

**规则描述**: 只实现当前需要的功能,不要为未来"可能"需要的功能提前开发。

**检查要点**:
- ❌ 添加当前不需要的参数或配置
- ❌ 实现未被使用的功能
- ❌ 预留未来扩展的接口但无具体需求
- ✅ 仅实现当前明确的需求
- ✅ 需求变化时再扩展

**正例**:
```go
// ✅ 只实现当前需要的功能
func CreateUser(name, email string) error {
    return db.Insert("users", map[string]interface{}{
        "name":  name,
        "email": email,
    })
}
```

**反例**:
```go
// ❌ 预留了很多未使用的功能
func CreateUser(
    name, email string,
    options UserOptions,        // 当前不需要
    metadata map[string]string, // 未来可能需要
    callbacks []Callback,       // 没有使用场景
) error {
    // 复杂的实现
}
```

---

### COMMON-CORE-003: DRY 原则 (Don't Repeat Yourself)

**规则描述**: 避免代码重复,相同或相似的逻辑应该被抽取为可复用的函数或类。

**检查要点**:
- ❌ 复制粘贴代码
- ❌ 多处出现相同逻辑
- ❌ 相似代码有细微差异但未抽象
- ✅ 重复逻辑提取为函数
- ✅ 相似逻辑抽象为通用方法

**正例**:
```go
// ✅ 提取公共验证逻辑
func validateEmail(email string) error {
    if !emailRegex.MatchString(email) {
        return errors.New("invalid email format")
    }
    return nil
}

func RegisterUser(email string) error {
    if err := validateEmail(email); err != nil {
        return err
    }
    // 注册逻辑
}

func UpdateUserEmail(userID int64, email string) error {
    if err := validateEmail(email); err != nil {
        return err
    }
    // 更新逻辑
}
```

**反例**:
```go
// ❌ 重复的验证逻辑
func RegisterUser(email string) error {
    if !emailRegex.MatchString(email) {
        return errors.New("invalid email format")
    }
    // 注册逻辑
}

func UpdateUserEmail(userID int64, email string) error {
    if !emailRegex.MatchString(email) {
        return errors.New("invalid email format")
    }
    // 更新逻辑
}
```

---

### COMMON-CORE-004: 单一职责原则 (Single Responsibility Principle)

**规则描述**: 一个函数、类或模块应该只有一个职责,只因一个原因而修改。

**检查要点**:
- ❌ 函数做了多件不相关的事情
- ❌ 类承担了多个职责
- ❌ 修改一个功能影响其他不相关功能
- ✅ 每个函数只做一件事
- ✅ 职责清晰,边界明确

**正例**:
```go
// ✅ 职责分离
func ValidateUserInput(user *User) error {
    // 只负责验证
    if user.Age < 0 {
        return errors.New("invalid age")
    }
    return nil
}

func SaveUser(user *User) error {
    // 只负责保存
    return db.Insert(user)
}

func CreateUser(user *User) error {
    // 组合多个职责
    if err := ValidateUserInput(user); err != nil {
        return err
    }
    return SaveUser(user)
}
```

**反例**:
```go
// ❌ 一个函数做了太多事情
func CreateUser(user *User) error {
    // 验证
    if user.Age < 0 {
        return errors.New("invalid age")
    }
    
    // 保存
    if err := db.Insert(user); err != nil {
        return err
    }
    
    // 发送邮件
    if err := sendWelcomeEmail(user.Email); err != nil {
        return err
    }
    
    // 记录日志
    log.Printf("User created: %d", user.ID)
    
    return nil
}
```

---

## 二、命名规范

### COMMON-NAME-001: 使用有意义的名称

**规则描述**: 变量、函数、类的名称应该清晰表达其用途和含义,避免使用缩写和无意义的名称。

**检查要点**:
- ❌ 单字母变量名 (除循环索引外)
- ❌ 过度缩写 (usr, mgr, svc)
- ❌ 无意义名称 (data, temp, obj)
- ✅ 名称表达意图
- ✅ 名称长度适中 (3-20 字符)

**正例**:
```go
// ✅ 清晰的命名
func CalculateTotalPrice(items []OrderItem) float64 {
    totalPrice := 0.0
    for _, item := range items {
        totalPrice += item.Price * float64(item.Quantity)
    }
    return totalPrice
}
```

**反例**:
```go
// ❌ 晦涩的命名
func calc(i []OrderItem) float64 {
    t := 0.0
    for _, x := range i {
        t += x.P * float64(x.Q)
    }
    return t
}
```

---

### COMMON-NAME-002: 布尔变量命名

**规则描述**: 布尔变量应该使用 `is`、`has`、`can`、`should` 等前缀,清晰表达判断条件。

**检查要点**:
- ❌ 布尔变量缺少前缀 (active, visible)
- ❌ 使用否定命名 (isNotActive)
- ✅ 使用肯定命名 + 前缀
- ✅ 名称清晰表达判断逻辑

**正例**:
```go
// ✅ Golang
var isActive bool
var hasPermission bool
var canEdit bool
var shouldRetry bool
```

```php
// ✅ PHP
$isActive = true;
$hasPermission = false;
$canEdit = true;
$shouldRetry = false;
```

**反例**:
```go
// ❌ 不清晰的命名
var active bool           // 不清楚是什么的状态
var notActive bool        // 使用否定
var permission bool       // 不清楚是什么类型
var edit bool            // 含义不明
```

---

### COMMON-NAME-003: 常量命名

**规则描述**: 常量应该清晰表达其含义和用途,避免魔法数字。

**检查要点**:
- ❌ 代码中直接使用数字或字符串
- ❌ 常量名称不明确
- ✅ 使用有意义的常量名
- ✅ 分组相关的常量

**正例 (Golang)**:
```go
// ✅ 清晰的常量定义
const (
    MaxRetryAttempts     = 3
    DefaultTimeout       = 30 * time.Second
    MaxUploadSizeMB      = 10
    OrderStatusPending   = "pending"
    OrderStatusCompleted = "completed"
)

func ProcessOrder(order *Order) error {
    if order.Status == OrderStatusPending {
        // 处理逻辑
    }
}
```

**正例 (PHP)**:
```php
// ✅ 清晰的常量定义
class OrderStatus
{
    public const PENDING = 'pending';
    public const PROCESSING = 'processing';
    public const COMPLETED = 'completed';
    public const CANCELLED = 'cancelled';
}

public function processOrder(Order $order): void
{
    if ($order->status === OrderStatus::PENDING) {
        // 处理逻辑
    }
}
```

**反例**:
```go
// ❌ 魔法数字和字符串
func ProcessOrder(order *Order) error {
    if order.Status == "pending" {  // 硬编码字符串
        if order.RetryCount >= 3 {   // 魔法数字
            return errors.New("too many retries")
        }
    }
}
```

---

## 三、函数设计

### COMMON-FUNC-001: 函数长度限制

**规则描述**: 函数应该保持短小,建议不超过 50 行。长函数难以理解和维护。

**检查要点**:
- ❌ 函数超过 50 行
- ❌ 函数嵌套层次过深 (>4 层)
- ✅ 函数专注于一个任务
- ✅ 复杂逻辑拆分为多个函数

**建议**:
- 0-20 行: 优秀
- 20-50 行: 良好
- 50-100 行: 需要考虑拆分
- 100+ 行: 必须拆分

**正例**:
```go
// ✅ 拆分为多个小函数
func ProcessOrder(order *Order) error {
    if err := validateOrder(order); err != nil {
        return err
    }
    
    if err := calculateTotal(order); err != nil {
        return err
    }
    
    if err := processPayment(order); err != nil {
        return err
    }
    
    return sendConfirmation(order)
}

func validateOrder(order *Order) error {
    // 10 行验证逻辑
}

func calculateTotal(order *Order) error {
    // 15 行计算逻辑
}
```

**反例**:
```go
// ❌ 一个 200 行的大函数
func ProcessOrder(order *Order) error {
    // 50 行验证逻辑
    // 70 行计算逻辑
    // 40 行支付逻辑
    // 40 行通知逻辑
}
```

---

### COMMON-FUNC-002: 函数参数数量

**规则描述**: 函数参数应该尽量少,建议不超过 3-4 个。过多参数增加使用复杂度。

**检查要点**:
- ❌ 函数参数超过 5 个
- ❌ 参数顺序容易混淆
- ✅ 参数少于 4 个
- ✅ 多个参数使用结构体封装

**正例**:
```go
// ✅ 使用结构体封装参数
type CreateUserParams struct {
    Name     string
    Email    string
    Age      int
    Phone    string
    Address  string
}

func CreateUser(params CreateUserParams) error {
    // 实现
}
```

**反例**:
```go
// ❌ 参数过多,容易出错
func CreateUser(
    name string,
    email string,
    age int,
    phone string,
    address string,
    city string,
    country string,
) error {
    // 实现
}
```

---

### COMMON-FUNC-003: 提前返回

**规则描述**: 使用提前返回避免深层嵌套,保持主流程在最外层。

**检查要点**:
- ❌ 深层嵌套的 if-else
- ❌ 正常逻辑在深层嵌套中
- ✅ 错误情况提前返回
- ✅ 正常逻辑保持在最外层

**正例**:
```go
// ✅ 提前返回,逻辑清晰
func ProcessUser(userID int64) error {
    user, err := GetUser(userID)
    if err != nil {
        return err  // 提前返回
    }
    
    if !user.IsActive {
        return ErrUserInactive  // 提前返回
    }
    
    if user.Balance < 0 {
        return ErrInsufficientBalance  // 提前返回
    }
    
    // 正常流程在最外层
    return ProcessPayment(user)
}
```

**反例**:
```go
// ❌ 深层嵌套
func ProcessUser(userID int64) error {
    user, err := GetUser(userID)
    if err == nil {
        if user.IsActive {
            if user.Balance >= 0 {
                // 正常逻辑在第3层嵌套中
                return ProcessPayment(user)
            } else {
                return ErrInsufficientBalance
            }
        } else {
            return ErrUserInactive
        }
    } else {
        return err
    }
}
```

---

## 四、错误处理

### COMMON-ERR-001: 错误必须处理

**规则描述**: 所有可能返回错误的操作都必须检查和处理错误,不能忽略。

**检查要点**:
- ❌ 使用 `_` 忽略错误
- ❌ 不检查函数返回的错误
- ✅ 所有错误都被处理
- ✅ 错误传播到上层

**正例 (Golang)**:
```go
// ✅ 检查并处理错误
func ProcessFile(filename string) error {
    file, err := os.Open(filename)
    if err != nil {
        return fmt.Errorf("failed to open file: %w", err)
    }
    defer file.Close()
    
    data, err := io.ReadAll(file)
    if err != nil {
        return fmt.Errorf("failed to read file: %w", err)
    }
    
    return processData(data)
}
```

**正例 (PHP)**:
```php
// ✅ 使用异常处理错误
public function processFile(string $filename): void
{
    if (!file_exists($filename)) {
        throw new FileNotFoundException("File not found: {$filename}");
    }
    
    $data = file_get_contents($filename);
    if ($data === false) {
        throw new IOException("Failed to read file: {$filename}");
    }
    
    $this->processData($data);
}
```

**反例**:
```go
// ❌ 忽略错误
func ProcessFile(filename string) error {
    file, _ := os.Open(filename)  // 忽略错误
    defer file.Close()
    
    data, _ := io.ReadAll(file)  // 忽略错误
    
    return processData(data)
}
```

---

### COMMON-ERR-002: 错误信息要有意义

**规则描述**: 错误信息应该包含足够的上下文信息,帮助快速定位问题。

**检查要点**:
- ❌ 错误信息过于简单 ("error", "failed")
- ❌ 错误信息缺少上下文
- ✅ 包含操作名称
- ✅ 包含相关参数
- ✅ 包含原始错误

**正例**:
```go
// ✅ 详细的错误信息
func GetUser(userID int64) (*User, error) {
    user, err := db.QueryOne("SELECT * FROM users WHERE id = ?", userID)
    if err != nil {
        return nil, fmt.Errorf("failed to query user %d: %w", userID, err)
    }
    return user, nil
}
```

**反例**:
```go
// ❌ 错误信息不明确
func GetUser(userID int64) (*User, error) {
    user, err := db.QueryOne("SELECT * FROM users WHERE id = ?", userID)
    if err != nil {
        return nil, errors.New("query failed")  // 缺少上下文
    }
    return user, nil
}
```

---

## 五、注释规范

### COMMON-DOC-001: 何时需要注释

**规则描述**: 代码应该自解释,但复杂逻辑、公共 API、关键算法必须有注释。

**需要注释的情况**:
- ✅ 公共函数/类 (文档注释)
- ✅ 复杂的业务逻辑
- ✅ 非显而易见的算法
- ✅ 临时解决方案 (TODO/FIXME)
- ✅ 性能优化原因

**不需要注释的情况**:
- ❌ 显而易见的代码
- ❌ 重复代码内容的注释
- ❌ 已过时的注释

**正例**:
```go
// CalculateTotalPrice 计算订单总价
// 包含商品价格、运费、优惠券折扣
// 返回值精确到分,避免浮点数精度问题
func CalculateTotalPrice(order *Order) int64 {
    // 使用整数分为单位,避免浮点数精度问题
    totalCents := int64(0)
    
    for _, item := range order.Items {
        totalCents += item.PriceCents * int64(item.Quantity)
    }
    
    // 运费计算
    totalCents += calculateShippingCents(order)
    
    // 应用优惠券折扣
    totalCents -= applyCouponDiscount(order, totalCents)
    
    return totalCents
}
```

**反例**:
```go
// ❌ 无意义的注释
func GetUser(userID int64) (*User, error) {
    // 查询用户  (重复了代码内容)
    user, err := db.Query(userID)
    if err != nil {
        // 如果有错误,返回错误  (废话)
        return nil, err
    }
    // 返回用户  (废话)
    return user, nil
}
```

---

### COMMON-DOC-002: 注释要与代码同步

**规则描述**: 修改代码时必须同步更新相关注释,过时的注释比没有注释更糟糕。

**检查要点**:
- ❌ 注释与代码不一致
- ❌ 注释描述的功能已被删除
- ✅ 注释准确描述当前代码
- ✅ 代码变更时更新注释

---

## 六、代码复杂度

### COMMON-COMP-001: 圈复杂度

**规则描述**: 函数的圈复杂度应该保持较低,建议不超过 10。

**圈复杂度计算**:
- 基础复杂度: 1
- 每个 if: +1
- 每个 else: +1
- 每个 for/while: +1
- 每个 case: +1
- 每个 &&/||: +1

**建议**:
- 1-5: 优秀 (简单)
- 6-10: 良好 (中等)
- 11-20: 复杂 (需要拆分)
- 20+: 非常复杂 (必须重构)

**正例**:
```go
// ✅ 圈复杂度 = 3 (简单)
func ValidateUser(user *User) error {
    if user.Age < 18 {
        return errors.New("age must be >= 18")
    }
    
    if user.Email == "" {
        return errors.New("email is required")
    }
    
    return nil
}
```

**反例**:
```go
// ❌ 圈复杂度 > 15 (过于复杂)
func ProcessOrder(order *Order) error {
    if order.Status == "pending" {
        if order.Amount > 0 {
            if order.UserID > 0 {
                if order.Items != nil && len(order.Items) > 0 {
                    for _, item := range order.Items {
                        if item.Quantity > 0 {
                            if item.Price > 0 {
                                // 更多嵌套
                            } else {
                                // ...
                            }
                        } else {
                            // ...
                        }
                    }
                } else {
                    // ...
                }
            } else {
                // ...
            }
        } else {
            // ...
        }
    } else {
        // ...
    }
    return nil
}
```

---

## 七、魔法数字与魔法字符串

### COMMON-MAGIC-001: 禁止魔法数字

**规则描述**: 代码中直接出现的数字应该定义为常量,除了 0、1、-1 等显而易见的值。

**检查要点**:
- ❌ 代码中直接使用数字
- ❌ 数字含义不明确
- ✅ 使用有意义的常量
- ✅ 常量名清晰表达含义

**正例**:
```go
const (
    MaxRetryAttempts = 3
    TimeoutSeconds   = 30
    PageSize         = 20
)

func FetchData() error {
    for i := 0; i < MaxRetryAttempts; i++ {
        if err := tryFetch(); err == nil {
            return nil
        }
        time.Sleep(TimeoutSeconds * time.Second)
    }
    return errors.New("max retries exceeded")
}
```

**反例**:
```go
// ❌ 魔法数字
func FetchData() error {
    for i := 0; i < 3; i++ {  // 3 是什么?
        if err := tryFetch(); err == nil {
            return nil
        }
        time.Sleep(30 * time.Second)  // 30 是什么?
    }
    return errors.New("max retries exceeded")
}
```

---

## 八、代码格式

### COMMON-FORMAT-001: 一致的代码风格

**规则描述**: 团队应该使用统一的代码格式化工具,保持代码风格一致。

**推荐工具**:
- **Golang**: gofmt, gofumpt, goimports
- **PHP**: PHP-CS-Fixer, PHP_CodeSniffer
- **通用**: EditorConfig

**核心原则**:
- ✅ 使用自动格式化工具
- ✅ 提交前运行格式化
- ✅ CI/CD 中检查格式
- ❌ 不要手动调整格式

---

## 九、依赖管理

### COMMON-DEP-001: 避免循环依赖

**规则描述**: 模块之间不应该存在循环依赖,保持依赖关系为单向的树状结构。

**检查要点**:
- ❌ 模块 A 依赖 B,B 又依赖 A
- ❌ 多个模块形成依赖环
- ✅ 依赖关系清晰单向
- ✅ 使用接口解耦

---

### COMMON-DEP-002: 依赖最小化

**规则描述**: 只引入必要的依赖,避免依赖过多第三方库。

**检查要点**:
- ❌ 引入大型库只用其中一个函数
- ❌ 重复功能的多个依赖
- ✅ 评估依赖的必要性
- ✅ 优先使用标准库

---

## 十、版本控制

### COMMON-GIT-001: 有意义的提交信息

**规则描述**: Git 提交信息应该清晰描述变更内容和原因。

**格式建议**:
```
<type>(<scope>): <subject>

<body>

<footer>
```

**Type 类型**:
- feat: 新功能
- fix: 修复 bug
- refactor: 重构
- docs: 文档更新
- test: 测试相关
- chore: 构建/工具相关

**正例**:
```
feat(user): add email verification

- Add email verification token generation
- Add email sending service
- Add verification endpoint

Closes #123
```

**反例**:
```
update code
fix bug
wip
```

---

### COMMON-GIT-002: 原子提交

**规则描述**: 每次提交应该是一个完整的、可独立理解的变更。

**检查要点**:
- ❌ 一次提交包含多个不相关的变更
- ❌ 一个功能分散在多个提交中
- ✅ 每次提交是一个逻辑单元
- ✅ 提交可以独立回滚

---

## 检查清单

使用此清单快速检查代码质量:

### 核心原则
- [ ] 代码简单直接 (KISS)
- [ ] 只实现当前需求 (YAGNI)
- [ ] 无重复代码 (DRY)
- [ ] 职责单一 (SRP)

### 命名
- [ ] 变量名有意义
- [ ] 布尔变量有前缀
- [ ] 常量替代魔法数字
- [ ] 无过度缩写

### 函数
- [ ] 函数长度 < 50 行
- [ ] 参数数量 < 4 个
- [ ] 使用提前返回
- [ ] 圈复杂度 < 10

### 错误处理
- [ ] 所有错误都被处理
- [ ] 错误信息有意义
- [ ] 错误包含上下文

### 注释
- [ ] 公共 API 有文档
- [ ] 复杂逻辑有解释
- [ ] 注释与代码同步
- [ ] 无废话注释

### 代码质量
- [ ] 无魔法数字
- [ ] 代码格式一致
- [ ] 依赖合理
- [ ] 提交信息清晰

---

## 使用建议

1. **优先级**: 这些基础规范是最高优先级,必须遵守
2. **语言特定规范**: 在遵守基础规范的基础上,再遵守语言特定规范
3. **团队共识**: 团队应该就这些规范达成共识
4. **持续改进**: 定期回顾和更新规范

---

**重要提醒**: 基础开发规范是所有语言通用的代码质量基石,必须在所有项目中严格遵守。这些规范不受语言限制,体现了优秀代码的共性特征。
