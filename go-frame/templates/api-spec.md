# API Spec 模板（REST 接口定义）

本文件只提供示例；规范以[工程规则](../SKILL.md#工程规则)为准，项目事实优先于示例。

规则引用：R1/R2/R15 及主规则中的 `.api / .proto` 条目；入口见[按需资源](../SKILL.md#按需资源)。下文占位字段按已确认接口契约适配，不覆盖契约。

## 用途

`.api` 文件描述 REST 接口，供 `goctl api go` 生成 Handler/Logic/Routes 骨架；流程见[工程规则](../SKILL.md#工程规则)（R1/R2）。

- **使用时机**：新建 REST 接口或修改已有接口时，首先编辑此文件
- **所属层次**：接入层（starter）规范文件，不含业务逻辑

**生成命令示例**：

```bash
goctl api go -api <name>.api -dir . --style go_zero
```

---

## 完整模板

```api
syntax = "v1"

info(
    title:   "服务名称"
    desc:    "服务描述"
    author:  "开发者姓名"
    email:   "邮箱@example.com"
    version: "v1.0"
)

// ============================================================
// 字符串 data 网关协议示例（只适用于已确认该协议的接口）
// ============================================================
type Response {
    Code int    `json:"code"`
    Msg  string `json:"message"`
    Data string `json:"data,optional"`
}

// ============================================================
// 请求/响应类型定义
// ============================================================
type (
    CreateXxxRequest {
        Name      string `json:"name"      validate:"required,min=1,max=100"`
        ServiceId int64  `json:"service_id" validate:"required,gt=0"`
        Tag       string `json:"tag,optional"`
    }

    CreateXxxResponse {
        Id int64 `json:"id"`
    }

    GetXxxRequest {
        Id int64 `path:"id" validate:"required,gt=0"`
    }

    ListXxxRequest {
        Page     int    `form:"page,default=1"     validate:"gte=1"`
        PageSize int    `form:"page_size,default=10" validate:"gte=1,lte=100"`
        Keyword  string `form:"keyword,optional"`
    }

    XxxInfo {
        Id     int64  `json:"id"`
        Name   string `json:"name"`
        Status int64  `json:"status"`
    }

    ListXxxResponse {
        Total int64     `json:"total"`
        List  []XxxInfo `json:"list"`
    }
)

// ============================================================
// 资源接口（本例选择 JWT；目标项目按已确认鉴权契约适配）
// ============================================================
@server(
    jwt: Auth
    group: resource
)
service xxx-api {
    @doc "创建 Xxx"
    @handler CreateXxx
    post /v1/xxx (CreateXxxRequest) returns (CreateXxxResponse)

    @doc "获取 Xxx 详情"
    @handler GetXxx
    get /v1/xxx/:id (GetXxxRequest) returns (Response)
}

// ============================================================
// 需要 JWT 鉴权的接口（按需使用）
// ============================================================
@server(
    jwt:    Auth
    group:  protected
    prefix: /v1
)
service xxx-api {
    @doc "列表查询（需登录）"
    @handler ListXxx
    get /xxx (ListXxxRequest) returns (ListXxxResponse)
}
```

---

## 字段说明

### type 字段 Tag 速查

| Tag 类型 | 用法示例 | 说明 |
|---------|---------|------|
| `json:"name"` | POST body 字段 | 请求体 JSON 字段绑定 |
| `path:"id"` | URL 路径参数 `/xxx/:id` | 路由路径参数绑定 |
| `form:"page"` | GET 查询参数 `?page=1` | URL Query 参数绑定 |
| `json:"tag,optional"` | 可选字段 | 末尾加 `,optional` 表示非必填 |
| `form:"size,default=10"` | 带默认值 | `,default=值` 设置默认值 |
| `validate:"required"` | 必填校验 | 配合 go-playground/validator |
| `validate:"required,gt=0"` | 必填且大于 0 | 组合校验规则 |
| `validate:"min=1,max=100"` | 长度范围 | 字符串长度或数值范围 |

### @server 注解说明

| 注解 | 说明 | 示例 |
|-----|------|------|
| `jwt: Auth` | 开启 JWT 鉴权，读取 config.Auth 配置 | `jwt: Auth` |
| `group: xxx` | 将 handler 分组到子目录 | `group: user` |
| `prefix: /v1` | 路由前缀 | `prefix: /api/v1` |
| `middleware: Logger` | 自定义中间件 | `middleware: RateLimit,Log` |

---

## validate tag 速查

> 配合 `go-playground/validator`，在 type 字段上声明校验规则，在 Logic 层通过 `svcCtx.Validator.StructCtx(ctx, req)` 触发校验。

### 数值 / 长度约束

| Tag | 含义 | 示例 |
|-----|------|------|
| `required` | 必填 | `validate:"required"` |
| `min=X` / `max=X` | 字符串长度或数值范围 | `validate:"min=8,max=100"` |
| `len=X` | 精确长度（字符串/切片/map） | `validate:"len=11"`（手机号 11 位） |
| `gte=X` / `lte=X` | ≥ / ≤（数值） | `validate:"gte=18,lte=120"` |
| `gt=X` / `lt=X` | > / <（数值） | `validate:"required,gt=0"` |
| `eq=X` / `ne=X` | 等于 / 不等于 | `validate:"ne=0"` |

### 格式校验

| Tag | 含义 | 示例 |
|-----|------|------|
| `email` | 邮箱格式 | `validate:"required,email"` |
| `url` | URL 格式（含协议） | `validate:"required,url"` |
| `uri` | URI 格式（可不含协议） | `validate:"omitempty,uri"` |
| `uuid` | UUID 格式（v1-v5） | `validate:"required,uuid"` |
| `ip` | IPv4 或 IPv6 地址 | `validate:"omitempty,ip"` |
| `numeric` | 纯数字字符串 | `validate:"required,numeric"` |
| `alpha` | 纯字母 | `validate:"alpha"` |
| `alphanum` | 字母 + 数字 | `validate:"alphanum"` |
| `datetime=layout` | 日期时间格式 | `validate:"datetime=2006-01-02"` |

### 枚举 / 条件

| Tag | 含义 | 示例 |
|-----|------|------|
| `oneof=a b c` | 枚举值（空格分隔） | `validate:"oneof=active inactive deleted"` |
| `omitempty` | 可选字段为空时跳过后续校验 | `validate:"omitempty,min=2"` |
| `required_if` | 条件必填 | `validate:"required_if=Type 1"` |
| `excluded_with` | 与指定字段互斥 | `validate:"excluded_with=EndDate"` |

### 跨字段校验

| Tag | 含义 | 示例 |
|-----|------|------|
| `eqfield=Field` | 等于另一个字段 | `validate:"eqfield=Password"`（确认密码） |
| `gtfield=Field` | 大于另一个字段 | `validate:"gtfield=StartTime"`（结束 > 开始） |
| `ltfield=Field` | 小于另一个字段 | `validate:"ltfield=MaxPrice"` |

---

## 正例

### 正例 1：网关回调接口（path 参数 + 标准认证字段）

> 说明：此网关示例用 path 区分服务和命令，AppKey/Token/Signature 为签名协议字段，Data 是 JSON 编码字符串。字段存在不等于完成验签；以已确认协议与实际中间件/Logic 核查为准。

```api
syntax = "v1"

info(
    title:   "myt callback api"
    desc:    "内部 API 网关"
    author:  "wiki"
    email:   "wukun@example.com"
    version: "v1.0"
)

type (
    Response {
        Code int    `json:"code"`
        Msg  string `json:"message"`
        Data string `json:"data,optional"`
    }

    // 网关通用请求：AppKey + 签名 + 业务数据
    GatewayRequest {
        AppKey    string `json:"app_key"              validate:"required"`
        RequestId string `json:"request_id"           validate:"required"`
        Timestamp int64  `json:"timestamp"            validate:"required,gt=0"`
        Service   string `path:"service"              validate:"required"`   // 路由：服务名
        Command   string `path:"command"              validate:"required"`   // 路由：命令名
        Token     string `json:"token"                validate:"required"`
        Signature string `json:"signature"            validate:"required"`
        Tag       string `json:"tag,optional"`
        SourceId  string `json:"source_id,optional"`
        Data      string `json:"data"                 validate:"required"`
    }
)

service callback-api {
    @doc "统一网关回调接口"
    @handler default
    post /v1/:service/:command (GatewayRequest) returns (Response)
}
```

---

### 正例 2：带 JWT 鉴权的 CRUD 接口组

> 说明：本例创建、详情与列表均用 JWT。只有契约明确公开的登录/注册等例外才另建公开分组；不把“创建资源”自动视为公开。list 的分页参数使用 `form` tag。

```api
syntax = "v1"

info(
    title:   "应用管理 API"
    desc:    "管理应用信息"
    author:  "yourname"
    email:   "yourname@example.com"
    version: "v1.0"
)

type (
    CreateAppRequest {
        Name    string `json:"name"    validate:"required,min=2,max=50"`
        Tag     string `json:"tag"     validate:"required"`
        AppKey  string `json:"app_key" validate:"required"`
    }

    CreateAppResponse {
        Id int64 `json:"id"`
    }

    GetAppRequest {
        Id int64 `path:"id" validate:"required,gt=0"`
    }

    AppInfo {
        Id      int64  `json:"id"`
        Name    string `json:"name"`
        Tag     string `json:"tag"`
        Status  int64  `json:"status"`
    }

    ListAppRequest {
        Page     int    `form:"page,default=1"      validate:"gte=1"`
        PageSize int    `form:"page_size,default=20" validate:"gte=1,lte=100"`
        Status   int64  `form:"status,optional"`
    }

    ListAppResponse {
        Total int64     `json:"total"`
        List  []AppInfo `json:"list"`
    }
)

// 创建资源与查询分组分别展示 JWT 标注
@server(
    jwt: Auth
    group: create
)
service app-api {
    @doc "创建应用（需登录）"
    @handler CreateApp
    post /v1/app (CreateAppRequest) returns (CreateAppResponse)
}

// 需要鉴权的接口
@server(
    jwt:    Auth
    group:  app
    prefix: /v1
)
service app-api {
    @doc "获取应用详情"
    @handler GetApp
    get /app/:id (GetAppRequest) returns (AppInfo)

    @doc "应用列表"
    @handler ListApp
    get /app (ListAppRequest) returns (ListAppResponse)
}
```

---

### 正例 3：内部 REST 查询接口（本例采用 JWT）

> 说明：这是 HTTP `.api`，不是 RPC/proto，也不由 `.api` 声明 etcd 发现。内部调用同样对账鉴权协议；本例保留简单业务 Key 并采用 JWT，若项目使用签名/服务身份认证则按契约适配。

```api
syntax = "v1"

info(
    title:   "内部服务接口"
    desc:    "供其他服务调用，不对外暴露"
    author:  "yourname"
    email:   "yourname@example.com"
    version: "v1.0"
)

type (
    InternalGetRequest {
        AppKey string `json:"app_key" validate:"required"`
    }

    InternalGetResponse {
        Id     int64  `json:"id"`
        Status int64  `json:"status"`
        Config string `json:"config"`
    }
)

@server(
    jwt: Auth
    group: internal
)
service internal-api {
    @doc "内部查询接口"
    @handler InternalGet
    post /internal/get (InternalGetRequest) returns (InternalGetResponse)
}
```

---

## 局部适配说明

生成与契约流程见[工程规则](../SKILL.md#工程规则)（R1/R2/R15，语法/tag/style 与生成校验见该节 `.api / .proto` 条目）。

- 网关 `Response.Data string` 表示 JSON 编码字符串；列表 `[]XxxInfo` 是真实 JSON 数组。两者是不同协议示例，不能把前者自动改成 object，也不能把列表压成字符串。
- `.api` 支持引用命名类型（如 `List []AppInfo` 或 `Data AppInfo`）；不支持的匿名内联声明不作为模板形式。已确认契约决定具体组合。
- `optional` 是绑定选项，不等于 validator 的 `omitempty`，也不自动提供缺失/null/零值区分；存在性示例见 [entity](entity.md)。tag 选择与 `StructCtx` 调用按实际解码器核对。
- 每个 JWT handler 保留 `@doc`。公开例外按契约独立分组，不以模板推定目标项目认证实现。
