# 文档生成模板（README / API / RPC 文档）

本文件只提供示例；规范以[工程规则](../SKILL.md#工程规则)为准，项目事实优先于示例。

规则引用：R5/R8/R12/R13/R15/R16；入口见[按需资源](../SKILL.md#按需资源)。版本、字段、鉴权和状态码从已确认契约、锁定 go.mod 与实际响应提取，不新增文档交付政策。

## 用途

以下保留服务 README、API、RPC 文档的完整内容模板，供团队成员和下游调用方理解与接入；文档交付要求见[执行闭环](../SKILL.md#执行闭环)。

| 文档 | 面向对象 | 内容 | 放置位置 |
|------|---------|------|---------|
| **README.md** | 开发者 / 运维 | 服务概述、快速启动、配置说明、项目结构 | 服务根目录 |
| **API.md** | REST 接口调用方 | 路由清单、请求/响应参数、错误码、调用示例 | 服务根目录 |
| **RPC.md** | RPC 接口调用方 | Proto 方法清单、请求/响应结构、错误码、接入说明 | 服务根目录 |

- **使用与更新时机**：参见[工作流路由](../SKILL.md#工作流路由)与[执行闭环](../SKILL.md#执行闭环)

---

## README.md 模板

> REST 和 RPC 服务通用。根据服务类型选择对应的启动命令和配置说明。

````markdown
# <服务名称>

<一句话描述服务的核心职责>

## 快速启动

### 前置条件

- Go `<项目 go.mod 的 go/toolchain 声明>`（不按模板升级）
- goctl（`goctl --version`）
- etcd（实际使用 etcd 注册/发现时）
- Redis（实际使用 Model/业务场景/限流时）
- MySQL（如使用本地 DB）

### 本地运行

```bash
# 1. 使用已锁定依赖；如确需 tidy，按已确认范围单独执行
# 不在启动指引中默认升级/安装依赖

# 2. 按项目已有配置加载入口设置授权环境变量/配置中心
# MYSQL_DSN/JWT_SECRET 等不输出；UseEnv 和空值校验见配置模板
# 仅项目确有 yaml.example 时按其说明复制，不假设该文件存在

# 3. 启动服务
go run <service>.go -f etc/<service>.yaml
```

### 构建

```bash
go build -o <service> <service>.go
./<service> -f etc/<service>.yaml
```

## 服务信息

| 项目 | 值 |
|------|---|
| 服务名 | `<service-name>` |
| 类型 | REST API / RPC |
| 端口 | `8888`（REST）/ `8080`（RPC） |
| 框架 | `<go.mod 实际选定的 go-zero 版本>` |
| 数据库 | MySQL（表：`<table1>`, `<table2>`） |
| 缓存 | `<Model CacheRedis / 项目业务 Redis 场景 / 原生限流，按实际列>` |
| 依赖 RPC | `<upstream-rpc-1>`、`<upstream-rpc-2>` |

## 项目结构

```
<service-name>/
├── <service>.go           # 入口
├── <service>.api          # API 规范（REST）/ .proto（RPC）
├── etc/
│   └── <service>.yaml     # 运行时配置
├── internal/
│   ├── config/            # 配置结构
│   ├── handler/           # HTTP Handler（goctl 生成）
│   ├── logic/             # 业务逻辑（核心代码）
│   ├── svc/               # ServiceContext 依赖注入
│   └── types/             # 请求/响应类型 + 错误码
├── model/                 # Model 层（goctl 生成）
├── entity/<domain>/       # command 项目：每个 command 的契约定义，按实际目录
├── consts/                # 场景 flag，按项目实际包
└── lib/                   # 业务 redis / limiter 等项目包装器
```

## 配置说明

关键配置项（`etc/<service>.yaml`）：

| 配置路径 | 说明 | 默认值 |
|---------|------|-------|
| `Host` / `ListenOn` | REST 地址 / RPC host:port | `0.0.0.0` / `0.0.0.0:8080` |
| `Port` | 监听端口 | `8888` |
| `Auth.AccessSecret` / `AccessExpire` | JWT 密钥 / int64 秒 | 授权环境注入 / 按契约 |
| `MySQL.DataSource` | DSN，不在文档展示实际值 | 授权环境注入 |
| `RedisConf` / `LimitRedis` | 业务 go-lib 配置 / 原生限流配置 | 类型分别核对 |
| `CacheRedis[0].Host` | Redis 地址 | `127.0.0.1:6379` |
| `ApiRpc.Etcd.Key` | 上游 RPC 服务发现 Key | `api.rpc` |

## 接口文档

- REST 服务：[API.md](./API.md)
- RPC 服务：[RPC.md](./RPC.md)

## 开发指南

```bash
# 修改 .api/.proto 后按 SKILL 执行闭环确认契约、计划并保护已有文件
# 生成指令/模板来源取当前 plan；不直接覆盖现有工程

# 运行测试
go test ./... -count=1 -v

# 查看覆盖率
go test ./internal/logic/... -cover
```
````

---

## API.md 模板（REST 接口文档）

> 从已确认契约、`.api`、实际 Logic/错误适配器和认证中间件提取；command 业务字段另从对应 entity 与真实解码器提取，不能只记录网关 Data 外壳。

````markdown
# <服务名称> API 文档

> Base URL: `http://localhost:8888`
>
> 版本: v1.0

## 接口清单

| 方法 | 路径 | 说明 | 鉴权 |
|------|-----|------|------|
| POST | `/v1/xxx` | 创建资源 | JWT（本例） |
| GET | `/v1/xxx/:id` | 获取详情 | JWT（本例） |
| GET | `/v1/xxx` | 列表查询 | JWT |

---

## POST /v1/xxx — 创建资源

### 请求参数

| 字段 | 类型 | 必填 | 说明 | 校验规则 |
|------|------|------|------|---------|
| `name` | string | 是 | 资源名称 | 1-100 字符 |
| `service_id` | int64 | 是 | 关联服务 ID | > 0 |
| `tag` | string | 否 | 标签 | - |

### 请求示例

```bash
curl -X POST http://localhost:8888/v1/xxx \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${ACCESS_TOKEN}" \
  -d '{
    "name": "my-app",
    "service_id": 1,
    "tag": "production"
  }'
```

### 响应

**成功（本例 HTTP 200，直接 CreateXxxResponse）：**

```json
{
    "id": 42
}
```

**失败：**

```json
{
    "code": 400,
    "message": "invalid input"
}
```

---

## GET /v1/xxx/:id — 获取详情

### 路径参数

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `id` | int64 | 是 | 资源 ID |

### 请求示例

```bash
curl http://localhost:8888/v1/xxx/42 \
  -H "Authorization: Bearer ${ACCESS_TOKEN}"
```

### 响应

本例详情沿用 api-spec 的 Response：data 是 JSON 编码字符串，不是 JSON object；只有已确认此协议时使用此格式。

```json
{
    "code": 0,
    "message": "ok",
    "data": "{\"id\":42,\"name\":\"my-app\",\"status\":1}"
}
```

---

## GET /v1/xxx — 列表查询（需 JWT）

### 请求头

| Header | 值 | 说明 |
|--------|---|------|
| `Authorization` | `Bearer <token>` | JWT Token |

### 查询参数

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|-------|------|
| `page` | int | 否 | 1 | 页码 |
| `page_size` | int | 否 | 10 | 每页条数（1-100） |
| `keyword` | string | 否 | - | 搜索关键词 |

### 请求示例

```bash
curl "http://localhost:8888/v1/xxx?page=1&page_size=20&keyword=test" \
  -H "Authorization: Bearer ${ACCESS_TOKEN}"
```

### 响应

```json
{
    "total": 100,
    "list": [
        {"id": 1, "name": "app-1", "status": 1},
        {"id": 2, "name": "app-2", "status": 1}
    ]
}
```

---

## 错误码

| Code | HTTP Status | 说明 | 处理建议 |
|------|-------------|------|---------|
| 400 | `<项目参数/Parse 适配状态>` | 参数校验失败 | 检查请求参数格式 |
| 401 | `<实际认证中间件状态，默认 JWT 拒绝可为 401>` | 未登录/Token 无效 | 重新获取 Token |
| 403 | `<项目权限适配状态>` | 无权限 | 确认用户角色 |
| 404 | `<项目领域错误适配状态>` | 资源不存在 | 确认 ID 是否正确 |
| 409 | `<项目冲突适配状态>` | 唯一键冲突 | 检查是否重复创建 |
| 500 | `<项目内部错误适配状态>` | 系统内部错误 | 联系服务端排查 |
| 1001+ | `<已确认业务协议状态>` | 业务自定义错误码 | 参考具体公开错误消息 |

记录业务 code 与 HTTP Status 的两个维度，不规定全部 HTTP 200。Parse/JWT 中间件与 Logic 领域错误可能走不同适配链；body 的 msg/message/data 字段来自锁定 CodeError/项目 DTO。上方失败 JSON 仅表示选择了 code/message 的示例契约。公开登录等例外独立列出实际路由/防滥用机制，不自动公开创建资源。
````

---

## RPC.md 模板（RPC 接口文档）

> 从已确认 `.proto`、Logic、锁定生成代码和服务端传输拦截器提取；字段编号/存在性与发布兼容性对账 R15。SDK 领域码与 gRPC status 分开记录，未验证传输映射不宣称客户端收到对应 status。

````markdown
# <服务名称> RPC 文档

> 协议: gRPC (proto3)
>
> 服务发现: etcd Key = `<service-name>.rpc`

## 方法清单

| RPC 方法 | 请求类型 | 响应类型 | 说明 |
|---------|---------|---------|------|
| `GetXxxById` | `GetXxxByIdReq` | `XxxInfo` | 按 ID 查询 |
| `GetXxxByKey` | `GetXxxByKeyReq` | `XxxInfo` | 按 Key 查询 |
| `CreateXxx` | `CreateXxxReq` | `CreateXxxResp` | 创建资源 |
| `ListXxx` | `ListXxxReq` | `ListXxxResp` | 列表查询 |

---

## GetXxxById — 按 ID 查询

### 请求

```protobuf
message GetXxxByIdReq {
  int64 Id = 1;  // 资源 ID；隐式 presence，正数要求来自业务校验而非 proto required
}
```

### 响应

```protobuf
message XxxInfo {
  int64  Id         = 1;
  string Name       = 2;
  string Tag        = 3;
  int64  Status     = 4;  // 0:禁用 1:开启
  int64  CreateTime = 5;  // Unix 时间戳（秒）
}
```

### 错误码

以下为传输映射示例，只有实际拦截器/客户端测试证明此映射时才作为项目保证；SDK CodeError 的领域码另列，不默认天然等于 gRPC status。

| gRPC Code | 场景 |
|-----------|------|
| `InvalidArgument` | Id ≤ 0 |
| `NotFound` | 资源不存在 |
| `Internal` | 数据库查询异常 |

---

## CreateXxx — 创建资源

### 请求

```protobuf
message CreateXxxReq {
  string Name      = 1;  // 名称；长度/必填约束按已确认业务契约填写
  string Tag       = 2;  // 标签；proto 普通标量不提供 required
  int64  ServiceId = 3;  // 关联服务 ID；正数约束按业务校验对账
}
```

### 响应

```protobuf
message CreateXxxResp {
  int64 Id = 1;  // 新建资源 ID
}
```

### 错误码

以下为传输映射示例，只有实际拦截器/客户端测试证明此映射时才作为项目保证；SDK CodeError 的领域码另列，不默认天然等于 gRPC status。

| gRPC Code | 场景 |
|-----------|------|
| `InvalidArgument` | 参数缺失或格式错误 |
| `AlreadyExists` | 资源已存在（唯一键冲突） |
| `Internal` | 数据库写入异常 |

---

## 接入指南

### 1. 添加 RPC 客户端依赖

```go
// config.go
XxxRpc zrpc.RpcClientConf
```

### 2. YAML 配置

```yaml
XxxRpc:
  Etcd:
    Hosts:
      - 127.0.0.1:2379
    Key: <service-name>.rpc   # 必须与 RPC 服务端 Etcd.Key 一致
```

### 3. ServiceContext 初始化

```go
XxxRpc: xxxclient.NewXxxClient(zrpc.MustNewClient(c.XxxRpc))
```

### 4. Logic 中调用

```go
resp, err := l.svcCtx.XxxRpc.GetXxxById(l.ctx, &xxx.GetXxxByIdReq{Id: id})
if err != nil {
    st, ok := status.FromError(err)
    if ok && st.Code() == codes.NotFound {
        return nil, types.ErrNotFound
    }
    l.Logger.Error("rpc GetXxxById failed: dependency error") // 原始 status/错误链不进入公开示例日志
    return nil, types.ErrInternal
}
```

---

## gRPC 错误码对照

> 完整 gRPC 错误码速查表（含场景说明和 REST↔RPC 映射）见 Skill 的 `templates/errors.md` 示例资源；项目文档按实际错误定义填写。

| gRPC Code | 适用场景（速查）|
|-----------|--------------|
| `InvalidArgument (3)` | 参数缺失/格式错误 |
| `NotFound (5)` | 资源不存在 |
| `AlreadyExists (6)` | 唯一键冲突 |
| `PermissionDenied (7)` | 无权限 |
| `Internal (13)` | 系统内部错误（兜底）|
| `Unavailable (14)` | 服务暂时不可用 |
````

---

## 生成指引

### 文档信息来源

| 文档内容 | 提取自 |
|---------|-------|
| 接口清单/鉴权 | `.api` 的 @handler/@doc/@server + 实际 middleware/注册路由 + 契约公开例外 |
| 请求参数 | `.api` type/tag；command 项目另读 entity/<domain>/<command>_entity.go 与 Data 解码路径 |
| 校验/存在性 | validate tag、实际调用入口/组合校验、null/缺失处理与已确认契约 |
| 响应结构 | `.api` response/command Resp、实际 DTO 映射与 erroradapter；区分 data string/object/list |
| 错误码 | 项目 `internal/types/errors.go`；写法参考 [errors.md](errors.md) 示例 |
| RPC 方法 | `.proto` 文件的 `service` + `message` 定义 |
| 配置说明 | `internal/config/config.go` + `etc/*.yaml` |

### 自动化辅助

```bash
# 从 .api 文件提取路由信息
goctl api doc -dir .

# 查看已注册路由
grep -nE "AddRoutes|WithPrefix|Method:|Path:" internal/handler/routes.go
```

---

## 规则引用

[工程规则](../SKILL.md#工程规则)：R5/R8/R12/R13/R15/R16；文档交付与同步检查见[执行闭环](../SKILL.md#执行闭环)，示例环境安全见[安全约束](../SKILL.md#安全约束)。上方 README / API / RPC 模板内容保留，按项目事实填充。
