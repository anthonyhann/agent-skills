# PHP 核心规范

## PHP-CORE-001: 严格比较优先

**规则描述**: 优先使用严格比较运算符 (`===`, `!==`) 而不是松散比较 (`==`, `!=`),避免类型强制转换导致的意外行为。

**检查要点**:

- ❌ 使用 `==` 或 `!=` 进行比较

- ❌ 在条件判断中使用松散比较

- ✅ 使用 `===` 或 `!==` 进行严格比较

- ✅ 明确类型检查后再比较

**严重级别**: 🟢 Info (建议优化，不强制修改)

**正例**:

```php

// ✅ 严格比较
if ($user->id === 0) {
    // 只有当 id 确实为整数 0 时才执行
}

if ($status !== null) {
    // 只有当 status 不是 null 时才执行
}

if (in_array($role, ['admin', 'editor'], true)) { // 第三个参数为 true,严格比较
    // 严格匹配角色
}
```

**反例**:

```php

// ❌ 松散比较,可能导致意外行为
if ($user->id == 0) {
    // false, null, '0', [] 都会匹配
}

if ($status != null) {
    // 0, false, '' 也会被认为不等于 null
}

if (in_array($role, ['admin', 'editor'])) {
    // '0', 0 都可能匹配 'admin'
}
```

**危险示例**:

```php

// 密码验证漏洞
$input_password = $_POST['password'];
$stored_password = getUserPassword($user_id);

if ($input_password == $stored_password) { // ❌ 危险
    // 如果 stored_password 是 '0',则任何 false、null、0、'0' 都能通过验证
}

// 应该使用:
if (hash_equals($stored_password, hash('sha256', $input_password))) { // ✅ 安全
    // 密码验证
}
```

---

## PHP-CORE-002: 类型声明

**规则描述**: 使用类型提示 (type hints) 和返回类型声明,提高代码健壮性和可读性。

**检查要点**:

- ❌ 函数参数缺少类型声明

- ❌ 函数缺少返回类型声明

- ❌ 使用 `mixed` 类型表示未明确的类型

- ✅ 所有参数有类型声明

- ✅ 所有函数有返回类型声明

- ✅ 使用具体类型而非 `mixed`

**严重级别**: 🟡 Suggestion

**正例**:

```php

// ✅ 完整的类型声明
class UserService
{
    public function createUser(string $name, string $email, int $age): User
    {
        // 实现
        return new User($name, $email, $age);
    }

    public function getUserById(int $userId): ?User // 可空返回值
    {
        // 可能返回 null
        return User::find($userId);
    }

    public function deleteUser(int $userId): bool
    {
        // 返回布尔值
        return User::destroy($userId);
    }
}
```

**反例**:

```php

// ❌ 缺少类型声明
class UserService
{
    public function createUser($name, $email, $age) // 缺少参数类型和返回类型
    {
        return new User($name, $email, $age);
    }

    public function getUserById($userId) // 缺少类型声明
    {
        return User::find($userId);
    }
}
```

---

## PHP-CORE-003: 异常处理

**规则描述**: 使用异常处理错误,而不是返回 false、null 或错误码。遵循 PSR 异常规范。

**检查要点**:

- ❌ 使用 false、-1 表示错误

- ❌ 使用 null 表示失败

- ❌ 吞掉异常不处理

- ✅ 抛出具体的异常类型

- ✅ 异常包含有意义的错误信息

- ✅ 在适当的层级捕获异常

**严重级别**: 🟡 Suggestion

**正例**:

```php

// ✅ 使用异常
class UserService
{
    public function createUser(string $name, string $email): User
    {
        if (empty($name)) {
            throw new InvalidArgumentException('用户名不能为空');
        }

        if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
            throw new InvalidArgumentException('邮箱格式不正确');
        }

        $user = User::create(['name' => $name, 'email' => $email]);

        if (!$user) {
            throw new RuntimeException('用户创建失败');
        }

        return $user;
    }
}

// 调用方处理异常
try {
    $user = $userService->createUser($name, $email);
} catch (InvalidArgumentException $e) {
    // 处理参数错误
    return response()->json(['error' => $e->getMessage()], 400);
} catch (RuntimeException $e) {
    // 处理运行时错误
    Log::error('用户创建失败', ['error' => $e->getMessage()]);
    return response()->json(['error' => '系统错误'], 500);
}
```

**反例**:

```php

// ❌ 使用错误码
class UserService
{
    public function createUser(string $name, string $email)
    {
        if (empty($name)) {
            return false; // ❌ 使用 false 表示错误,调用方难以区分错误类型
        }

        if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
            return null; // ❌ 使用 null 表示错误
        }

        $user = User::create(['name' => $name, 'email' => $email]);

        if (!$user) {
            return -1; // ❌ 使用错误码
        }

        return $user;
    }
}
```

---

## PHP-CORE-004: 依赖注入

**规则描述**: 使用依赖注入而不是全局状态或静态调用,便于测试和解耦。

**检查要点**:

- ❌ 在类中直接 new 依赖对象

- ❌ 使用全局变量

- ❌ 过度使用静态方法

- ✅ 通过构造函数注入依赖

- ✅ 使用接口而非具体实现

- ✅ 依赖容器管理对象

**严重级别**: 🟡 Suggestion

**正例**:

```php

// ✅ 使用依赖注入
class OrderService
{
    private UserRepositoryInterface $userRepository;
    private EmailServiceInterface $emailService;

    public function __construct(
        UserRepositoryInterface $userRepository,
        EmailServiceInterface $emailService
    ) {
        $this->userRepository = $userRepository;
        $this->emailService = $emailService;
    }

    public function createOrder(int $userId, array $items): Order
    {
        $user = $this->userRepository->find($userId);
        $order = Order::create(['user_id' => $userId, 'items' => $items]);
        $this->emailService->sendOrderConfirmation($user, $order);
        return $order;
    }
}
```

**反例**:

```php

// ❌ 硬编码依赖
class OrderService
{
    public function createOrder(int $userId, array $items): Order
    {
        // ❌ 在方法中直接 new 依赖
        $userRepository = new UserRepository();
        $user = $userRepository->find($userId);

        $order = Order::create(['user_id' => $userId, 'items' => $items]);

        // ❌ 使用全局函数
        sendEmail($user->email, 'Order Confirmation');

        return $order;
    }
}
```

---

## PHP-CORE-005: PSR 标准遵循

**规则描述**: 遵循 PSR-1 (基本编码标准)、PSR-12 (编码风格) 和 PSR-4 (自动加载) 规范。

**检查要点**:

- ❌ 类名不使用大驼峰 (PascalCase)

- ❌ 方法名不使用小驼峰 (camelCase)

- ❌ 常量不使用全大写加下划线

- ❌ 文件编码不是 UTF-8

- ✅ 遵循 PSR-1 命名规范

- ✅ 遵循 PSR-12 格式规范

- ✅ 遵循 PSR-4 自动加载规范

**严重级别**: 🟡 Suggestion

**正例**:

```php

<?php

declare(strict_types=1);

namespace App\Services;

use App\Models\User;
use App\Repositories\UserRepositoryInterface;

class UserService
{
    private const MAX_LOGIN_ATTEMPTS = 5;

    private UserRepositoryInterface $userRepository;

    public function __construct(UserRepositoryInterface $userRepository)
    {
        $this->userRepository = $userRepository;
    }

    public function authenticateUser(string $email, string $password): ?User
    {
        // 实现
    }

    private function isAccountLocked(User $user): bool
    {
        return $user->login_attempts >= self::MAX_LOGIN_ATTEMPTS;
    }
}
```

**反例**:

```php

<?php
// ❌ 缺少 declare(strict_types=1)
// ❌ 缺少命名空间

class user_service // ❌ 类名应该是大驼峰
{
    private const max_login_attempts = 5; // ❌ 常量应该全大写

    public function AuthenticateUser($email, $password) // ❌ 方法名不一致
    {
        // 实现
    }

    private function is_account_locked($user) // ❌ 方法名应该是小驼峰
    {
        return $user->login_attempts >= self::max_login_attempts;
    }
}
```

---

## PHP-CORE-006: 空值检查

**规则描述**: 明确处理 null 值,使用 null 合并运算符 (`??`) 和空值合并赋值运算符 (`??=`)。

**检查要点**:

- ❌ 使用 `isset()` 检查但不处理 null

- ❌ 使用三元运算符处理默认值

- ✅ 使用 `??` 运算符

- ✅ 使用 `??=` 运算符

- ✅ 使用 `?` 声明可空类型

**严重级别**: 🟢 Nice to Have

**正例**:

```php

// ✅ 使用 null 合并运算符
$username = $request->input('username') ?? 'guest';

// ✅ 使用 null 合并赋值运算符
$this->cache ??= new Cache();

// ✅ 可空参数类型
public function getUser(?int $userId): ?User
{
    if ($userId === null) {
        return null;
    }
    return User::find($userId);
}
```

**反例**:

```php

// ❌ 使用繁琐的三元运算符
$username = isset($request->input('username')) ? $request->input('username') : 'guest';

// ❌ 使用繁琐的条件判断
if (!isset($this->cache)) {
    $this->cache = new Cache();
}

// ❌ 未声明可空类型
public function getUser($userId)
{
    if ($userId === null) {
        return null;
    }
    return User::find($userId);
}
```

---

## PHP-CORE-007: 数组解构

**规则描述**: 使用数组解构和列表赋值提高代码可读性。

**检查要点**:

- ❌ 使用数字索引访问数组元素

- ✅ 使用数组解构

- ✅ 使用命名参数

**严重级别**: 🟢 Nice to Have

**正例**:

```php

// ✅ 使用数组解构
[$width, $height] = getImageSize($image);

// ✅ 使用命名键解构
['name' => $name, 'email' => $email] = $userData;

// ✅ 使用命名参数 (PHP 8.0+)
function createUser(string $name, string $email, int $age = 18) {
    // 实现
}

createUser(name: 'John', email: 'john@example.com', age: 25);
```

**反例**:

```php

// ❌ 使用数字索引
$size = getImageSize($image);
$width = $size[0];
$height = $size[1];

// ❌ 使用数字索引访问
$name = $userData['name'];
$email = $userData['email'];
```

---

## PHP-CORE-008: 禁止使用错误抑制符 (@)

**规则描述**: 严禁使用 `@` 错误抑制符来隐藏错误和警告。错误抑制会掩盖潜在问题,导致难以调试,且会显著降低性能。

**检查要点**:

- ❌ 使用 `@` 抑制函数错误 (如 `@json_encode()`, `@file_get_contents()`)

- ❌ 使用 `@` 抑制变量未定义警告

- ❌ 使用 `@` 隐藏任何类型的错误

- ✅ 使用 try-catch 处理异常

- ✅ 使用函数返回值检查错误

- ✅ 使用 `isset()` 检查变量是否存在

- ✅ 配置合适的错误报告级别

**严重级别**: 🔴 Critical (影响调试和性能)

**正例**:

```php

// ✅ 使用异常处理
try {
    $data = json_decode($jsonString, true, 512, JSON_THROW_ON_ERROR);
} catch (JsonException $e) {
    Log::error('JSON 解析失败', ['error' => $e->getMessage()]);
    throw new RuntimeException('数据格式错误');
}

// ✅ 检查文件是否存在
if (file_exists($filePath)) {
    $content = file_get_contents($filePath);
} else {
    throw new FileNotFoundException("文件不存在: {$filePath}");
}

// ✅ 检查变量是否存在
$username = $data['username'] ?? 'guest';

// ✅ 使用返回值检查
$result = json_decode($jsonString, true);
if (json_last_error() !== JSON_ERROR_NONE) {
    throw new RuntimeException('JSON 解析失败: ' . json_last_error_msg());
}

// ✅ 使用 null 合并运算符
$config = $request->get('config') ?? $this->getDefaultConfig();
```

**反例**:

```php

// ❌ 使用 @ 抑制错误
$data = @json_encode($array); // 隐藏 JSON 编码错误,无法发现数据问题

// ❌ 抑制文件操作错误
$content = @file_get_contents($filePath); // 文件不存在或无权限时返回 false,但错误被隐藏

// ❌ 抑制数组索引错误
$value = @$array['undefined_key']; // 隐藏未定义键的警告

// ❌ 抑制数据库错误
@$pdo->query($sql); // 隐藏 SQL 错误,导致数据问题无法发现

// ❌ 抑制类方法调用错误
$result = @$object->method(); // 如果对象为 null 或方法不存在,错误被隐藏
```

**性能影响**:

```php

// 性能测试对比
// 使用 @ 的性能开销约为正常调用的 3-5 倍

// ❌ 慢: 使用 @ 抑制错误 (每次调用增加约 5-10 微秒)
for ($i = 0; $i < 10000; $i++) {
    $result = @json_encode($data);
}

// ✅ 快: 正常调用
for ($i = 0; $i < 10000; $i++) {
    $result = json_encode($data);
}
```

**安全隐患**:

```php

// ❌ 危险: 抑制数据库错误可能导致 SQL 注入未被发现
$userId = $_GET['id'];
@$db->query("SELECT * FROM users WHERE id = {$userId}"); // SQL 注入错误被隐藏

// ✅ 安全: 使用异常处理
try {
    $stmt = $db->prepare("SELECT * FROM users WHERE id = ?");
    $stmt->execute([$userId]);
} catch (PDOException $e) {
    Log::error('数据库查询失败', ['error' => $e->getMessage()]);
    throw new DatabaseException('查询失败');
}
```

**调试困难示例**:

```php

// ❌ 难以调试
class PaymentService
{
    public function processPayment(array $orderData): bool
    {
        $amount = @$orderData['amount']; // 如果键不存在,返回 null,但没有警告
        $currency = @$orderData['currency'];

        // 后续代码可能因为 null 值出现奇怪的行为,但无法追溯到根源
        return $this->chargeCard($amount, $currency);
    }
}

// ✅ 易于调试
class PaymentService
{
    public function processPayment(array $orderData): bool
    {
        if (!isset($orderData['amount']) || !isset($orderData['currency'])) {
            throw new InvalidArgumentException('订单数据不完整,缺少必要字段');
        }

        $amount = $orderData['amount'];
        $currency = $orderData['currency'];

        return $this->chargeCard($amount, $currency);
    }
}
```

**唯一例外情况**:

```php

// ⚠️ 极少数情况下可以使用 @,但必须有充分理由和注释说明
// 例如: PHP 核心函数的已知警告,且已有其他方式处理错误

// 可接受的使用场景 (需要注释说明原因)
// 注意: unlink() 在文件不存在时会触发警告,但返回值已经能判断成功与否
@unlink($tempFile); // 临时文件可能已被删除,忽略警告
if (file_exists($tempFile)) {
    // 备用删除方法
    Log::warning('临时文件删除失败', ['file' => $tempFile]);
}

// 更好的做法:
if (file_exists($tempFile)) {
    unlink($tempFile);
}
```

**替代方案总结**:

| 场景 | ❌ 使用 @ | ✅ 正确做法 |

| ------ | ---------- | ------------ |

| JSON 编码/解码 | `@json_encode()` | `json_encode() + json_last_error()` 或 `JSON_THROW_ON_ERROR` |

| 文件操作 | `@file_get_contents()` | `file_exists()` + `file_get_contents()` |

| 数组访问 | `@$array['key']` | `$array['key'] ?? null` 或 `isset($array['key'])` |

| 变量检查 | `@$variable` | `$variable ?? null` 或 `isset($variable)` |

| 函数调用 | `@function()` | `try-catch` 或返回值检查 |

---

## PHP-CORE-009: 避免使用全局状态

**规则描述**: 避免使用全局变量、`$_SESSION`、`$_COOKIE` 等全局状态,使用依赖注入和服务容器。

**检查要点**:

- ❌ 直接使用 `$_SESSION`

- ❌ 直接使用 `$_COOKIE`

- ❌ 使用 `global` 关键字

- ✅ 使用 Request 对象

- ✅ 使用 Session facade 或服务

- ✅ 依赖注入

**严重级别**: 🟡 Suggestion

**正例**:

```php

// ✅ 使用 Request 对象
class AuthController
{
    public function login(Request $request)
    {
        $credentials = $request->only(['email', 'password']);

        if (Auth::attempt($credentials)) {
            $request->session()->regenerate();
            return redirect()->intended('dashboard');
        }

        return back()->withErrors(['email' => '登录失败']);
    }
}
```

**反例**:

```php

// ❌ 直接使用全局状态
class AuthController
{
    public function login()
    {
        $email = $_POST['email'];
        $password = $_POST['password'];

        if ($this->checkCredentials($email, $password)) {
            $_SESSION['user_id'] = $userId; // ❌ 直接使用 $_SESSION
            header('Location: /dashboard');
        }
    }
}
```

---

## PHP-CORE-010: 函数命名语义化

**规则描述**: 函数命名必须准确表达业务动作和对象,避免模糊、过度缩写或名不副实。命名应具备可读性,让审查者无需阅读实现细节即可理解函数意图。

**检查要点**:

- ❌ 使用模糊命名,如 `doWork`、`handleData`、`func1`

- ❌ 过度缩写,如 `calcAmt`、`updUsr`

- ❌ 函数名与真实行为不一致 (如 `getUser()` 内部执行删除)

- ❌ 布尔返回函数未使用 `is/has/can/should` 前缀

- ✅ 使用清晰动词 + 业务名词 (`createOrder`, `calculateFreightFee`)

- ✅ 命名可直接体现副作用和返回语义

- ✅ private 方法名体现内部职责,避免与 public API 风格雷同

**严重级别**: 🟡 Suggestion

### 标准动词词表

审查时按动词语义分类判断命名是否准确:

| 动词类别 | 推荐动词 | 适用场景 |

| --------- | --------- | --------- |

| 创建 | `create`, `build`, `generate`, `init` | 新建资源或对象 |

| 查询 | `get`, `find`, `fetch`, `load`, `query` | 获取数据 (`get` 单条, `find` 可能为空, `fetch` 远程, `query` 列表) |

| 更新 | `update`, `modify`, `set`, `refresh` | 修改现有数据 |

| 删除 | `delete`, `remove`, `destroy`, `clear` | 删除数据 |

| 校验 | `validate`, `check`, `verify`, `ensure` | 数据校验 |

| 转换 | `convert`, `transform`, `parse`, `format`, `map` | 格式转换 |

| 计算 | `calculate`, `compute`, `sum`, `count` | 数值运算 |

| 发送 | `send`, `notify`, `dispatch`, `emit`, `publish` | 消息/事件 |

| 过滤 | `filter`, `exclude`, `reject`, `select` | 集合筛选 |

### 布尔函数命名约定

返回 `bool` 的函数必须使用判断性前缀:

```php

// ✅ 正例: 使用 is/has/can/should 前缀
public function isActive(): bool { /* ... */ }
public function hasPermission(string $permission): bool { /* ... */ }
public function canRefund(Order $order): bool { /* ... */ }
public function shouldNotify(User $user): bool { /* ... */ }

// ❌ 反例: 无法从命名看出返回布尔值
public function active(): bool { /* ... */ }
public function checkPermission(string $permission): bool { /* ... */ }
```

### private 方法命名指导

private 方法侧重内部职责表达,可更具体:

```php

class OrderService
{
    public function createOrder(array $payload): Order
    {
        $this->validateOrderPayload($payload);
        $order = $this->buildOrderFromPayload($payload);
        $this->persistOrder($order);
        $this->dispatchOrderCreatedEvent($order);
        return $order;
    }

    private function validateOrderPayload(array $payload): void { /* ... */ }
    private function buildOrderFromPayload(array $payload): Order { /* ... */ }
    private function persistOrder(Order $order): void { /* ... */ }
    private function dispatchOrderCreatedEvent(Order $order): void { /* ... */ }
}
```

### 基础正例/反例

**正例**:

```php

public function createOrder(array $orderPayload): Order
{
    // 实现
}

public function calculateRefundAmount(Order $order): int
{
    // 实现
}
```

**反例**:

```php

public function doIt(array $data)
{
    // 含义不明确
}

public function proc($o)
{
    // 过度缩写
}
```

---

## PHP-CORE-011: 禁止深层嵌套控制流

**规则描述**: 禁止出现多层 `if/else/foreach/for/while/switch` 嵌套。嵌套层级建议不超过 3 层,超过后必须通过卫语句、拆分函数或策略映射重构。

**检查要点**:

- ❌ `if + foreach + if + if` 等深层嵌套

- ❌ 在循环体内继续叠加多个分支处理主业务

- ❌ 单函数过长且分支路径过多

- ✅ 使用 early return 降低缩进层级

- ✅ 拆分独立私有函数承载复杂分支

- ✅ 使用映射表/策略对象替代条件链

**严重级别**: 🔴 Critical (高复杂度易引入逻辑漏洞)

**正例**:

```php

public function settleOrder(?Order $order): void
{
    if ($order === null) {
        return;
    }

    if (!$order->isPaid()) {
        return;
    }

    foreach ($order->items as $_item) {
        $this->validateItem($_item);
        $this->settleItem($_item);
    }
}
```

**反例**:

```php

public function settleOrder($order): void
{
    if ($order) {
        if ($order->isPaid()) {
            foreach ($order->items as $item) {
                if ($item['quantity'] > 0) {
                    if ($item['stock'] >= $item['quantity']) {
                        // 五层嵌套
                    }
                }
            }
        }
    }
}
```

---

## PHP-CORE-012: 废弃代码必须标注 @deprecated

**规则描述**: 需要保留兼容窗口的废弃代码必须使用 `@deprecated` 明确标注,并提供替代方案、迁移提示和预期移除时间。没有兼容价值的废弃代码应直接删除。

**检查要点**:

- ❌ 废弃函数仍被保留但没有 `@deprecated`

- ❌ 标注废弃但缺少替代接口和迁移说明

- ❌ 长期保留死代码且无下线计划

- ✅ `@deprecated` 注释包含替代 API 与时间计划

- ✅ 在调用处给出过渡提示

**严重级别**: 🟡 Suggestion

**正例**:

```php

/**
 * @deprecated 2026-06-30 后移除,请改用 createOrderV2()
 * 迁移说明: 原 coupon_id 改为 coupons[]
 */
public function createOrderV1(array $payload): Order
{
    return $this->createOrderV2($payload);
}
```

**反例**:

```php

// 老接口,暂时保留
public function createOrderV1(array $payload): Order
{
    // ...
}
```

---

## PHP-CORE-013: array 入参必须有注释说明

**规则描述**: 函数存在 `array` 入参时,必须通过 PHPDoc 说明数组结构、字段含义、必填项、数据类型和示例,避免调用方误传导致线上错误。

**检查要点**:

- ❌ `array $data` 无任何结构说明

- ❌ 只写“数组参数”但无字段定义

- ❌ 未给出关键字段示例

- ✅ 使用 `@param array{...}` 描述数组 shape

- ✅ 复杂数组给出示例和约束 (必填/可选)

**严重级别**: 🔴 Critical (接口语义不清易导致逻辑错误)

**正例**:

```php

/**
 * @param array{
 *   user_id:int,
 *   items:array<int, array{sku_id:int, quantity:int}>,
 *   remark?:string
 * } $payload 下单参数
 * @example [
 *   'user_id' => 1001,
 *   'items' => [['sku_id' => 2001, 'quantity' => 2]],
 *   'remark' => '加急'
 * ]
 */
public function createOrder(array $payload): Order
{
    // 实现
}
```

**反例**:

```php

public function createOrder(array $data)
{
    // 无法知道 $data 结构
}
```

---

## PHP-CORE-014: throw Exception 可忽略 code 参数

**规则描述**: 抛出异常时可只保留 message,`code` 参数不是必填项。除非业务协议明确要求错误码,否则不应强制在 `throw new Exception()` 中传入无意义 code。但在特定场景下 code 有重要作用,需正确使用。

**检查要点**:

- ❌ 为满足形式统一,传入固定 `0` 或无业务含义的 code

- ❌ 将"异常必须有 code"作为审查硬规则

- ❌ code 与 message 表达的信息重复

- ✅ 允许 `throw new Exception('message')`

- ✅ 仅在业务明确依赖时补充 code 并说明来源

- ✅ API 响应场景使用自定义异常携带业务错误码

**严重级别**: 🟢 Nice to Have

### 何时不需要 code (默认)

大多数内部异常只需 message:

```php

// ✅ 内部逻辑异常,message 足够
if ($order === null) {
    throw new RuntimeException('订单不存在');
}

if (!$this->hasStock($skuId, $quantity)) {
    throw new LogicException('库存不足');
}
```

**反例**:

```php

if ($order === null) {
    throw new RuntimeException('订单不存在', 0); // 无业务意义
}

throw new RuntimeException('失败', 500); // code 与 HTTP 状态码混淆
```

### 何时需要 code (正向指引)

以下场景建议使用 code:

**1. API 接口需要返回业务错误码给调用方**:

```php

class BizException extends RuntimeException
{
    public function __construct(string $message, int $code)
    {
        parent::__construct($message, $code);
    }
}

// 对外 API 需要明确错误码
throw new BizException('优惠券已过期', 40001);
throw new BizException('库存不足', 40002);
throw new BizException('订单已取消,不可退款', 40003);
```

**2. 需要在 catch 侧按 code 分流处理**:

```php

try {
    $this->processPayment($order);
} catch (PaymentException $e) {
    switch ($e->getCode()) {
        case PaymentException::INSUFFICIENT_BALANCE:
            return $this->suggestRecharge($order);
        case PaymentException::CHANNEL_TIMEOUT:
            return $this->retryWithBackup($order);
        default:
            throw $e;
    }
}
```

**3. 异常需要映射到 HTTP 状态码**:

```php

class HttpException extends RuntimeException
{
    public static function notFound(string $message): self
    {
        return new self($message, 404);
    }

    public static function forbidden(string $message): self
    {
        return new self($message, 403);
    }
}
```

### catch 侧处理建议

```php

// ✅ 按异常类型捕获,而非依赖 code
try {
    $result = $service->execute($params);
} catch (ValidationException $e) {
    return $this->badRequest($e->getMessage());
} catch (BizException $e) {
    return $this->error($e->getCode(), $e->getMessage());
} catch (Throwable $e) {
    Log::error('系统异常', ['exception' => $e]);
    return $this->serverError('系统繁忙');
}
```

---

## PHP-CORE-015: 循环体临时变量使用下划线前缀

**规则描述**: 循环体内临时变量使用 `_` 前缀 (如 `$_item`, `$_a`),避免与主方法作用域变量重名引发覆盖和逻辑污染。PHP 没有块级作用域,循环变量在循环结束后仍然存在于当前函数作用域,极易造成隐蔽 bug。

**检查要点**:

- ❌ 循环中复用主作用域变量名

- ❌ 在循环中创建临时变量但未区分语义

- ❌ 嵌套循环中内外层使用相似变量名

- ❌ `for` 循环计数器使用业务语义变量名

- ✅ 循环临时变量使用 `_` 前缀

- ✅ 核心业务变量保持稳定命名,避免被覆盖

- ✅ 嵌套循环使用层级命名 (`$_outer`, `$_inner`)

**严重级别**: 🟡 Warning (变量覆盖 bug 隐蔽性高)

### 场景 1: 基础 foreach 循环

**正例**:

```php

$totalAmount = 0;
foreach ($items as $_item) {
    $_lineAmount = $_item['price'] * $_item['quantity'];
    $totalAmount += $_lineAmount;
}
```

**反例**:

```php

$amount = 0;
foreach ($items as $amount) { // 覆盖主变量!
    $amount = $amount['price'] * $amount['quantity'];
}
// 此处 $amount 不再是 0 也不是合计,而是最后一条记录的金额
```

### 场景 2: 嵌套循环命名

```php

// ✅ 使用层级化前缀区分
foreach ($orders as $_order) {
    foreach ($_order['items'] as $_orderItem) {
        $_subtotal = $_orderItem['price'] * $_orderItem['qty'];
        // ...
    }
}

// ❌ 嵌套中变量名模糊
foreach ($orders as $item) {     // $item 表示订单?
    foreach ($item['items'] as $item) {  // 覆盖外层 $item!
        // ...
    }
}
```

### 场景 3: for 循环计数器

```php

// ✅ 简短计数器可用 $i/$j/$k,不需要 _ 前缀,但避免用业务名
for ($i = 0; $i < count($items); $i++) {
    $_item = $items[$i];
    // ...
}

// ❌ 计数器使用业务名
for ($orderIndex = 0; $orderIndex < count($items); $orderIndex++) {
    // $orderIndex 循环结束后污染作用域
}
```

### 场景 4: array_map/array_filter 回调参数

```php

// ✅ 闭包参数天然隔离作用域,但仍建议与外层区分
$activeUsers = array_filter($users, function (array $_user): bool {
    return $_user['status'] === 'active';
});

// ✅ 箭头函数 (PHP 7.4+) 会捕获外层变量,更需注意命名隔离
$names = array_map(fn(array $_user) => $_user['name'], $users);
```

### 真实事故场景

```php

// 某电商结算模块 bug: 循环变量覆盖导致金额计算错误
$discount = 100; // 全局优惠金额

foreach ($coupons as $discount) { // 覆盖了全局优惠!
    // 处理每张优惠券...
}

// 此处 $discount 已不是 100,而是最后一张优惠券对象
$finalPrice = $totalPrice - $discount; // 🔴 逻辑错误: 类型不匹配
```

---

## PHP-CORE-016: Queue 队列常量命名与配置一致性

**规则描述**: `QueueTopic` 中的 `const` 常量名称必须与其字符串值**一一对应**（大写蛇形 `UPPER_SNAKE_CASE` ↔ 小写冒号分隔 `module:topic_name`）。调用 `\Service\Queue\Client::instance()->add($topic, $action)` 时,`$topic` 必须存在于 `conf/*Queue.php` 配置文件的 `TOPICS` 数组中,`$action` 必须声明在对应 topic 配置的 `actions` 数组内。不满足上述条件的队列定义属于**非法队列**,消息将无法被 Worker 消费,等同于消息丢失。新增 topic/action 常量后,必须同步更新 `conf/*Queue.php` 配置。

**文件发现策略**: `conf/*Queue.php` 是通配符表示,实际项目中可能存在 `conf/Queue.php`、`conf/OrderQueue.php`、`conf/DeliveryQueue.php` 等多个队列配置文件。审查时应:
1. 用 `find conf/ -name '*Queue.php'` 或 `glob conf/*Queue.php` 发现所有队列配置文件
2. 对每个 `add()` 调用的 topic,在所有 `*Queue.php` 文件的 `TOPICS` 数组中搜索匹配项
3. topic 只需在任一 `*Queue.php` 文件中注册即可,无需在所有文件中都注册

**严重级别**: 🔴 Critical (队列消息丢失 / 不消费故障风险)

**故障案例**: [2026.03.03 app 自配送订单配送状态回传复盘](https://kb.example.com/page/2749327780) — app_saas 侧 `service/Queue/Client.php` 分片代码未从 saas 同步,生成的 channel key 不正确,导致 97,587 条配送回传队列消息未执行,影响时长 2.5 小时。

**检查要点**:

- ❌ `QueueTopic` const 名称与值不对应 (如 `const FOO = 'bar:baz'` 但常量名不是 `BAR_BAZ`)

- ❌ 使用字符串字面量而非 `QueueTopic` 常量调用 `Client::instance()->add()`

- ❌ topic 在 `QueueTopic` 中定义了常量,但未在 `conf/*Queue.php` 的 `TOPICS` 中注册

- ❌ action 在 `QueueTopic` 中定义了常量,但未添加到对应 topic 配置的 `actions` 数组中

- ❌ app_saas 与 saas 的 `QueueTopic.php`、`conf/*Queue.php`、`service/Queue/Client.php` 存在未同步的差异

- ✅ 常量名与值一一对应: `const DELIVERY_CALLBACK = 'delivery:callback'`

- ✅ `Client::instance()->add()` 使用 `QueueTopic` 常量而非字符串字面量

- ✅ 新增 topic 后同步更新 `conf/*Queue.php` TOPICS 注册和 actions 声明

- ✅ app_saas 与 saas 的队列相关文件保持同步

**命名对应规则**:

```text

QueueTopic const 名称          →  字符串值
─────────────────────────────────────────
DELIVERY_CALLBACK             →  'delivery:callback'
ORDER_RESAVE_CHANNEL_MEITUAN  →  'order:resave_channel_meituan'
MONITOR_DELIVERY_CONFIRM      →  'monitor:delivery_confirm'

Action 常量 (ACTION_ 前缀)     →  字符串值
─────────────────────────────────────────
ACTION_DEFAULT                →  'default'
ACTION_CHECK                  →  'check'
ACTION_WEIMOB_CALLBACK        →  'weimob_callback'
```

**正例** (完整链路: 定义常量 → 注册配置 → 调用 add):

```php

// ✅ 步骤 1: 在 QueueTopic 中定义常量,名称与值一一对应
class QueueTopic
{
    const DELIVERY_CALLBACK = 'delivery:callback';  // 名称 = 值的大写蛇形
    const ACTION_DEFAULT    = 'default';
    const ACTION_CHECK      = 'check';
}

// ✅ 步骤 2: 在 conf/*Queue.php 的 TOPICS 中注册 topic 和 actions
return [
    'TOPICS' => [
        QueueTopic::DELIVERY_CALLBACK => [
            'type'    => Queue::TYPE_DELAY,
            'actions' => [
                QueueTopic::ACTION_DEFAULT,   // 必须在此声明
                QueueTopic::ACTION_CHECK,     // 每个要用的 action 都要声明
            ],
            'processNum' => 8,
        ],
    ],
];

// ✅ 步骤 3: 使用 QueueTopic 常量调用 add
\Service\Queue\Client::instance()->add(
    QueueTopic::DELIVERY_CALLBACK,   // topic 常量
    QueueTopic::ACTION_DEFAULT,      // action 常量
    ['order_id' => $orderId]
);
```

**反例 1** (使用字符串字面量,绕过常量检查):

```php

// ❌ 直接使用字符串,无法被静态分析和 IDE 追踪,拼写错误无法发现
\Service\Queue\Client::instance()->add(
    'delivery:callbck',   // 拼写错误! 实际 topic 是 'delivery:callback'
    'default',
    ['order_id' => $orderId]
);
```

**反例 2** (定义了常量但未在 conf/*Queue.php 注册):

```php

// QueueTopic.php 中定义了新常量
class QueueTopic
{
    const ORDER_NEW_FEATURE = 'order:new_feature';
}

// conf/*Queue.php TOPICS 中未注册 ORDER_NEW_FEATURE
// ❌ Worker 不认识这个 topic,消息投递后永远不会被消费

\Service\Queue\Client::instance()->add(
    QueueTopic::ORDER_NEW_FEATURE,   // topic 未在 conf/*Queue.php 注册
    QueueTopic::ACTION_DEFAULT,
    $data
);
// 结果: 消息进入 Redis 但无 Worker 消费,等同于消息丢失
```

**反例 3** (action 未在 topic 配置中声明):

```php

// conf/*Queue.php 中 DELIVERY_CALLBACK 的 actions 只声明了 ACTION_DEFAULT
QueueTopic::DELIVERY_CALLBACK => [
    'actions' => [
        QueueTopic::ACTION_DEFAULT,
        // 未声明 ACTION_CHECK
    ],
],

// ❌ 使用了未声明的 action
\Service\Queue\Client::instance()->add(
    QueueTopic::DELIVERY_CALLBACK,
    QueueTopic::ACTION_CHECK,    // action 未在 TOPICS 配置中声明
    $data
);
// 结果: Worker 收到消息后无法匹配 action,消息被跳过或报错
```

---

## PHP-CORE-016A: Queue 队列类型 TYPE_DELAY 与 add() 第四参数一致性

**规则描述**: `\Service\Queue\Client::instance()->add($topic, $action, $data, $ttl)` 的第四个参数 `$ttl` 为延迟执行时间（秒）。队列类型有两类: `Queue::TYPE_DELAY`（延迟队列）和 `Queue::TYPE_REAL`（实时队列）。当 `$ttl` 有传值（> 0）时,说明该消息需要延迟消费,对应的 `conf/*Queue.php` 中该 topic 的配置 `type` **必须**为 `Queue::TYPE_DELAY`;若 `type` 为 `TYPE_REAL`（实时队列）,延迟消息不会被消费,导致队列积压。不传 `$ttl` 参数时,延迟队列和实时队列均无影响,不做强制校验。

**严重级别**: 🔴 Critical (消息积压 / 队列积压风险)

**检查要点**:

- ❌ `add()` 传了第四参数 `$ttl`（> 0）,但 `conf/*Queue.php` 中该 topic 的 `type` 配置为 `Queue::TYPE_REAL`（实时队列）,延迟消息不会被消费,导致队列积压

- ❌ `add()` 传了 `$ttl` 但值为 0 或负数（延迟参数无效,应修正 `$ttl` 值）

- ✅ `add()` 传了 `$ttl`（> 0）且 `conf/*Queue.php` 中该 topic 的 `type` 为 `Queue::TYPE_DELAY`

- ✅ `add()` 未传 `$ttl`,无论 `type` 为 `TYPE_DELAY` 还是 `TYPE_REAL` 均无影响（不强制校验）

**一致性判定矩阵**:

```text
add() 第四参数 $ttl    conf/*Queue.php type     判定
────────────────────────────────────────────────────
有值 (> 0)             TYPE_DELAY              ✅ 正确
有值 (> 0)             TYPE_REAL               ❌ Critical（延迟消息不会被消费,队列积压）
未传 / 0               TYPE_DELAY              ✅ 无影响
未传 / 0               TYPE_REAL               ✅ 无影响
```

**正例** (延迟队列: add 传 $ttl + 配置 TYPE_DELAY):

```php

// ✅ 步骤 1: conf/*Queue.php 中 topic 配置 type 为 TYPE_DELAY
return [
    'TOPICS' => [
        QueueTopic::DELIVERY_TRACK_POINTS_CHANNEL => [
            'type'    => Queue::TYPE_DELAY,   // ✅ 延迟队列类型
            'actions' => [
                QueueTopic::ACTION_DEFAULT,
            ],
            'processNum' => 4,
        ],
    ],
];

// ✅ 步骤 2: add() 传入第四参数 $ttl
\Service\Queue\Client::instance()->add(
    QueueTopic::DELIVERY_TRACK_POINTS_CHANNEL,
    QueueTopic::ACTION_DEFAULT,
    $params,
    $ttl                              // ✅ 有延迟值,与 TYPE_DELAY 配置一致
);
```

**正例 2** (实时队列: add 不传 $ttl):

```php

// ✅ conf/*Queue.php 中 topic 配置 type 为 TYPE_REAL
return [
    'TOPICS' => [
        QueueTopic::DELIVERY_CALLBACK => [
            'type'    => Queue::TYPE_REAL,  // ✅ 实时队列类型
            'actions' => [
                QueueTopic::ACTION_DEFAULT,
            ],
            'processNum' => 8,
        ],
    ],
];

// ✅ add() 不传第四参数,实时队列正常消费
\Service\Queue\Client::instance()->add(
    QueueTopic::DELIVERY_CALLBACK,
    QueueTopic::ACTION_DEFAULT,
    $data
    // 未传 $ttl,TYPE_REAL 实时队列无影响
);
```

**正例 3** (延迟队列: add 不传 $ttl,也无影响):

```php

// ✅ conf/*Queue.php 中 topic 配置 type 为 TYPE_DELAY,但 add() 不传 $ttl
// 不传 $ttl 时延迟队列也无影响,不做强制校验
\Service\Queue\Client::instance()->add(
    QueueTopic::SOME_DELAY_TOPIC,
    QueueTopic::ACTION_DEFAULT,
    $data
    // 未传 $ttl,TYPE_DELAY 也无影响
);
```

**反例 1** (add 传了 $ttl 但 type 配置为 TYPE_REAL):

```php

// ❌ conf/*Queue.php 中 type 配置错误
return [
    'TOPICS' => [
        QueueTopic::DELIVERY_TRACK_POINTS_CHANNEL => [
            'type'    => Queue::TYPE_REAL,    // ❌ 应为 TYPE_DELAY
            'actions' => [
                QueueTopic::ACTION_DEFAULT,
            ],
        ],
    ],
];

// add() 传了 $ttl,期望延迟消费
\Service\Queue\Client::instance()->add(
    QueueTopic::DELIVERY_TRACK_POINTS_CHANNEL,
    QueueTopic::ACTION_DEFAULT,
    $params,
    300                                 // 期望延迟 300 秒执行
);
// 结果: type 为 TYPE_REAL（实时队列）,延迟消息不会被消费,导致队列积压
// 风险: 需要延迟处理的消息无法被 Worker 消费,消息持续积压
````

**反例 2** (add 传了 $ttl=0,无效延迟参数):

```php

// add() 传了 $ttl 但值为 0,延迟参数无效
\Service\Queue\Client::instance()->add(
    QueueTopic::DELIVERY_TRACK_POINTS_CHANNEL,
    QueueTopic::ACTION_DEFAULT,
    $params,
    0                                   // ❌ $ttl=0 无效,应 > 0 或不传
);
// 结果: 延迟参数无效,可能导致消息无法按预期延迟消费
```

**审查流程**:

1. 扫描代码中所有 `Client::instance()->add(` 调用,提取第四参数 `$ttl` 是否有传值
2. 提取对应的 topic 常量,查找 `conf/*Queue.php` 中该 topic 的 `type` 配置
3. 若 `$ttl > 0` 但 `type` 不为 `TYPE_DELAY`,报告 Critical
4. 若未传 `$ttl`,无论 `type` 为何值均不报告（无影响）
5. **混合调用场景**: 同一 topic 在不同位置多次调用 `add()`,部分传 `$ttl` 部分不传时,按**最严格调用**判定 — 即只要存在任一调用传了 `$ttl > 0`,该 topic 的 `type` 就必须为 `TYPE_DELAY`;仅当所有调用均未传 `$ttl` 时,才不强制校验 `type`

---

## PHP-CORE-017: 静态绑定中优先使用 static

**规则描述**: 在静态方法中调用静态属性/方法或创建实例时,默认优先使用 `static::` (Late Static Binding)。只有在明确不需要多态、且刻意阻止子类覆盖的场景下才使用 `self::`。

**检查要点**:

- ❌ 在可继承类的静态方法中使用 `self::` 导致子类行为失真

- ❌ 使用 `new self()` 破坏工厂方法/单例在继承体系下的返回类型

- ❌ 在 trait 的静态方法中使用 `self::` 固定绑定到引入 trait 的类

- ❌ 误以为 `static::$prop` 会自动按子类隔离存储,但子类未重声明静态属性

- ✅ 默认使用 `static::class`、`static::method()`、`static::$prop`、`new static()`

- ✅ 仅在明确需要"锁死父类实现"时使用 `self::` 并添加注释说明原因

**严重级别**: 🔴 Critical (继承体系下易出现隐蔽逻辑错误)

### 经验法则

在大多数面向对象场景下,优先考虑 `static::`；只有在明确不需要多态或刻意阻止子类覆盖时才使用 `self::`。

### 场景 1: 单例模式在继承时失效

**反例**:

```php

class Singleton
{
    private static $instance = null;

    public static function getInstance()
    {
        if (self::$instance === null) {
            self::$instance = new self(); // ❌ 固定为 Singleton 实例
        }
        return self::$instance;
    }
}

class ChildSingleton extends Singleton {}
```

**问题结果**:

```php

$child = ChildSingleton::getInstance();
var_dump($child instanceof ChildSingleton); // false
```

**正例**:

```php

class Singleton
{
    private static $instances = [];

    public static function getInstance()
    {
        $class = static::class; // ✅ 运行时类名
        if (!isset(self::$instances[$class])) {
            self::$instances[$class] = new static(); // ✅ 子类返回子类实例
        }
        return self::$instances[$class];
    }
}

class ChildSingleton extends Singleton {}
```

### 场景 2: 工厂方法返回错误类型

**反例**:

```php

class Model
{
    protected $table = 'base_table';

    public static function find($id)
    {
        $instance = new self(); // ❌ 永远创建 Model
        $instance->load($id);
        return $instance;
    }

    public function load($id)
    {
        echo "Loading from {$this->table} where id = $id\n";
    }
}
```

**正例**:

```php

class Model
{
    protected $table = 'base_table';

    public static function find($id)
    {
        $instance = new static(); // ✅ 按调用类创建实例
        $instance->load($id);
        return $instance;
    }
}
```

### 场景 3: 静态属性继承陷阱

**反例**:

```php

class Counter
{
    protected static $count = 0;

    public static function increment()
    {
        self::$count++; // ❌ 固定父类上下文,所有子类共享结果
    }

    public static function getCount()
    {
        return self::$count;
    }
}
```

**正例**:

```php

class Counter
{
    protected static $count = 0;

    public static function increment()
    {
        static::$count++; // ✅ 运行时绑定
    }

    public static function getCount()
    {
        return static::$count;
    }
}

class PageCounter extends Counter
{
    protected static $count = 0; // ⚠️ 必须重声明才能真正隔离
}

class UserCounter extends Counter
{
    protected static $count = 0;
}
```

### 场景 4: trait 中 self:: 绑定陷阱

**反例**:

```php

trait Validator
{
    public static function validate($data)
    {
        return self::rules(); // ❌ trait 中使用 self:: 容易与继承预期不一致
    }
}
```

**正例**:

```php

trait Validator
{
    public static function validate($data)
    {
        return static::rules(); // ✅ 支持运行时绑定
    }
}
```

### 允许使用 self:: 的场景

```php

class SnowflakeId
{
    private const EPOCH = 1609459200000;

    public static function epoch(): int
    {
        return self::EPOCH; // ✅ 明确固定父类常量,不希望被子类重写
    }
}
```

审查建议: 若使用 `self::` 是设计意图,建议在代码旁补充注释说明"为何禁止子类覆盖",减少误判和后续重构风险。

---

## PHP-CORE-018: 单例/共享实例属性并发覆写防护

**规则描述**: 通过 `static::instance()` 等单例模式获取的对象,其**实例属性**在以下场景会被不同调用覆写,导致数据串联：(1) 同一请求内多次调用同一单例的方法写入不同值；(2) Swoole/RoadRunner 等常驻内存模式下,单例跨请求复用被协程并发覆写。单例应仅持有**无状态配置**或**不可变属性**,禁止将「请求级临时数据」写入单例的实例属性。

**检查要点**:
- ❌ 单例类中存在 `$this->_xxx = $data['xxx']` 将请求数据写入实例属性
- ❌ 单例方法内使用实例属性作为「方法间数据传递」的桥梁（而非返回值/参数）
- ❌ `BaseModel::instance()` 返回的对象在方法中写入计算中间态（如 `$this->_priceId`）
- ❌ 常驻内存框架下单例的实例属性在请求结束后未重置
- ✅ 使用**方法返回值**传递计算结果,不写入实例属性
- ✅ 使用**局部变量**存储临时数据
- ✅ 若确需跨方法传递状态,使用 per-request 对象（非单例）
- ✅ 常驻内存框架下在请求开始时重置单例状态,或改为 per-request 实例化

**严重级别**: 🔴 Critical (数据串联/计价错误/业务逻辑错乱)

**运行环境风险矩阵**:

| 运行模式 | 同请求多次调用覆写 | 跨请求/跨协程覆写 |
|---------|:----------------:|:----------------:|
| PHP-FPM (每请求独立进程) | 🟡 Warning | ✅ 无风险 |
| Swoole (协程常驻内存) | 🔴 Critical | 🔴 Critical |
| RoadRunner (Worker 长驻) | 🔴 Critical | 🔴 Critical |
| Workerman (常驻进程) | 🔴 Critical | 🔴 Critical |

**反例 (PriceModel 单例写入实例属性)**:

```php
class PriceModel extends BaseModel
{
    /**
     * @var string 询价ID — ❌ 请求级临时数据不应存储在单例属性中
     */
    private $_priceId;

    /**
     * ❌ 将请求数据写入单例的实例属性
     */
    private function _genPriceId($data)
    {
        if (!$this->_checkPriceIdEnabled($data)) {
            return;
        }
        if (!empty($data['price_id'])) {
            $this->_priceId = $data['price_id']; // ❌ 写入单例属性
            return;
        }
        $id             = \Lib\IDMaker::mkId();
        $str            = sprintf('%s%d', json_encode($data), $id);
        $this->_priceId = md5($str); // ❌ 写入单例属性
    }
}

// BaseModel 的单例实现
class BaseModel
{
    private static $_instances = [];

    public static function instance($isRead = false)
    {
        $_name = get_called_class();
        $_key  = $_name . ':' . ($isRead ? '1' : '0');
        if (empty(self::$_instances[$_key])) {
            self::$_instances[$_key] = new static($isRead);
        }
        return self::$_instances[$_key]; // 同一类始终返回同一实例
    }
}
```

**覆写场景演示 (同请求内)**:

```php
// 同一请求内两次询价——第一次的 _priceId 被第二次覆盖
$model = PriceModel::instance();

$model->queryPrice($orderA); // _priceId = 'aaa111'
$model->queryPrice($orderB); // _priceId = 'bbb222' ← 覆盖了 orderA 的值

// 此时如果后续逻辑引用 $model->getPriceId()
// 返回的是 orderB 的 priceId，而非 orderA 的！
$this->bindOrderPrice($orderA, $model->getPriceId()); // 🔴 BUG: 绑定了错误的 priceId
```

**覆写场景演示 (Swoole 跨协程)**:

```text
协程 A (请求 1)              协程 B (请求 2)
────────────────             ────────────────
PriceModel::instance()
  ->_genPriceId($dataA)
  // _priceId = 'aaa111'
                             PriceModel::instance()  ← 同一实例！
                               ->_genPriceId($dataB)
                               // _priceId = 'bbb222' ← 覆盖
$this->_priceId              ← 读到 'bbb222'！数据串联
```

**正例 (方案 A: 使用返回值,不写入实例属性)**:

```php
class PriceModel extends BaseModel
{
    /**
     * ✅ 返回 priceId,不写入实例属性
     */
    private function _genPriceId($data): string
    {
        if (!$this->_checkPriceIdEnabled($data)) {
            return '';
        }
        if (!empty($data['price_id'])) {
            return $data['price_id'];
        }
        $id  = \Lib\IDMaker::mkId();
        $str = sprintf('%s%d', json_encode($data), $id);
        $priceId = md5($str);
        Logger::info("[HIT_PRICE_ID] {$priceId}");
        return $priceId;
    }

    public function queryPrice($data): array
    {
        $priceId = $this->_genPriceId($data); // ✅ 局部变量,请求隔离
        // 后续使用 $priceId ...
        return ['price_id' => $priceId, /* ... */];
    }
}
```

**正例 (方案 B: 改为非单例的 per-request 对象)**:

```php
class PriceCalculator
{
    private string $_priceId = '';

    public function __construct(private array $data) {}

    public function calculate(): array
    {
        $this->_genPriceId();
        // 使用 $this->_priceId 安全,因为每次请求 new 一个实例
        return ['price_id' => $this->_priceId, /* ... */];
    }
}

// 调用方: 每次 new 新实例,不共享
$calculator = new PriceCalculator($orderData);
$result = $calculator->calculate();
```

**正例 (方案 C: 常驻内存框架下请求开始时重置)**:

```php
class PriceModel extends BaseModel
{
    private $_priceId;

    /**
     * ✅ 在每次请求入口调用,重置单例的请求级状态
     */
    public function resetRequestState(): void
    {
        $this->_priceId = null;
    }
}

// Swoole 请求入口中间件
$server->on('request', function ($request, $response) {
    PriceModel::instance()->resetRequestState(); // ⚠️ 仍有并发风险,非推荐方案
    // ... 处理请求
});
```

**Code Review 快速判定流程**:

```text
1. 类是否使用单例模式（instance() / getInstance()）？ → 是 → 继续
2. 单例方法中是否存在 $this->xxx = ... 写入操作？ → 是 → 继续
3. 写入的数据是否为「请求级临时数据」（非全局配置/不可变属性）？ → 是 → 🔴 Critical
4. 项目运行模式是否为常驻内存（Swoole/RoadRunner）？ → 是 → 🔴🔴 最高优先级修复
5. 即使是 PHP-FPM：同一请求内是否可能多次调用该方法？ → 是 → 🟡 Warning
```

**与其他规则的关系**:
- PHP-CORE-004 (依赖注入): 本规则关注单例内部状态安全,CORE-004 关注对象创建方式
- PHP-CORE-009 (全局状态): 本规则是单例内部的「隐式全局状态」特化场景
- PHP-CORE-017 (static 绑定): 单例 `instance()` 使用 `static` 确保子类正确实例化,但不解决属性覆写问题

---

## PHP 审查前置上下文规则

在进入 PHP 规则审查前,需要先完成上下文识别:

### 1. PHP 版本检测与特性适配

优先检查项目根目录是否存在 `php_version` 文件。

- 若存在且读取到版本号,按该版本执行 PHP 语法与特性检查。

- 若不存在或读取失败,默认按当前最新稳定 PHP 版本审查。

- 若存在 `composer.json`,可从 `require.php` 字段辅助判断。

**版本关键特性对照表** (审查时据此判断特性可用性):

| 版本 | 关键特性 | 审查关注点 |

| ------ | --------- | ----------- |

| 7.0 | 标量类型声明、返回类型、null 合并 `??`、太空船 `<=>` | 强制要求类型声明 |

| 7.1 | 可空类型 `?int`、`void` 返回、类常量可见性 | 要求 `void` 返回标注 |

| 7.2 | `object` 类型提示、参数类型宽化 | 可使用 `object` 代替无类型 |

| 7.3 | `JSON_THROW_ON_ERROR`、`array_key_first/last` | 禁止 `@json_encode`,要求 try-catch |

| 7.4 | 箭头函数 `fn()`、类型属性、`??=` | 要求属性类型声明 |

| 8.0 | 命名参数、`match`、联合类型、`nullsafe` `?->`、`str_contains` | `match` 替代 `switch` |

| 8.1 | 枚举 `enum`、只读属性 `readonly`、交集类型 | 推荐 `enum` 代替常量 |

| 8.2 | `readonly` 类、DNF 类型 | 全只读 DTO 推荐 `readonly class` |

| 8.3 | `#[\Override]`、`json_validate()`、类型化类常量 | 覆写方法标注 `#[\Override]` |

**版本冲突处理**: 若代码出现高于当前检测版本的语法特性,标记为 🔴 Critical:

```text

⚠️ 版本冲突: 项目 PHP 版本为 7.4,但代码使用了 PHP 8.0 特性 match 表达式
位置: app/Services/PaymentService.php:42
建议: 改用 switch 语句,或升级 PHP 版本至 8.0+
```

### 2. Model 事务处理

PHP 审查默认忽略 Model 层事务处理模式差异。

- 不将"是否在 Model 中开启事务"作为违规项。

- 不将事务管理的层级位置 (Controller/Service/Model) 作为违规项。

- 若与通用 checklist 表述存在冲突,以本节口径为准（关注并发一致性结果,不强制事务落点）。

### 3. QFramework / QFSDK 框架检测

若发现 `public/index.php` 存在 `require_once '/www/QFSDK/init.php';`,需判定项目接入 `QFramework + QFSDK`。

- 审查时加强框架理解和分析,重点找出项目对于框架应用错误的地方和可优化的地方。

- 框架参考目录: `/www/QFSDK`、`/www/QFramework`。

**框架使用正确性检查项** (可操作检查表):

| 检查类别 | 具体检查项 | 严重级别 |

| --------- | ----------- | --------- |

| 路由注册 | 路由定义是否使用框架标准方式,而非自行解析 `$_SERVER` | 🟡 Warning |

| 请求参数 | 是否通过框架 Request 对象获取参数,而非直接用 `$_GET/$_POST/$_REQUEST` | 🔴 Critical |

| 响应输出 | 是否使用框架 Response 对象返回,而非直接 `echo`/`die`/`exit` | 🟡 Warning |

| 数据库操作 | 是否使用框架 ORM/Query Builder,而非裸 `mysqli`/`PDO` | 🟡 Warning |

| 配置读取 | 是否通过框架配置接口获取,而非硬编码或 `include` 配置文件 | 🟠 Minor |

| 日志记录 | 是否使用框架日志组件,而非 `error_log`/`file_put_contents` | 🟠 Minor |

| 异常处理 | 是否注册了框架异常处理器,避免裸露堆栈泄漏 | 🔴 Critical |

| 中间件 | 公共逻辑 (鉴权、日志、限流) 是否使用中间件而非在每个入口重复 | 🟡 Warning |

| 自动加载 | 是否依赖框架自动加载,而非手动 `require`/`include` 类文件 | 🟡 Warning |

**常见框架反模式**:

```php

// ❌ 反模式 1: 绕过框架直接操作超全局变量
$userId = $_GET['user_id'] ?? 0;
// ✅ 使用框架 Request
$userId = $this->request->getInt('user_id', 0);

// ❌ 反模式 2: 裸 echo 输出
echo json_encode(['code' => 0, 'data' => $result]);
die;
// ✅ 使用框架 Response
return $this->response->json(['code' => 0, 'data' => $result]);

// ❌ 反模式 3: 手动 require 类文件
require_once __DIR__ . '/../models/OrderModel.php';
// ✅ 依赖框架自动加载,通过 use 引入
use App\Models\OrderModel;
```

---

## PHP 核心检查清单

在代码审查时,按以下清单逐项检查:

### 类型安全

- [ ] 【建议】使用严格比较 (`===`, `!==`)，非强制

- [ ] 函数参数有类型声明

- [ ] 函数有返回类型声明

- [ ] 避免使用 `mixed` 类型

### 函数命名与复杂度

- [ ] 函数命名语义准确、可读,避免模糊命名

- [ ] 函数名与实际行为一致

- [ ] 控制流嵌套层级不超过 3 层

- [ ] 复杂分支已使用 early return 或函数拆分

### 数组入参与循环变量

- [ ] `array` 入参有 PHPDoc 结构说明

- [ ] 复杂数组参数包含示例

- [ ] 循环体临时变量使用 `_` 前缀 (如 `$_item`)

- [ ] 避免循环内变量覆盖主作用域变量

### 错误处理

- [ ] 使用异常而非错误码

- [ ] 异常类型具体明确

- [ ] 异常包含有意义的信息

- [ ] 在适当层级捕获异常

- [ ] 不强制要求 `throw Exception` 传入 code

- [ ] **禁止使用 @ 错误抑制符** 🔴

### 单例属性安全

- [ ] 单例类中无「请求级临时数据」写入实例属性 (`$this->xxx = ...`)

- [ ] 单例方法使用返回值/局部变量传递中间状态,而非实例属性

- [ ] 常驻内存框架(Swoole/RoadRunner)下单例无跨请求状态污染

- [ ] 同一请求内多次调用单例方法不会互相覆盖关键数据

### 依赖管理

- [ ] 使用依赖注入

- [ ] 依赖于接口而非实现

- [ ] 避免在类中直接 new 对象

- [ ] 避免使用全局状态

### 废弃治理

- [ ] 废弃代码使用 `@deprecated` 标注

- [ ] 废弃注释包含替代方案和移除时间

- [ ] 无兼容价值的死代码已删除

### PHP 审查上下文

- [ ] 已优先读取 `php_version` 判定语法版本

- [ ] 无 `php_version` 时检查 `composer.json` 或按最新稳定版审查

- [ ] 代码特性与检测版本无冲突

- [ ] Model 事务处理差异不作为违规项

- [ ] 已检查是否接入 `QFramework + QFSDK`

- [ ] QFramework 项目已按检查表逐项审查框架使用正确性

### 代码规范

- [ ] 遵循 PSR-1 命名规范

- [ ] 遵循 PSR-12 格式规范

- [ ] 遵循 PSR-4 自动加载规范

- [ ] 文件包含 `declare(strict_types=1)`

### 现代特性

- [ ] 使用 null 合并运算符 (`??`)

- [ ] 使用数组解构

- [ ] 使用命名参数 (PHP 8.0+)

- [ ] 使用枚举 (PHP 8.1+)

---

## 审查报告示例

```markdown

### 违反 PHP-CORE-001: 使用松散比较

**位置**: `app/Services/UserService.php:45`

**问题**: 使用 `==` 进行比较,可能导致类型强制转换的意外行为。

**当前代码**:
```php
if ($user->status == 'active') {
    // 处理逻辑
}

```text

**风险影响**:
- 如果 `status` 是整数 0,则 '0' == 'active' 为 true
- 可能导致逻辑错误

**修复建议**:
```php
if ($user->status === 'active') {
    // 处理逻辑
}

```text

**参考**: 规则 PHP-CORE-001
```

```markdown

### 违反 PHP-CORE-002: 缺少类型声明

**位置**: `app/Services/OrderService.php:23`

**问题**: 函数参数和返回值缺少类型声明,降低了代码的健壮性。

**当前代码**:
```php
public function createOrder($userId, $items)
{
    // 实现
    return $order;
}

```text

**建议修改**:
```php
public function createOrder(int $userId, array $items): Order
{
    // 实现
    return $order;
}

```text

**参考**: 规则 PHP-CORE-002
```

```markdown

### 🔴 违反 PHP-CORE-008: 使用错误抑制符 (@)

**位置**: `app/Services/PaymentService.php:67`

**问题**: 使用 `@` 抑制 JSON 编码错误,隐藏潜在的数据问题,且严重影响性能。

**当前代码**:
```php
$jsonData = @json_encode($orderData);
if ($jsonData === false) {
    // 处理错误
}

```text

**风险影响**:
- **性能**: `@` 的性能开销约为正常调用的 3-5 倍
- **调试**: 错误被抑制,无法在日志中看到具体错误信息
- **可靠性**: 无法区分是编码失败还是数据本身的问题

**修复建议**:
```php
// 方案 1: 使用 JSON_THROW_ON_ERROR (PHP 7.3+, 推荐)
try {
    $jsonData = json_encode($orderData, JSON_THROW_ON_ERROR);
} catch (JsonException $e) {
    Log::error('订单数据 JSON 编码失败', [
        'error' => $e->getMessage(),
        'data' => $orderData
    ]);
    throw new RuntimeException('数据格式错误');
}

// 方案 2: 使用 json_last_error() 检查
$jsonData = json_encode($orderData);
if (json_last_error() !== JSON_ERROR_NONE) {
    Log::error('订单数据 JSON 编码失败', [
        'error' => json_last_error_msg(),
        'data' => $orderData
    ]);
    throw new RuntimeException('数据格式错误: ' . json_last_error_msg());
}

```text

**预期改进**:
- 性能提升: 3-5 倍
- 可调试性: 100% (完整的错误信息和堆栈跟踪)
- 可靠性: 显著提升

**参考**: 规则 PHP-CORE-008
```
