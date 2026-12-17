# PHP API HTTP 测试规范（第三层 API，机制层）

> 承载 API HTTP 测试（第三层，接口级）的组件机制与编写模式。项目数值（成功码/未登录码等错误码约定、认证存储位置、运行命令）从项目知识包 env/rules 分组获取。

## 定位

API HTTP 测试走完整 Controller 链路：`init() → initAccount() → checkLogin() → Action → result()`。继承集成测试全部基础设施（DataTracker、ScenarioBuilder、QueueInterceptor、MockFactory），并增加 HTTP 请求分发 + 认证支持。是上线前最后一道自动化保障。

## 核心组件（机制层）

### APITestCase（extends IntegrationTestCase）

| 方法 | 说明 |
|------|------|
| `setupTokenCache(Scenario)` | 将账号数据写入认证缓存（key 形如 `account:info:token:{token}`） |
| `cleanTokenCache(Scenario)` | 清除 token 缓存 |
| `authPost($uri, $postData, $query)` | 携带凭证 cookie 发送 POST |
| `authGet($uri, $query)` | 携带凭证 cookie 发送 GET |
| `assertResponseErrno($response, $expectedErrno, $context)` | 断言响应 body 中的业务错误码字段 |

### HttpClient（In-process Dispatcher，不发起真实 HTTP 调用）

进程内模拟一次完整框架请求：

1. 解析 URI → controller + action
2. **备份所有超全局变量**（`$_COOKIE/$_POST/$_GET/$_SERVER/$_REQUEST`）
3. 设置超全局变量模拟请求（通常追加 `f=json` 类参数强制 JSON 输出）
4. 重置 BaseModel 单例（全新 DB 上下文）
5. 构造框架内部请求对象 → `dispatch()`
6. `ob_start()/ob_get_clean()` 捕获输出
7. Error 前已有合法 JSON 输出则返回该部分（200），否则 500
8. **恢复所有超全局变量**
9. 解析为 HttpResponse 值对象

### HttpResponse（值对象）

`statusCode` / `body`（解析后数组）/ `getErrno()` / `getMessage()` / `getData()` / `isSuccess()`（成功判定按项目约定错误码）。

### result() return seam（关键接缝）

Controller 输出方法正常 `echo` 后 `exit`；调试模式下改为 `return`，使 `ob_get_clean()` 能捕获输出——这是进程内 API 可行性的关键。

## 编写模式（PHP-TEST-API-001 ~ 003）

### PHP-TEST-API-001 必备三场景（R13）

DataProvider 必须覆盖：

1. **正常场景** — 已认证，期望 `{success_errno}`（取自知识包）
2. **未登录场景** — `skipAuth=true`，无凭证 cookie，期望 `{unauthorized_errno}`
3. **参数校验场景** — 参数缺失/非法，期望 `{param_error_errno}` 或具体业务错误码

### PHP-TEST-API-002 请求与断言

```php
// 认证
if (!$skipAuth) $this->setupTokenCache($this->scenario);
// 请求（未登录场景用无凭证请求）
$response = $skipAuth
    ? $this->http->post('/{controller}/{action}', $params, [], [])
    : $this->authPost('/{controller}/{action}', $params);
// 断言（R16：使用项目断言方法，不裸读 body）
$this->assertResponseErrno($response, $expectedErrno, $name);
if ($expectedMessage !== null) {
    $this->assertStringContainsString($expectedMessage, $response->getMessage());
}
```

### PHP-TEST-API-003 错误码约定（R17）

成功码/未登录码/业务错误码**严格取自项目知识包**（R17），禁止臆造或误用通用约定（如想当然 success=0）。

## 与集成测试的区别

| 维度 | 集成测试 | API 测试                           |
|------|---------|----------------------------------|
| 入口 | 直接调用 Service/Model 方法 | HTTP 请求走 Controller 全链路          |
| 认证 | Session 设置 | token 缓存写入                       |
| 输出验证 | 返回值 + 异常 | HTTP 响应 body（errno/message/data） |
| 额外组件 | 无 | HttpClient + HttpResponse        |

## 生成检查清单（自检）

- [ ] 继承 APITestCase（或项目 API 基类）
- [ ] setupTokenCache 设置认证（R14）
- [ ] authPost/authGet 发送带凭证请求（R15）
- [ ] 未登录场景使用无凭证请求
- [ ] assertResponseErrno 验证响应（R16）
- [ ] errno 值符合项目约定（R17，取自知识包）
- [ ] DataProvider 覆盖正常/未登录/参数校验三场景（R13）
- [ ] 不依赖外部网络服务
- [ ] 命名 `tests/API/{Module}/{ClassName}APITest.php`
- [ ] 运行命令取自知识包 env 分组

> 完整占位符模板见 `templates/php/api-test-template.php.tpl`。
