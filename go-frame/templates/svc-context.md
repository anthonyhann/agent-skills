# ServiceContext 模板（依赖注入容器）

规范只引用 [SKILL R6/R7/R9/R10/R12/R17/R18](../SKILL.md#工程规则)。本文件是局部实现示例；module、Model、RPC、字段与预算以项目事实为准，不新增未确认能力。

## 非泛型注入与构造边界

下面选用 [handler](handler.md) 的 Xxx Model 和订单缓存场景，Model 构造签名来自 [model](model.md)，订单接口/DTO **直接导入** [redis](redis.md)，不复制另一套 Load/Store/Evict API。订单源是项目适配接口，不是 SDK 已有方法：实现内部复用启动时创建的生成 RPC client，将真实 proto 字段转换为同一 `OrderDetailDTO`，错误经 [errors](errors.md) 的 `FromRPC` 转换。没有订单场景的项目删去对应依赖，不从模板增加订单契约。

```go
package svc

import (
	"context"
	"errors"
	"reflect"
	"time"

	"github.com/go-playground/validator/v10"
	"github.com/zeromicro/go-zero/core/stores/sqlx"

	"<module>/auth"
	"<module>/internal/config"
	projectredis "<module>/lib/redis"
	"<module>/model"
)

// 项目适配器接口；返回字段和值域取已确认业务契约，不猜 proto。
type OrderSource interface {
	Fetch(ctx context.Context, id string) (projectredis.OrderDetailDTO, error)
}

type OrderDependencies struct {
	Cache  projectredis.OrderDetailCache
	Source OrderSource
	TTL    time.Duration
}

// 用于已选择订单缓存的服务；无泛型，兼容生成 Handler 的 *svc.ServiceContext。
type ServiceContext struct {
	Config        config.Config
	Validator     *validator.Validate
	Auth          *auth.Service // 本例选用 JWT；不选用时移除此字段和 auth import
	XxxModel      model.XxxModel
	OrderCache    projectredis.OrderDetailCache
	OrderSource   OrderSource
	OrderCacheTTL time.Duration
}

// 仅启动时检查接口 typed-nil，不在每次业务调用反射。
func nilDependency(v any) bool {
	if v == nil {
		return true
	}
	switch reflect.ValueOf(v).Kind() {
	case reflect.Chan, reflect.Func, reflect.Interface, reflect.Map, reflect.Pointer, reflect.Slice:
		return reflect.ValueOf(v).IsNil()
	default:
		return false
	}
}

func NewServiceContext(c config.Config, orders OrderDependencies) (*ServiceContext, error) {
	if nilDependency(orders.Cache) || nilDependency(orders.Source) || orders.TTL <= 0 {
		return nil, errors.New("order dependencies are not configured")
	}
	conn := sqlx.NewMysql(c.MySQL.DataSource)
	return &ServiceContext{
		Config:        c,
		Validator:     validator.New(),
		XxxModel:      model.NewXxxModel(conn, c.CacheRedis),
		OrderCache:    orders.Cache,
		OrderSource:   orders.Source,
		OrderCacheTTL: orders.TTL,
	}, nil
}
```

这是**显式调整过签名的手写 svc 构造示例**，不是 goctl 默认的单参构造器。已生成入口需在 R4 允许的增量接入处同步为下面的双参、双返回值调用；生成 Handler/Logic 构造签名仍为 `NewGetXxxLogic(ctx, *svc.ServiceContext)`。如果项目保留单参 svc 工厂，则在其内部使用项目现有依赖装配/启动失败机制，不保留一处单参调用另一处双参定义。Model 仅在已确认存在 `XxxModel/NewXxxModel` 时使用；App 项目需一致替换为 `AppModel/NewAppModel`，不得一边注入 App 一边访问 Xxx。

## 订单缓存与 RPC 源装配

以下是启动入口**增量片段**，imports 为项目 `svc`、项目 `lib/redis` 的 `projectredis` 别名与 go-zero `core/logx`。`c` 已由 [config](config.md)/[YAML](etc-yaml.md) 的加载链校验；`limits` 从 SKILL policy 获取，`orderTTL` 从已确认缓存方案获取，二者不是 Config 中虚构的新字段。`source` 是复用真实生成 RPC client 的 `svc.OrderSource` 实现，先处理其构造错误；不逐请求创建 client。

```go
cacheClient, err := projectredis.New(&c.RedisConf, limits)
if err != nil {
	return err // 启动失败交现有安全日志链，不打印配置/驱动原文
}
defer func() {
	if err := cacheClient.Close(); err != nil {
		logx.Error("business_redis_close_failed") // 不输出驱动原文
	}
}() // 所在启动函数直到 server.Start() 返回才退出
svcCtx, err := svc.NewServiceContext(c, svc.OrderDependencies{
	Cache: cacheClient.Orders(), Source: source, TTL: orderTTL,
})
if err != nil {
	return err
}
// handler.RegisterHandlers(server, svcCtx)
// server.Start()
```

`projectredis.New(*businessredis.Config, Limits) (*projectredis.Client,error)` 和 `Orders() OrderDetailCache` 是 redis 模板提供的项目包装器构造，不是 go-lib 方法；底层 `go-lib@v0.13.14/redis.New(*Config) (*Client,error)` 的客户端内嵌 go-redis/v9.Client，只留在包装器内。`CacheRedis` 仅交 Model；`RedisConf` 交项目业务包装器；不能混传。初始化/关闭资源由已有生命周期管理器处理，New 不等于 Redis 连通性探测。go-zero v1.10.3 的 `sqlx.SqlConn` 无 `Close`，`RawDB()` 明确要求调用者不要关闭共享池；不能给此 Model 装配臆造 `conn.Close()` 或 `RawDB().Close()`。RPC client 与 Model/原生 Redis 的框架共享资源按锁定版本的既有 shutdown 链管理；只对本入口拥有的业务包装器调用 Close。server 的 Stop 应晚注册 defer（先停服、再关闭业务 Redis），构造失败也走 Redis cleanup，不能在一个立即返回的装配 helper 中 defer Close 后把已关闭的客户端交给 server。

## JWT 按需装配

本例非泛型 ServiceContext 已声明 `Auth *auth.Service`。只选订单时使用上面的 NewServiceContext；同时选择 JWT 时在同一 `package svc` 增加以下工厂（imports 为 `<module>/auth`、`<module>/internal/config`），按 [jwt](jwt.md) 检查 typed-nil 并实际注入：

```go
func NewAuthenticatedServiceContext(c config.Config, orders OrderDependencies,
	store auth.SessionStore, accounts auth.AccountChecker) (*ServiceContext, error) {
	if nilDependency(store) || nilDependency(accounts) {
		return nil, auth.ErrConfig
	}
	authSvc, err := auth.New(auth.Config{
		AccessSecret: c.Auth.AccessSecret, AccessExpire: c.Auth.AccessExpire,
	}, store, accounts)
	if err != nil {
		return nil, err
	}
	sc, err := NewServiceContext(c, orders)
	if err != nil {
		return nil, err
	}
	sc.Auth = authSvc
	return sc, nil
}
```

入口将上面的 `svc.NewServiceContext(c, orders)` 替换为 `svc.NewAuthenticatedServiceContext(c, orders, cacheClient, accounts)`，检查 err 后才注册路由；`orders` 是同一 OrderDependencies，`accounts` 是已初始化的真实 Model/RPC 适配器。保护分组接入 `svcCtx.Auth.Middleware(erroradapter.RejectAuth)`，不能只创建 Auth 而遗漏赋值或路由检查。工厂不取得资源关闭所有权，启动入口仍覆盖所有失败分支和停服后的 cleanup。

`cacheClient` 实现 `auth.SessionStore`，不是 OrderDetailCache；两个 Put 的接收者不同，不混用。Middleware 的 Reject 接入 `erroradapter.RejectAuth`，登录/登出 Logic 的错误交 `erroradapter.ToREST`；见 [errors](errors.md)。原生 JWT 日志与 middleware 顺序的阻断项仍以 jwt 模板证据为准。

## 原生限流仅在基础设施包装器持有

选择限流时，ServiceContext 增加项目已确认 `MerchantLimiter` 场景接口及字段，不向 Logic 暴露裸 Redis。构造在 `lib/limiter` 中，imports 为 go-zero `core/stores/redis` 的 `limitredis`、`core/limit` 的 `limit` 及项目 consts：

```go
native, err := limitredis.NewRedis(c.LimitRedis)
if err != nil {
	return err
}
period := limit.NewPeriodLimit(
	c.MerchantLimit.WindowSeconds, c.MerchantLimit.Quota, native, consts.MerchantLimitFlag,
)
// period 交项目场景实现；不当作 MerchantLimiter 直接注入。
```

本机 go-zero v1.10.1 核实 `NewRedis(RedisConf, ...Option) (*Redis,error)`，`TakeCtx(ctx,key) (int,error)`：Allowed/HitQuota 放行，OverQuota 超额，Unknown/error 依赖故障。TokenLimiter 的 `AllowCtx` 只有 bool，Redis 故障会回退进程内 rescue limiter，不宣称原生 fail-closed。

## 轻量与多 RPC

轻量 REST 只保留 Config、Validator（业务需要时）、OrderCache/OrderSource/TTL，不创建 MySQL/Model/LimitRedis；数据库 RPC 只用 Config、Validator/Model。每个实际 RPC 对应配置与生成客户端，适配器内部持有单例，不猜 `apiclient.ApiClient` 的接口。增减字段与构造入口同步，引用 R7/R12，不升级 toolchain 或新增无关依赖。
