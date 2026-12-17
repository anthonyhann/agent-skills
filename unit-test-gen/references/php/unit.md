# PHP 单元测试规范（第一层，Yaf 项目机制层）

> 承载单元测试的框架机制与模式。项目数值（具体容器、bootstrap 细节、数据约束阈值）从项目知识包 env/experience 分组获取。

## PHP-TEST-UNIT-001 定位与文件结构

- 适用：纯逻辑、工具方法、无 DB/Redis 依赖（判定见项目知识包 checklist 或三层选择规则）
- 目录：`tests/Unit/{Path}/{ClassName}Test.php`；类 `extends \PHPUnit\Framework\TestCase`

## PHP-TEST-UNIT-002 BaseModel 单例重置（Yaf/QFramework 机制）

Model 单例跨测试复用会导致 DB 连接/缓存状态串扰，`setUp()` 中反射清空：

```php
protected function setUp(): void
{
    parent::setUp();
    // 重置 BaseModel 单例，确保新的 DB 连接
    $ref = new \ReflectionProperty(\BaseModel::class, '_instances');
    $ref->setAccessible(true);
    $ref->setValue(null, []);
}
```

## PHP-TEST-UNIT-003 纯逻辑 Mock

```php
$model = $this->createMock(OrderModel::class);
$model->method('info')->willReturn(['id' => 1, 'status' => 'confirm']);
```

- 仅 Mock 外部依赖与协作对象，不 Mock 被测逻辑本身（R11）
- DataProvider 命名 `{method}Scenarios()` 或 `{method}Provider()`，枚举正常 + 异常场景（R12）

## PHP-TEST-UNIT-004 多租户注入注意（Yaf/QFramework 机制）

BaseModel 系框架可能在 `select`/`insert` 时自动注入租户条件（从 Session 读取）。测试直接用 Model 时需要：

- 设置 `$model->isMerchant = false`（或项目等效开关）绕过注入，或
- 通过 Session 机制设置正确租户上下文

> 具体属性名与设置方式属项目级知识，从项目知识包取值。

## PHP-TEST-UNIT-005 Bootstrap 与运行（命令来源 = 项目知识包 env）

- Yaf 项目通常不使用独立 bootstrap.php，而是全局 `tests/autoload.php` 初始化完整应用环境（常量定义 + SDK 加载 + 命名空间注册 + 应用 bootstrap）
- 运行命令（容器/本地、参数）来源与消费规则见 `common/knowledge-integration.md` §3，典型占位形态：

```bash
{runner} --bootstrap {bootstrap_path} {test_file} --verbose
```

知识包缺失时按上表占位符生成并标注「需人工确认运行环境」。
