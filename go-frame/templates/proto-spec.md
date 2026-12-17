# Proto Spec 模板（RPC 服务定义）

本文件只提供示例；规范以[工程规则](../SKILL.md#工程规则)为准，项目事实优先于示例。

规则引用：R1/R2/R12/R15 及主规则中的 `.api / .proto` 条目；入口见[按需资源](../SKILL.md#按需资源)。message 字段与编号沿用已确认契约，不以模板占位符覆盖。

## 用途

`.proto` 文件描述 RPC 接口，供 `goctl rpc protoc` 生成 gRPC Server/Client 骨架；流程见[工程规则](../SKILL.md#工程规则)（R1/R2）。

- **使用时机**：新建 RPC 服务或添加新的 RPC 方法时，首先编辑此文件
- **所属层次**：接入层规范文件 + 基础设施层（client stub 生成）

**生成命令示例**：

```bash
goctl rpc protoc <name>.proto \
  --go_out=. --go-grpc_out=. --zrpc_out=. \
  --style go_zero
```

---

## 完整模板

```protobuf
syntax = "proto3";

package xxx;

// 本例 go_package 对应输出目录 xxx
option go_package = "./xxx";

// ============================================================
// 通用响应（可选，也可为每个服务定义专属响应）
// ============================================================
message BaseResponse {
  int32  Code    = 1;
  string Message = 2;
}

// ============================================================
// 新 message 示例（字段大驼峰为团队约定；已发布编号按 R15 保留）
// ============================================================
message GetXxxByIdReq {
  int64 Id = 1;
}

message GetXxxByKeyReq {
  string Key = 1;
}

message CreateXxxReq {
  string Name      = 1;
  string Tag       = 2;
  int64  ServiceId = 3;
}

// ============================================================
// 响应消息
// ============================================================
message XxxInfo {
  int64  Id         = 1;
  string Name       = 2;
  string Tag        = 3;
  int64  Status     = 4;
  int64  CreateTime = 5;
}

message CreateXxxResp {
  int64 Id = 1;
}

message ListXxxReq {
  int32  Page     = 1;
  int32  PageSize = 2;
  string Keyword  = 3;
}

message ListXxxResp {
  int64        Total = 1;
  repeated XxxInfo List  = 2;
}

// ============================================================
// 服务定义（每个方法对应一个业务操作）
// ============================================================
service XxxService {
  rpc GetXxxById(GetXxxByIdReq)   returns(XxxInfo);
  rpc GetXxxByKey(GetXxxByKeyReq) returns(XxxInfo);
  rpc CreateXxx(CreateXxxReq)     returns(CreateXxxResp);
  rpc ListXxx(ListXxxReq)         returns(ListXxxResp);
}
```

---

## 字段说明

### Proto3 类型映射

| Proto 类型 | Go 类型 | 适用场景 |
|-----------|---------|---------|
| `string` | `string` | 文本、ID、URL、枚举值 |
| `int64` | `int64` | 数据库 ID、时间戳（秒）、金额（分） |
| `int32` | `int32` | 状态枚举、分页页码/大小 |
| `uint64` | `uint64` | 无符号计数、资源 ID（正整数） |
| `bool` | `bool` | 开关标志 |
| `repeated` 标量 | `[]T` | 如 repeated int64 → []int64 |
| `repeated` message | `[]*T`（常规 Go protobuf Open API） | 如 repeated OrderInfo → []*OrderInfo，实际看生成代码 |
| message 字段 | `*T`（常规 Open API） | 嵌套消息有存在性，Opaque API 以生成访问器为准 |
| `optional` 标量 | `*T`（常规 Open API） | 显式存在性，如 optional int64 → *int64 |
| `bytes` | `[]byte` | 二进制数据 |

### 示例命名速查

| 元素 | 示例形态 | 示例 |
|------|---------|------|
| package | 小写单词 | `package api` |
| message | 大驼峰 | `GetAppInfoResp` |
| field | 大驼峰（团队约定，非官方惯例） | `AppKey`、`CreateTime` |
| service | 大驼峰 + `Service` 后缀 | `ApiService` |
| rpc 方法 | 大驼峰，动词开头 | `GetAppInfo`、`CreateOrder` |

---

## 正例

### 正例 1：API 服务（多查询维度 + 大量业务字段）

> 说明：内部 API 管理服务，同一资源提供多个查询入口（ByKey / ByTag / ByTagWithSourceId），响应消息包含完整业务字段包括熔断开关。本例初始编号连续；已发布编号保留，废弃字段按 R15 reserved，不为连续性重排。

```protobuf
syntax = "proto3";

package api;

option go_package = "./api";

message GetInfoByKeyReq {
  string AppKey = 1;
}

message GetInfoByTagReq {
  string Tag = 1;
}

message GetInfoByTagWithSourceIdReq {
  string Tag      = 1;
  string SourceId = 2;
}

message GetAppInfoResp {
  uint64 Id              = 1;
  uint64 PlatformId      = 2;
  string Tag             = 3;
  string Name            = 4;
  string Key             = 5;
  string Secret          = 6;
  string ServiceName     = 7;
  uint64 ExpireTime      = 8;
  int64  TokenAuthType   = 9;   // 1：标准token，2：平台方shop_id
  string CallbackUrl     = 10;
  string TestCallbackUrl = 11;
  string AuthUrl         = 12;
  string TestAuthUrl     = 13;
  uint64 RequestRate     = 14;  // 限流：令牌生成速率
  uint64 RequestBurst    = 15;  // 限流：令牌桶最大值
  int64  PublicType      = 16;  // 1:私有 2:公开
  string Config          = 17;  // JSON 配置字符串
  uint64 Status          = 18;  // 0:禁用 1:开启
  int64  AuditTime       = 19;
  string Token           = 20;
  bool   Breaker         = 21;  // 熔断开关
}

service Api {
  rpc GetAppInfo(GetInfoByKeyReq)                        returns(GetAppInfoResp);
  rpc GetAppInfoByTag(GetInfoByTagReq)                   returns(GetAppInfoResp);
  rpc GetAppInfoByTagWithSourceId(GetInfoByTagWithSourceIdReq) returns(GetAppInfoResp);
}
```

---

### 正例 2：订单服务（CRUD + 列表分页 + repeated 嵌套）

> 说明：展示完整 CRUD 方法组合，`ListOrderResp` 使用 `repeated OrderInfo` 表示列表，分页参数用 int32，金额用 int64（分为单位）。

```protobuf
syntax = "proto3";

package order;

option go_package = "./order";

message CreateOrderReq {
  int64  UserId    = 1;
  int64  ProductId = 2;
  int32  Quantity  = 3;
  int64  Amount    = 4;   // 单位：分
  string Remark    = 5;
}

message CreateOrderResp {
  int64  OrderId    = 1;
  string OrderNo    = 2;
}

message GetOrderReq {
  int64 OrderId = 1;
}

message OrderInfo {
  int64  OrderId    = 1;
  string OrderNo    = 2;
  int64  UserId     = 3;
  int64  Amount     = 4;
  int32  Status     = 5;   // 1:待支付 2:已支付 3:已取消
  int64  CreateTime = 6;
}

message ListOrderReq {
  int64 UserId   = 1;
  int32 Page     = 2;
  int32 PageSize = 3;
  int32 Status   = 4;   // 0 表示不过滤
}

message ListOrderResp {
  int64             Total = 1;
  repeated OrderInfo List  = 2;
}

service OrderService {
  rpc CreateOrder(CreateOrderReq) returns(CreateOrderResp);
  rpc GetOrder(GetOrderReq)       returns(OrderInfo);
  rpc ListOrder(ListOrderReq)     returns(ListOrderResp);
}
```

---

## 局部适配说明

生成、RPC Config 与契约流程见[工程规则](../SKILL.md#工程规则)（R1/R2/R12/R15，语法与字段编号见该节 `.api / .proto` 条目）。

- `xxx`、服务名与消息名是示例；输出包路径按项目真实 module、生成目录及已确认契约适配。
- proto3 已移除 `required`；未标 optional 的普通标量是隐式 presence，缺失与默认零值不可直接区分；`optional` 标量是显式 presence。message 有存在性，repeated/map 不提供单独的 presence。
- 已发布字段的兼容性与 reserved 见 R15；下方只用独立演示 message，不改上方业务示例的名称、字段或编号。
- 字段名与 Go 关键字（如 `type`、`func`）冲突时，检查生成的 Go 标识符及编译结果，不凭模板重命名已发布字段。

```protobuf
// 独立 presence / 废弃字段示例，不向现有业务 message 添加字段。
message PresenceExample {
  reserved 2;
  reserved "LegacyValue";
  optional int64 Value = 1;
}
```

常规 Open API 下 `Value == nil` 表示未提供，指针指向 0 表示显式提供零。废弃编号和名称 reserved 后不复用，不能为了连续编号重新排列已发布字段。
