# Config 模板（服务配置结构）

本文件只提供示例；规范以[工程规则](../SKILL.md#工程规则)为准，项目事实优先于示例。

规则引用：R7/R12/R13/R18；入口见[按需资源](../SKILL.md#按需资源)。`<module>` 取项目 go.mod；版本与构造签名取锁定依赖，示例不新增依赖。

## REST：DB + 业务场景 Redis + JWT + RPC + 原生限流

以下是一个选择了这些能力的服务，不是每个服务的默认依赖清单。与 [YAML](etc-yaml.md) 和 [svc](svc-context.md) 的同名完整场景配套。

```go
package config

import (
    "time"

    "github.com/zeromicro/go-zero/core/stores/cache"
    limitredis "github.com/zeromicro/go-zero/core/stores/redis"
    "github.com/zeromicro/go-zero/rest"
    "github.com/zeromicro/go-zero/zrpc"
    "github.com/your-org/go-libs/go-lib/lib/logger"
    businessredis "github.com/your-org/go-libs/go-lib/redis"
)

type Config struct {
    rest.RestConf
    LogConf logger.LogConf
    MySQL struct {
        DataSource string
    }
    CacheRedis cache.CacheConf
    RedisConf businessredis.Config
    LimitRedis limitredis.RedisConf
    MerchantLimit struct {
        WindowSeconds int
        Quota int
    }
    Auth struct {
        AccessSecret string
        AccessExpire int64 // 秒
    }
    ApiRpc zrpc.RpcClientConf
    ApiClient struct {
        Timeout time.Duration
    }
}
```

## RPC：数据库服务

对应 YAML 的 RPC 场景；这里不使用 JWT、业务 Redis 或限流，就不声明这些字段。

```go
package config

import (
    "github.com/zeromicro/go-zero/core/stores/cache"
    "github.com/zeromicro/go-zero/zrpc"
    "github.com/your-org/go-libs/go-lib/lib/logger"
)

type Config struct {
    zrpc.RpcServerConf
    LogConf logger.LogConf
    MySQL struct {
        DataSource string
    }
    CacheRedis cache.CacheConf
}
```

## 轻量 REST：业务缓存 + 上游 RPC

```go
package config

import (
    "github.com/zeromicro/go-zero/rest"
    "github.com/zeromicro/go-zero/zrpc"
    "github.com/your-org/go-libs/go-lib/lib/logger"
    businessredis "github.com/your-org/go-libs/go-lib/redis"
)

type Config struct {
    rest.RestConf
    LogConf logger.LogConf
    RedisConf businessredis.Config
    ApiRpc zrpc.RpcClientConf
}
```

## 字段与类型速查

| 字段 | 类型/作用 | 装配点 |
|---|---|---|
| REST / RPC 基础配置 | `rest.RestConf` / `zrpc.RpcServerConf` | Host/Port/Timeout 或 ListenOn/Etcd |
| `LogConf` | go-lib `logger.LogConf` | 项目现有日志初始化；Mode/Path/KeepDays |
| `MySQL.DataSource` | string DSN | `sqlx.NewMysql(c.MySQL.DataSource)`；不输出 DSN |
| `CacheRedis` | go-zero `cache.CacheConf`（数组、可集群） | `model.NewXxxModel(conn, c.CacheRedis)` |
| `RedisConf` | go-lib `redis.Config` | `redis.New(&c.RedisConf)` 在已核实 v0.13.14 返回 `*Client, error`，交项目 `lib/redis` 包装器 |
| `LimitRedis` | go-zero `core/stores/redis.RedisConf` | 独立原生 `*redis.Redis`，交基础设施限流包装器 |
| `MerchantLimit` | 窗口秒数/配额 | 项目场景 `MerchantLimit.Take(ctx, merchantID)` |
| `Auth` | AccessSecret string / AccessExpire int64 | JWT 秒级有效期，加载与空值验证见 YAML 模板 |
| `ApiRpc` 等 | `zrpc.RpcClientConf` | 一个实际依赖对应一个字段；增加 MerchantRpc/OrderRpc/DeliveryRpc 时同步 YAML 与 svc |
| `ApiClient.Timeout` | time.Duration | YAML 可用 `5s`；项目 HTTP 客户端装配 |

## 局部适配说明

Model 缓存、业务 Redis、原生限流 Redis 是三种不同用途与类型，地址可以按部署方案共用，但对象不能混传。业务层接收场景接口，不接收 go-lib 裸客户端；限流只向业务暴露商户等身份粒度的场景方法。相关边界引用 R6/R7/R12/R17，不在此另立政策。
