# 逻辑漏洞检测清单

## 🎯 检测目标

逻辑漏洞是指代码语法正确,但业务逻辑存在缺陷,可能导致非预期行为、权限绕过、数据泄露等问题。这类漏洞通常难以通过静态分析工具发现,需要深入理解业务逻辑。

---

## 🔐 权限与认证漏洞

### LOGIC-AUTH-001: 认证绕过
**检查要点**:
- 关键操作缺少认证检查
- 认证逻辑可被绕过
- Token 验证不完整

**检测场景**:
```go
// ❌ 危险: 管理员接口未验证用户身份
func DeleteUser(userID int64) error {
    return db.Delete("users", userID)
}

// ✅ 正确: 验证调用者权限
func DeleteUser(ctx context.Context, userID int64) error {
    caller := GetCallerFromContext(ctx)
    if !caller.IsAdmin() {
        return ErrUnauthorized
    }
    return db.Delete("users", userID)
}
```

**风险**: 任何人都可以调用删除用户接口

---

### LOGIC-AUTH-002: 水平越权
**检查要点**:
- 只验证是否登录,未验证资源归属
- 缺少所有权检查
- 通过修改参数访问他人数据

**检测场景**:
```go
// ❌ 危险: 未检查订单是否属于当前用户
func GetOrder(ctx context.Context, orderID int64) (*Order, error) {
    userID := GetUserIDFromContext(ctx)
    if userID == 0 {
        return nil, ErrUnauthorized
    }
    // 只验证了登录,未验证订单归属
    return orderModel.FindOne(ctx, orderID)
}

// ✅ 正确: 验证资源归属
func GetOrder(ctx context.Context, orderID int64) (*Order, error) {
    userID := GetUserIDFromContext(ctx)
    if userID == 0 {
        return nil, ErrUnauthorized
    }
    order, err := orderModel.FindOne(ctx, orderID)
    if err != nil {
        return nil, err
    }
    // 检查订单是否属于当前用户
    if order.UserID != userID {
        return nil, ErrForbidden
    }
    return order, nil
}
```

**风险**: 用户 A 可以通过修改 orderID 查看用户 B 的订单

---

### LOGIC-AUTH-003: 垂直越权
**检查要点**:
- 普通用户可访问管理员功能
- 角色验证缺失或不完整
- 权限提升漏洞

**检测场景**:
```php
// ❌ 危险: 未验证管理员权限
public function deleteProduct(int $productId): bool
{
    // 只要登录就能删除商品
    if (!Auth::check()) {
        throw new UnauthorizedException();
    }
    return Product::destroy($productId);
}

// ✅ 正确: 验证管理员权限
public function deleteProduct(int $productId): bool
{
    $user = Auth::user();
    if (!$user->hasRole('admin')) {
        throw new ForbiddenException('需要管理员权限');
    }
    return Product::destroy($productId);
}
```

**风险**: 普通用户可以删除商品

---

## 💰 支付与交易逻辑漏洞

### LOGIC-PAY-001: 金额篡改
**检查要点**:
- 前端传递的金额未在后端重新计算
- 价格从客户端获取
- 缺少金额校验

**检测场景**:
```go
// ❌ 危险: 直接使用客户端传递的金额
func CreateOrder(req *CreateOrderReq) error {
    order := &Order{
        UserID: req.UserID,
        Amount: req.Amount, // 客户端传递,可被篡改
    }
    return orderModel.Insert(order)
}

// ✅ 正确: 后端重新计算金额
func CreateOrder(req *CreateOrderReq) error {
    // 后端重新计算总金额
    var totalAmount float64
    for _, item := range req.Items {
        product, _ := productModel.FindOne(item.ProductID)
        totalAmount += product.Price * float64(item.Quantity)
    }
    
    order := &Order{
        UserID: req.UserID,
        Amount: totalAmount, // 后端计算的金额
        Items:  req.Items,
    }
    return orderModel.Insert(order)
}
```

**风险**: 攻击者可以篡改价格为 0.01 元下单

---

### LOGIC-PAY-002: 重复支付
**检查要点**:
- 缺少幂等性校验
- 同一订单可重复支付
- 未检查订单状态

**检测场景**:
```go
// ❌ 危险: 未检查订单状态
func ProcessPayment(orderID int64, amount float64) error {
    order, _ := orderModel.FindOne(orderID)
    // 未检查订单是否已支付
    return paymentService.Pay(order, amount)
}

// ✅ 正确: 检查订单状态并加锁
func ProcessPayment(orderID int64, amount float64) error {
    // 使用分布式锁防止并发支付
    lock := redis.Lock(fmt.Sprintf("order:pay:%d", orderID))
    if !lock.Acquire() {
        return ErrOrderLocked
    }
    defer lock.Release()
    
    order, _ := orderModel.FindOne(orderID)
    // 检查订单状态
    if order.Status == StatusPaid {
        return ErrOrderAlreadyPaid
    }
    
    err := paymentService.Pay(order, amount)
    if err == nil {
        order.Status = StatusPaid
        orderModel.Update(order)
    }
    return err
}
```

**风险**: 用户可能因网络问题重复支付同一订单

---

### LOGIC-PAY-003: 负数金额
**检查要点**:
- 未验证金额为正数
- 可以使用负数金额
- 导致退款漏洞

**检测场景**:
```php
// ❌ 危险: 未验证金额为正数
public function recharge(int $userId, float $amount): bool
{
    $user = User::find($userId);
    $user->balance += $amount; // 如果 $amount 为负数会扣款
    return $user->save();
}

// ✅ 正确: 验证金额为正数
public function recharge(int $userId, float $amount): bool
{
    if ($amount <= 0) {
        throw new InvalidArgumentException('充值金额必须大于0');
    }
    
    $user = User::find($userId);
    $user->balance += $amount;
    return $user->save();
}
```

**风险**: 攻击者可以传递负数金额扣除用户余额

---

## 🔄 状态机与流程漏洞

### LOGIC-STATE-001: 状态跳转绕过
**检查要点**:
- 状态可以任意跳转
- 缺少状态机验证
- 逆向流程未限制

**检测场景**:
```go
// ❌ 危险: 未验证状态转换合法性
func UpdateOrderStatus(orderID int64, newStatus string) error {
    return orderModel.Update(orderID, map[string]interface{}{
        "status": newStatus, // 可以从任意状态跳转到任意状态
    })
}

// ✅ 正确: 验证状态转换合法性
func UpdateOrderStatus(orderID int64, newStatus string) error {
    order, _ := orderModel.FindOne(orderID)
    
    // 定义合法的状态转换
    validTransitions := map[string][]string{
        "pending":    {"paid", "cancelled"},
        "paid":       {"shipped"},
        "shipped":    {"delivered"},
        "delivered":  {"completed"},
        "cancelled":  {}, // 已取消订单不能再转换
        "completed":  {}, // 已完成订单不能再转换
    }
    
    allowedStates := validTransitions[order.Status]
    if !contains(allowedStates, newStatus) {
        return fmt.Errorf("不允许从 %s 转换到 %s", order.Status, newStatus)
    }
    
    return orderModel.Update(orderID, map[string]interface{}{
        "status": newStatus,
    })
}
```

**风险**: 订单可以从"已完成"回退到"未支付"

---

### LOGIC-STATE-002: 时序竞争
**检查要点**:
- 并发操作导致状态不一致
- 缺少原子性操作
- 缺少并发一致性保障 (如原子更新、锁、幂等控制)

**检测场景**:
```go
// ❌ 危险: 库存扣减未使用原子操作
func DeductStock(productID int64, quantity int) error {
    product, _ := productModel.FindOne(productID)
    if product.Stock < quantity {
        return ErrInsufficientStock
    }
    // 时序竞争: 两个请求同时执行到这里,都认为库存充足
    product.Stock -= quantity
    return productModel.Update(product)
}

// ✅ 正确: 使用原子操作或行锁
func DeductStock(productID int64, quantity int) error {
    // 方式 1: 使用 SQL 原子操作
    result := db.Exec(`
        UPDATE products 
        SET stock = stock - ? 
        WHERE id = ? AND stock >= ?
    `, quantity, productID, quantity)
    
    if result.RowsAffected == 0 {
        return ErrInsufficientStock
    }
    return nil
    
    // 方式 2: 使用分布式锁
    // lock := redis.Lock(fmt.Sprintf("product:stock:%d", productID))
    // defer lock.Release()
}
```

**风险**: 超卖问题,库存为 1,但 2 个用户都购买成功

---

## 🔢 数值计算漏洞

### LOGIC-CALC-001: 整数溢出
**检查要点**:
- 大数相加未检查溢出
- 使用 int32 存储大数值
- 乘法运算溢出

**检测场景**:
```go
// ❌ 危险: int32 可能溢出
func CalculateTotalPoints(basePoints int32, multiplier int32) int32 {
    return basePoints * multiplier // 可能溢出
}

// ✅ 正确: 使用 int64 或检查溢出
func CalculateTotalPoints(basePoints int64, multiplier int64) (int64, error) {
    if multiplier > 0 && basePoints > math.MaxInt64/multiplier {
        return 0, ErrIntegerOverflow
    }
    return basePoints * multiplier, nil
}
```

**风险**: 积分计算溢出变成负数

---

### LOGIC-CALC-002: 浮点数精度问题
**检查要点**:
- 使用 float 进行金额计算
- 未使用定点数
- 精度丢失导致金额错误

**检测场景**:
```php
// ❌ 危险: 使用浮点数计算金额
$totalAmount = 0.0;
foreach ($items as $item) {
    $totalAmount += $item['price'] * $item['quantity']; // 精度丢失
}

// ✅ 正确: 使用整数分为单位
$totalAmountCents = 0;
foreach ($items as $item) {
    $priceCents = (int)($item['price'] * 100); // 转换为分
    $totalAmountCents += $priceCents * $item['quantity'];
}
$totalAmount = $totalAmountCents / 100.0;
```

**风险**: 累计误差导致金额计算错误

---

### LOGIC-CALC-003: 除零错误
**检查要点**:
- 除法运算未检查除数为零
- 百分比计算可能除零

**检测场景**:
```go
// ❌ 危险: 未检查除数为零
func CalculateSuccessRate(successCount, totalCount int) float64 {
    return float64(successCount) / float64(totalCount) // totalCount 可能为 0
}

// ✅ 正确: 检查除数为零
func CalculateSuccessRate(successCount, totalCount int) float64 {
    if totalCount == 0 {
        return 0.0
    }
    return float64(successCount) / float64(totalCount)
}
```

**风险**: 程序 panic 或返回 NaN

---

## 📝 业务逻辑漏洞

### LOGIC-BIZ-001: 优惠券叠加
**检查要点**:
- 多个优惠券可同时使用
- 优惠金额超过订单总额
- 优惠后金额为负数

**检测场景**:
```go
// ❌ 危险: 未限制优惠券叠加
func ApplyCoupon(orderAmount float64, coupons []Coupon) float64 {
    for _, coupon := range coupons {
        orderAmount -= coupon.DiscountAmount
    }
    return orderAmount // 可能为负数
}

// ✅ 正确: 限制优惠券使用规则
func ApplyCoupon(orderAmount float64, coupons []Coupon) (float64, error) {
    if len(coupons) > 1 {
        return 0, ErrMultipleCouponsNotAllowed
    }
    
    totalDiscount := 0.0
    for _, coupon := range coupons {
        // 检查优惠券是否可用
        if !coupon.IsValid() {
            return 0, ErrInvalidCoupon
        }
        totalDiscount += coupon.DiscountAmount
    }
    
    // 确保优惠后金额不为负数
    finalAmount := orderAmount - totalDiscount
    if finalAmount < 0 {
        finalAmount = 0
    }
    
    return finalAmount, nil
}
```

**风险**: 用户使用多张优惠券导致订单金额为负数

---

### LOGIC-BIZ-002: 批量操作未限制
**检查要点**:
- 批量操作无数量限制
- 可能导致资源耗尽
- 影响系统性能

**检测场景**:
```php
// ❌ 危险: 批量删除无限制
public function batchDelete(array $userIds): bool
{
    return User::whereIn('id', $userIds)->delete();
}

// ✅ 正确: 限制批量操作数量
public function batchDelete(array $userIds): bool
{
    if (count($userIds) > 100) {
        throw new InvalidArgumentException('单次最多删除100个用户');
    }
    
    // 使用任一一致性方案确保结果正确 (事务/原子 SQL/锁)
    DB::transaction(function () use ($userIds) {
        User::whereIn('id', $userIds)->delete();
    });
    
    return true;
}
```

**风险**: 攻击者一次删除数万用户导致数据库锁表

---

## 🔍 检测方法

### 1. 边界值测试
- 最大值、最小值、零值
- 空字符串、空数组、null
- 负数、溢出值

### 2. 状态转换测试
- 尝试非法的状态转换
- 并发场景下的状态一致性
- 逆向流程测试

### 3. 权限边界测试
- 未登录访问
- 普通用户访问管理功能
- 用户 A 访问用户 B 的资源

### 4. 金额计算测试
- 负数金额
- 极大金额
- 精度损失场景
- 优惠券叠加

### 5. 并发场景测试
- 同一资源的并发修改
- 库存扣减
- 积分变更
- 订单支付

---

## 📊 逻辑漏洞报告模板

```markdown
### 逻辑漏洞 #1: [漏洞名称]

**漏洞类型**: [权限绕过/状态机错误/条件判断错误/金额篡改/时序竞争]

**严重级别**: 🔴 Critical

**位置**: `文件路径:行号`

**漏洞描述**:
[详细描述漏洞的本质]

**漏洞代码**:
```[language]
[有漏洞的代码]
```

**攻击场景**:
1. [攻击者如何利用此漏洞]
2. [具体的攻击步骤]
3. [可能造成的危害]

**复现步骤**:
1. [如何复现此漏洞]
2. [需要的前置条件]

**风险影响**:
- **影响范围**: [哪些功能受影响]
- **严重后果**: [数据泄露/资金损失/权限绕过等]
- **发生概率**: [高/中/低]

**修复方案**:
```[language]
[修复后的代码,附带详细注释]
```

**验证方法**:
- [ ] 单元测试覆盖边界情况
- [ ] 并发测试
- [ ] 权限测试
- [ ] 人工渗透测试

**参考规则**: LOGIC-XXX-001
```

---

## 🎯 使用建议

1. **优先级排序**: 先检查支付、权限、敏感数据相关逻辑
2. **业务理解**: 深入理解业务流程和状态机
3. **边界测试**: 重点关注边界值和异常情况
4. **并发考虑**: 思考并发场景下的数据一致性
5. **攻击者视角**: 站在攻击者角度思考如何绕过限制

---

**重要提醒**: 逻辑漏洞的检测需要深入理解业务逻辑,不能仅依靠工具。审查时要模拟攻击者思维,主动寻找绕过和滥用的可能性。
