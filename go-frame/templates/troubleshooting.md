# 常见问题排查

本文件只提供示例；规范以[工程规则](../SKILL.md#工程规则)为准，项目事实优先于示例。

规则引用：R8/R9/R10/R12/R15；入口见[按需资源](../SKILL.md#按需资源)。命令仅是授权本地/测试环境排错参考，本轮不执行远程操作。

## 问题 1：`.api` 文件语法错误

| 错误现象 | 原因候选 | 定位/处理 |
|---|---|---|
| syntax error near ... | 缺少 syntax 或声明格式错误 | 核对首行 `syntax = "v1"` |
| undefined type: any | 使用不支持的 any | 按契约用具体命名类型，不强行字符串化对象 |
| returns 附近解析错误/响应不符 | returns 声明残缺或与契约不符 | 核对 `returns (TypeName)`；合法无响应接口可省略 returns，不能一概认定缺少 returns 是错 |
| tag 解析/绑定失败 | tag 格式、位置或解码器语义不符 | optional 可在 json/form 绑定 tag 内；validate tag 是另一层校验 |
| 生成路由 404 | prefix 与路由拼接、注册或调用路径不符 | 查看实际 routes.go 的 Method/Path/注册逻辑 |

```bash
goctl api validate -api <name>.api
```

命名结构可以组合，如 `List []AppInfo`；匿名内联类型是否支持按锁定 goctl 确认。validate 通过不证明鉴权、DTO 和实际响应一致。

## 问题 2：RPC 服务发现失败

症状：`no endpoints available` 或 `connection refused`。

1. 核对已授权环境的 etcd 健康与客户端权限；示例只用于本地测试。
2. 核对服务端注册的 Key 与客户端实际查询 Key；名称相似不代表一致。
3. 核对服务端 `ListenOn`、启动日志及监听端口；连接拒绝还可能是网络/防火墙/端口错误，不全归因于 etcd。
4. 当前项目若使用非 etcd 路线，按真实发现配置排查，不复制本例要求。

```bash
# 授权本地环境示例；不在日志中放凭据
curl --fail --max-time 5 http://127.0.0.1:2379/health
# 已批准的精确服务前缀；避免扫全库
etcdctl get --prefix "api.rpc"
```

服务端 `Etcd.Key: api.rpc` 与客户端 `ApiRpc.Etcd.Key: api.rpc` 对账；基础 Config 类型见 R12。

## 问题 3：请求体解析失败（400 Bad Request）

症状：HTTP 400、绑定字段为零值或自定义错误响应。HTTP 状态与 body 格式取实际处理器/中间件，不假设统一 code/message。

1. 检查 POST JSON 的 `Content-Type: application/json` 及 JSON 语法。
2. 对照 json body / form query / path 参数位置与实际解码器；optional 是绑定选项，不替代 validator 或 presence。
3. 检查路径变量名与 path tag 的匹配。
4. 区分 Parse 失败、StructCtx 校验失败、JWT 中间件 401 与业务错误，参见 [errors](errors.md)。

```go
// 两种字段绑定对照（不是同一个 struct 的重复字段声明）：
// 若 Service 对应路由 /v1/:service/:command：
Service string `path:"service"`
// 若 Service 对应 JSON body 的 service：
Service string `json:"service"`
```

`json:",optional"` 与 `form:",optional"` 可用于各自绑定。json/form 混用限制引用主规则，不把 tag 的编码/绑定/校验语义混为一谈。null/缺失/显式零值区分见 [entity](entity.md)。

## 问题 4：路由 404

- 对照 prefix + route Path：`prefix: /v1` 与 `get /user/:id` 的目标是 `/v1/user/:id`。
- 若 prefix 带末尾斜杠，检查实际版本的验证和生成结果，不凭经验宣称所有版本都拒绝。
- 查看生成的 `internal/handler/routes.go` 中 `server.AddRoutes`、Method、Path 与 WithPrefix，再检查启动入口是否注册 handler。

```bash
# 只读候选定位；生成路径按当前项目替换
grep -nE "AddRoutes|WithPrefix|Method:|Path:" internal/handler/routes.go
```

路径正常仍 404 时核对网关重写、部署服务版本与请求 method。修改契约与再生成走 R1/R2/R4，不手改生成路由。

## 问题 5：Model 查询返回空/ErrNotFound

按实际 Model 的 sentinel 与方法签名检查不存在/系统故障，不把缓存未命中等同于记录不存在。下例 `GetByKeyCtx` 是项目扩展方法名占位，需匹配真实接口，不宣称生成器必有此方法。

```go
// internal/types/errors.go：固定公开错误（示例码按实际协议适配）
var ErrNotFound = lib.NewCodeError(404, "app not found")
var ErrInternal = lib.NewCodeError(500, "internal error")

// Logic 片段：app/err 的实际类型来自项目 Model。
app, err := l.svcCtx.AppModel.GetByKeyCtx(l.ctx, req.AppKey)
if err != nil {
    if errors.Is(err, model.ErrNotFound) || errors.Is(err, sqlc.ErrNotFound) {
        return nil, types.ErrNotFound
    }
    // 仅输出安全分类与必要标识；完整依赖错误可能含 DSN/参数。
    l.Logger.Error("app lookup dependency failure")
    return nil, types.ErrInternal
}
```

按项目实际 sentinel 裁剪 `model.ErrNotFound` / `sqlc.ErrNotFound`；二者不保证在所有锁定版本同时提供。

### REST 包装错误识别

```go
// 全局适配器内的识别片段；imports: errors、go-lib/lib。
var e *lib.CodeError
if errors.As(err, &e) && e != nil {
    // e.Code 是已核实版本的 int 字段，不是 Code() 方法。
    // HTTP 状态与公开 body 交项目响应适配器；不直接输出包装层 err.Error()。
    return publicStatus(e), publicBody(e)
}
```

`publicStatus/publicBody` 是项目注入的适配函数，不是 SDK API。`CodeError` 的 Msg/Message 与 Data() JSON 字段随版本不同，完整证据与处理器示例见 [errors](errors.md)。RPC SDK 领域错误不能天然视为 gRPC status；排查服务端传输拦截器及客户端映射（R8）。

## 配置/索引补充核查

- MySQL.DataSource 的 Config/YAML/svc 成套见 [config](config.md)，UseEnv 与空 DSN/密钥验证见 [etc-yaml](etc-yaml.md)。不打印配置对象来查凭据。
- MySQL 主键实际名为 `PRIMARY`，普通/唯一索引示例用 idx_/uk_；表字段、逻辑删除与查询过滤沿用 SKILL 业务门禁，不改名为 pk_。
- 限流 client 类型不匹配时，对照 Model CacheRedis / go-lib Client / go-zero *Redis 三类对象，见 [svc-context](svc-context.md)。
