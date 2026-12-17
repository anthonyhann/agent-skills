# PHP 集成测试规范（第二层，机制层）

> 承载集成测试的测试模型、四大支柱组件机制与编写模式。项目数值（测试商户 ID、数据 ID 阈值、特殊表结构、已注册 Mock 清单、运行命令）从项目知识包 data/rules/experience/env 分组获取。

## 测试模型

SQL 初始化测试数据 → 枚举测试场景参数 → 走完整 Service/Model 接口链路（真实业务逻辑） → 仅 Mock 第三方外部 API → 验证完整链路输出符合预期。

核心理念：**不 Mock 被测系统本身，只 Mock 外部边界**。

## 四大支柱组件（机制层）

### 1. DataTracker — 数据追踪与清理

- `trackInsert()`：每次插入后记录 `(database, table, id)` 三元组
- `cleanAll()`：tearDown 时**反序**删除，保证库干净
- `safeguardCleanup({test_scope_id})`：setUp 首先调用，按测试隔离标识清理残留（应对上次 fatal 中断）
- PDO 直连：绕过框架 Model 层操作 DB，避免租户自动注入干扰
- 环境变量覆盖：支持 `*_TEST_DB_HOST` 类变量覆盖配置中的 DB 地址（具体变量名取自项目知识包）

### 2. ScenarioBuilder — 场景构建器（Fluent Builder）

链式创建关联领域对象图，**扩展模式**（新增实体时）：

```
with{Entity}() 方法，按已有 with 模式实现：
插入（绕过租户注入）→ trackInsert 注册清理 → 写入 Scenario 属性
```

- 已支持的实体清单、每个实体的字段约束 → **项目知识包 data 分组**
- `build()` 按依赖顺序执行，返回 Scenario 数据容器（纯值对象：各实体 ID + 完整记录，供断言引用）

### 3. QueueInterceptor — 队列拦截器

- 继承队列 Client 基类，`install(module)` 反射写入单例数组替换真实客户端
- 重写 `add()`/`uniqAdd()` 捕获任务到内存数组，模拟写入成功
- `executeAll()` 同步执行捕获任务（复刻 topic→class、action→method 解析）
- `getCapturedTasks()` 供断言（assertQueueHas / assertQueueCount）

### 4. MockFactory — Mock 工厂

- 仅 Mock 三类外部边界：第三方 API、熔断器/降级开关、灰度标记
- 第三方 API Mock 常用 `eval()` 动态定义全局类 + 命名约定解析（`ucfirst($tag).'Api'`）命中——**无需修改生产代码**
- `set{Api}Response()` 覆盖预设响应模拟失败场景；`restoreAll()` 还原
- **已注册的 Mock 清单与扩展模式**（`register{Api}Mock()`）→ 项目知识包 data 分组

## 编写模式（PHP-TEST-INT-001 ~ 004）

### PHP-TEST-INT-001 基类与数据构建

- 必须 `extends` 项目集成测试基类（如 IntegrationTestCase），不直接继承 PHPUnit TestCase
- 数据一律经 ScenarioBuilder 构建，禁止直接操作 Model 或手写 SQL（R7）
- 所有插入自动注册 DataTracker 清理（R8）

### PHP-TEST-INT-002 DataProvider 场景枚举

- 每场景字段：`name`（中文标识）+ 各实体数据覆盖 + `expectedErrno`（null=正常场景）
- 正常 + 至少 1 个异常场景（R12）

### PHP-TEST-INT-003 断言模式

- 异常场景：`expectException(\Exception::class)` + `expectExceptionCode($expectedErrno)` 精确匹配业务错误码
- 正常场景：断言返回值 truthy；对非业务异常（Error / errno=0 等下游依赖问题）做容错（`addToAssertionCount`）——是否容错及白名单错误码取自项目知识包 experience
- DB 状态断言：`assertDatabaseHas / assertDatabaseMissing`（经 DataTracker 的 PDO 连接）
- 队列断言：`assertQueueHas(topic[, action]) / assertQueueCount(n)`

### PHP-TEST-INT-004 Service 实例化（Yaf 项目）

被测 Service 若依赖 Controller 上下文，用 `serialize([...])` 构造等效 `_params`（字段结构取自项目知识包）。

## 生成检查清单（自检）

- [ ] 继承项目集成测试基类
- [ ] 数据经 ScenarioBuilder（R7），插入全部注册清理（R8）
- [ ] 数据 ID / 特殊表结构满足项目约定阈值与结构（R9/R10，取自知识包）
- [ ] DataProvider 枚举正常 + 异常场景，含中文 name
- [ ] 异常场景 expectException + expectExceptionCode；正常场景容错策略符合知识包
- [ ] Mock 仅第三方 API（R11），tag 使用项目约定 mock tag
- [ ] 命名 `tests/Integration/{Module}/{Action}Test.php`
- [ ] 运行命令取自知识包 env 分组

> 完整占位符模板见 `templates/php/integration-test-template.php.tpl`。
