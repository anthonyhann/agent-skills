# PHP SaaS 专项规范

## PHP-SEC-010: SaaS TLS SSL 校验忽略（Q_Http/cURL）遗漏检查

**规则描述**: 针对 PHP SaaS 项目，当使用 `Q_Http` / cURL 方式请求 SaaS HTTPS 链路且需要忽略非可信证书（例如自签名证书、非公网 CA、内网证书链）时，必须在 cURL 初始化阶段同时设置：

`curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, false);`

`curl_setopt($ch, CURLOPT_SSL_VERIFYHOST, false);`

否则可能导致 TLS 握手失败，从而引发“邀请下单服务无法请求 SaaS 接口”等链路不可用问题。同时，忽略 SSL 校验必须受配置/环境开关约束，避免在生产环境无条件关闭造成安全风险。

**检查要点**:

- ❌ 仅设置 `CURLOPT_SSL_VERIFYPEER`，未设置 `CURLOPT_SSL_VERIFYHOST`
- ❌ 仅设置 `CURLOPT_SSL_VERIFYHOST`，未设置 `CURLOPT_SSL_VERIFYPEER`
- ❌ 没有设置任一项，但代码/配置已表明需要忽略证书
- ❌ 在非初始化阶段才设置 `curl_setopt`（例如请求已发出后才修改）
- ❌ 不存在开关/环境控制，导致任何环境都无条件忽略 SSL 校验
- ✅ 当且仅当“忽略证书开关/环境”开启时，同时设置 `CURLOPT_SSL_VERIFYPEER=false` 与 `CURLOPT_SSL_VERIFYHOST=false`
- ✅ 在代码注释或日志说明忽略证书的适用范围（如测试/灰度/内网）与原因

**严重级别**: 🔴 Critical (影响链路可用性，且可能带来安全风险)

**正例**:

```php
// 仅用于需要忽略非可信证书的环境（测试/内网/灰度），生产必须关掉
$ignoreSaasSsl = getenv('SAAS_IGNORE_SSL_VERIFY') === '1';

$ch = curl_init($url);

// ... 其他 curl_setopt，比如超时、headers、POST body 等

if ($ignoreSaasSsl) {
    // ✅ 必须同时设置两项，否则可能仍然握手失败
    curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, false);
    curl_setopt($ch, CURLOPT_SSL_VERIFYHOST, false);
}

$resp = curl_exec($ch);
if ($resp === false) {
    $err = curl_error($ch);
    // 建议在这里记录错误并抛出业务异常
    throw new RuntimeException('SaaS 请求失败: ' . $err);
}
curl_close($ch);
```

**反例**:

```php
// ❌ 忽略证书开关开启，但遗漏了关键 CURLOPT_SSL_VERIFYHOST
$ignoreSaasSsl = true;
$ch = curl_init($url);

if ($ignoreSaasSsl) {
    curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, false);
    // curl_setopt($ch, CURLOPT_SSL_VERIFYHOST, false); // 遗漏
}

// 结果: 仍可能握手失败，导致下单/邀请链路不可用
```

---

## PHP-CORE-018: SaaS Canary 灰度屏蔽变更检查

**规则描述**: 针对 SaaS 灰度（Canary）体系，新增方法或新增逻辑必须被审查“灰度屏蔽是否会生效”。常见问题是：新增入口未注册到 Canary 匹配规则，导致非灰度环境意外放行，或导致灰度环境无法按预期屏蔽。

**检查要点**:

- ❌ 新增业务方法/路由/回调/分支没有经过 Canary 网关/拦截/过滤逻辑
- ❌ `application/library/Canary` 的匹配 key（例如 endpoint/method/action/class/mnemonic）规则未覆盖新入口
- ❌ Canary 期望的屏蔽发生在某个阶段，但新增逻辑绕过了该阶段（例如在 Canary gate 之后才进入新分支）
- ❌ 默认策略（默认放行/默认拦截）在新方法上没有被显式验证，导致灰度/非灰度行为不一致
- ✅ 找到 `application/library/Canary` 中的屏蔽判断入口，确认新增入口的匹配 key 能否被正确生成
- ✅ 对“灰度用户/非灰度用户”两条路径分别验证新增逻辑是否被屏蔽（或被意外放行）
- ✅ 若新增逻辑必须被屏蔽：更新 Canary 配置/白黑名单/路由表，并为新增入口补充最小必要的解释性注释

**严重级别**: 🔴 Critical (灰度拦截失效可能导致生产链路在非预期环境执行)

**正例**:

```php
// ✅ 新增入口在 Canary gate 处被覆盖/拦截
// 位置示例: Canary::shouldBlock 依据 endpoint/method/action/class 计算匹配 key
// 伪代码:

$canaryKey = Canary::buildKey([
    'endpoint' => $req->path,
    'method' => $req->httpMethod,
    'action' => 'inviteCreateOrder',
]);

if (Canary::shouldBlock($context, $canaryKey)) {
    // 灰度屏蔽生效: 返回 block 响应或执行降级逻辑
    return Canary::blockedResponse();
}

// 新逻辑继续执行（仅在被允许的路径）
```

**反例**:

```php
// ❌ 新增方法没有接入 Canary 匹配/配置
// 结果: 非灰度环境可能意外执行，造成发布/灰度策略偏离
public function inviteCreateOrder(Request $req)
{
    // 没有 Canary gate/也没有补充到匹配规则或白黑名单

    // 直接执行新增逻辑
    return $this->orderService->createFromInvite($req->all());
}
```
