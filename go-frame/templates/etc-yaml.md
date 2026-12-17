# YAML 配置文件模板（运行时配置）

本文件只提供示例；规范以[工程规则](../SKILL.md#工程规则)为准，项目事实优先于示例。

规则引用：R7/R12/R13/R18；入口见[按需资源](../SKILL.md#按需资源)。以下是配置形态示例，不运行服务、不展示凭据。

## REST：与 Config 完整场景对应

```yaml
Name: example-api
Host: 0.0.0.0
Port: 8888
Timeout: 10000 # 毫秒
LogConf:
  Mode: file
  Path: /data/logs/<project>/<service>
  KeepDays: 3
  Compress: true
  Verbose: 2
MySQL:
  DataSource: "${MYSQL_DSN}"
CacheRedis:
  - Host: 127.0.0.1:6379
    Pass: "${MODEL_REDIS_PASSWORD}"
    Type: node
RedisConf:
  address: "127.0.0.1:6379"
  db: 0
  password: "${BUSINESS_REDIS_PASSWORD}"
  pool_size: 100
LimitRedis:
  Host: 127.0.0.1:6379
  Pass: "${LIMIT_REDIS_PASSWORD}"
  Type: node
MerchantLimit:
  WindowSeconds: 60
  Quota: 100
Auth:
  AccessSecret: "${JWT_SECRET}"
  AccessExpire: 86400 # int64 秒，24 小时
ApiRpc:
  Etcd:
    Hosts:
      - 127.0.0.1:2379
    Key: api.rpc
ApiClient:
  Timeout: 5s
```

## RPC：与 Config 数据库场景对应

```yaml
Name: example-rpc
ListenOn: 0.0.0.0:8080
Etcd:
  Hosts:
    - 127.0.0.1:2379
  Key: example.rpc
LogConf:
  Mode: file
  Path: /data/logs/<project>/<service>
  KeepDays: 3
  Compress: true
  Verbose: 2
MySQL:
  DataSource: "${MYSQL_DSN}"
CacheRedis:
  - Host: 127.0.0.1:6379
    Pass: "${MODEL_REDIS_PASSWORD}"
    Type: node
```

## 环境加载：UseEnv 与启动校验

`${...}` 不会凭模板自动生效。本地缓存 go-zero v1.10.1 的 `conf.Load` 使用 `conf.UseEnv()` 启用 `os.ExpandEnv`，未设置变量会展开为空；展开结果还需有效 YAML。下面是完整 REST 场景的入口片段；RPC/轻量服务仅验证各自已声明并使用的字段。配置中心已有加载链路时先核对其展开行为，参见 R12/R13。

```go
// 在已有入口中使用；imports: core/conf、strings、errors，以及项目 config。
func loadConfig(path string) (config.Config, error) {
    var c config.Config
    if err := conf.Load(path, &c, conf.UseEnv()); err != nil {
        // 加载器错误可能含配置内容；对外使用固定消息，不附带 DSN。
        return c, errors.New("configuration load failed")
    }
    if strings.TrimSpace(c.MySQL.DataSource) == "" ||
        strings.Contains(c.MySQL.DataSource, "${") {
        return c, errors.New("MySQL.DataSource is missing or unexpanded")
    }
    if strings.TrimSpace(c.Auth.AccessSecret) == "" ||
        strings.Contains(c.Auth.AccessSecret, "${") {
        return c, errors.New("Auth.AccessSecret is missing or unexpanded")
    }
    if c.Auth.AccessExpire <= 0 {
        return c, errors.New("Auth.AccessExpire must be positive")
    }
    if c.MerchantLimit.WindowSeconds <= 0 || c.MerchantLimit.Quota <= 0 {
        return c, errors.New("MerchantLimit settings must be positive")
    }
    return c, nil
}
```

凭据由已确认的环境/配置中心提供；不在 shell 中打印、回显或写入示例 DSN。加载失败先查环境是否设置、UseEnv 是否启用，不把配置对象整段输出。

## 参数速查与环境适配

| Key | 用途/单位 | 示例 |
|---|---|---|
| Name | 服务日志/监控标识 | 当前服务名，不据此推导 Etcd.Key |
| Host / Port | REST 地址/端口 | `0.0.0.0` / `8888` |
| Timeout | REST 超时毫秒 | 10000；本地调试可按方案 30000 |
| ListenOn | RPC 地址与端口 | `0.0.0.0:8080` |
| Etcd.Hosts / Key | 注册/发现 | 客户端 Key 与服务端实际注册值对账 |
| LogConf.Mode | 日志输出 | 本地 console；生产 file；volume 能力按锁定 logger 核实 |
| LogConf.Path | 日志目录 | `/data/logs/<project>/<service>` |
| KeepDays / Compress | 保留/压缩 | 3 / true |
| Verbose | 日志详细度示例 | 0 ERROR、1 WARN、2 INFO、3 DEBUG，按实际 logger 版本核实 |
| CacheRedis.Type | Model 原生缓存部署 | node / cluster |
| RedisConf.pool_size | 业务连接池 | 本地 10 / 场景示例 100 |
| Auth.AccessExpire | JWT 秒数 | 86400 |

轻量 REST 使用 Config 的 LogConf/RedisConf/ApiRpc，不携带无用 MySQL/Auth/CacheRedis/限流配置。本地可调整为 console 日志、小连接池；生产集群示例把 CacheRedis 的 Host/Type 改为真实集群地址/cluster，etcd Hosts 使用已确认的多个节点（如 etcd-1/2/3），业务客户端集群支持按 go-lib 锁定版本确认，不仅凭地址宣称集群支持。测试/生产配置中心（MDP/Apollo）接入参见 R14。

完整配置分别管理三类 Redis，即使部署地址相同也保持参数类型与装配职责分离；扩展多 RPC 时在 Config、YAML、svc 同步对应字段。
