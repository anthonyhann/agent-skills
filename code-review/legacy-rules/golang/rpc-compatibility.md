# Golang RPC 接口向下兼容性规范

适用于基于 protobuf（.proto / .pb.go）+ go-zero RPC 封装的服务接口变更审查。核心目标：拦截会导致**上线后跨版本反序列化错乱、调用方崩溃、服务端 nil panic** 的破坏性接口变更，并约束变更与发布顺序。

> **审查触发**: diff 触达 `*.proto`、`*.pb.go`、`rpc/**`、RPC 服务端 `*logic.go` 时启用本规则。
> **比对基准**: 兼容性判断必须以**旧版本 .proto / 已发布接口**为基准对比，无基准时提示用户提供旧版定义。

---

## GO-RPC-001: proto 字段编号 (tag number) 禁止复用或改动

**规则描述**: protobuf 的线上序列化依赖字段编号（tag number）而非字段名。已发布字段的编号一旦改动或被其他字段复用，旧版本调用方/存量数据将按错误编号解析，导致字段错位、反序列化错乱甚至 panic。字段编号一经发布即视为永久契约。

**严重级别**: 🔴 Critical (跨版本反序列化错乱)

**检查要点**:
- ❌ 修改已发布字段的编号（如 `string name = 2;` 改为 `string name = 3;`）
- ❌ 将已删除字段的编号分配给新字段（编号复用）
- ❌ 调整字段顺序时连带改动编号
- ✅ 新增字段使用全新、未被使用过的编号
- ✅ 字段名可在协商后调整，但编号必须保持不变
- ✅ 编号 19000-19999 为 protobuf 保留段，不得使用

**正例**:
```protobuf
message Order {
  int64 order_id = 1;
  string channel_tag = 2;
  // 新增字段使用全新编号 3，不复用任何历史编号
  string remark = 3;
}
```

**反例**:
```protobuf
message Order {
  int64 order_id = 1;
  string channel_tag = 3;  // BUG: 原本是 2，改编号导致旧调用方解析错位
  string remark = 2;       // BUG: 复用了原 channel_tag 的编号 2
}
```

---

## GO-RPC-002: 删除或重命名字段必须用 reserved 占位

**规则描述**: 删除字段后，其编号与名称必须通过 `reserved` 声明永久保留，防止未来误复用导致兼容性事故。重命名等价于"删除旧名 + 新增新名"，旧编号同样需要保留语义。

**严重级别**: 🔴 Critical (编号/名称误复用风险)

**检查要点**:
- ❌ 直接删除字段且未添加 `reserved`
- ❌ 重命名字段后未保留旧编号的 reserved 占位
- ✅ 删除字段时同时 `reserved <编号>;` 与 `reserved "<字段名>";`
- ✅ 优先考虑标记 `[deprecated = true]` 而非物理删除

**正例**:
```protobuf
message Order {
  int64 order_id = 1;
  // 删除了原 channel_tag = 2 字段
  reserved 2;
  reserved "channel_tag";
  string remark = 3;
}
```

**反例**:
```protobuf
message Order {
  int64 order_id = 1;
  // 直接删除 channel_tag = 2，未 reserved，未来新字段可能复用编号 2 引发事故
  string remark = 3;
}
```

---

## GO-RPC-003: 已发布字段类型禁止不兼容变更

**规则描述**: 已发布字段的类型变更必须满足 protobuf 的 wire 兼容性。不兼容的类型变更（如数值类型与字符串互换、singular 改 repeated）会导致旧数据解析失败或语义错乱。

**严重级别**: 🔴 Critical (wire 不兼容)

**检查要点**:
- ❌ `int32`/`int64`/`bool`/`enum` 与 `string`/`bytes` 之间互改（wire type 不同）
- ❌ singular 字段改为 `repeated`（或反向），改变 wire 解析方式
- ❌ `int32` 改 `uint32`/`sint32` 等对负数语义不兼容的变更
- ✅ 兼容变更范围内调整（如 `int32`/`int64`/`uint32`/`bool`/`enum` 互转，仅当取值范围安全）
- ✅ 需要换类型时新增新字段并 reserve 旧字段，而非原地改类型

**正例**:
```protobuf
message User {
  int64 user_id = 1;
  // 需要把 status 从 int 换成枚举：新增新字段，保留旧字段
  int32 status = 2 [deprecated = true];
  UserStatus status_v2 = 3;
}
```

**反例**:
```protobuf
message User {
  int64 user_id = 1;
  string status = 2;   // BUG: 原本是 int32 status = 2，改成 string，wire type 不兼容
}
```

---

## GO-RPC-004: enum 已有取值禁止删除或改值，需保留 0 值默认

**规则描述**: enum 的整数值是序列化契约。删除或改动已发布的 enum 值会导致旧数据映射错乱；proto3 要求第一个值（0 值）作为默认值，新增值不得占用已有整数。

**严重级别**: 🟡 Warning (枚举映射错乱)

**检查要点**:
- ❌ 删除已发布的 enum 取值
- ❌ 修改已有 enum 名对应的整数值
- ❌ proto3 中 0 值缺失或被改名/改义
- ✅ enum 第一个值固定为 `XXX_UNSPECIFIED = 0`
- ✅ 新增取值使用未占用的新整数
- ✅ 调用方对未知 enum 值有兜底处理（落到默认/UNSPECIFIED 分支）

**正例**:
```protobuf
enum UserStatus {
  USER_STATUS_UNSPECIFIED = 0;  // 0 值默认，永久保留
  USER_STATUS_ACTIVE = 1;
  USER_STATUS_FROZEN = 2;
  USER_STATUS_DELETED = 3;      // 新增值用新整数
}
```

**反例**:
```protobuf
enum UserStatus {
  USER_STATUS_ACTIVE = 0;       // BUG: 缺少 UNSPECIFIED 0 值默认
  USER_STATUS_FROZEN = 1;       // BUG: 原本 ACTIVE=1/FROZEN=2，整数值被改，旧数据映射错乱
}
```

---

## GO-RPC-005: RPC method 禁止删除、重命名或改签名

**规则描述**: service 中的 RPC method 名与其 request/response 消息类型构成调用契约。删除/重命名 method 会让旧调用方收到 "method not found"；request/response 类型替换会导致两端解析错乱。

**严重级别**: 🔴 Critical (调用方 method not found / 解析错乱)

**检查要点**:
- ❌ 删除或重命名已发布的 RPC method
- ❌ 更换 method 的 request 或 response 消息类型
- ❌ 调整 streaming 语义（unary ↔ stream）
- ✅ 需要变更时新增 `XxxV2` method，旧 method 标 `deprecated` 并保留兼容窗口
- ✅ request/response 内部通过新增字段扩展，而非更换消息类型

**正例**:
```protobuf
service OrderService {
  rpc CreateOrder(CreateOrderReq) returns (CreateOrderResp);
  // 需要新协议时新增 V2，旧方法保留
  rpc CreateOrderV2(CreateOrderV2Req) returns (CreateOrderV2Resp);
}
```

**反例**:
```protobuf
service OrderService {
  // BUG: 原 CreateOrder 被重命名为 SubmitOrder，旧调用方全部报 method not found
  rpc SubmitOrder(CreateOrderReq) returns (CreateOrderResp);
}
```

---

## GO-RPC-006: service 名 / package 名禁止随意变更

**规则描述**: proto 的 `package`、service 名、go_package 共同决定 RPC 路由路径与生成代码的包路径。随意变更会同时打断线上路由（调用方按旧全限定名寻址失败）与下游编译。

**严重级别**: 🔴 Critical (路由失效 / 编译断裂)

**检查要点**:
- ❌ 修改已发布的 proto `package` 名
- ❌ 重命名 service（如 `OrderService` → `OrderRpc`）
- ❌ 随意改 `option go_package`，导致生成代码导入路径变更连锁
- ✅ package/service 名一经发布保持稳定
- ✅ 确需重构时走灰度双跑 + 调用方迁移完成后再下线旧 service

**正例**:
```protobuf
syntax = "proto3";
package order.v1;                       // 发布后保持稳定
option go_package = "github.com/your-org/order/rpc/pb;pb";

service OrderService {                  // service 名保持稳定
  rpc CreateOrder(CreateOrderReq) returns (CreateOrderResp);
}
```

**反例**:
```protobuf
syntax = "proto3";
package order;                          // BUG: 原本 order.v1，改 package 后调用方寻址失败
option go_package = "github.com/your-org/order/rpc/pbnew;pbnew";  // BUG: 改 go_package 连锁断编译

service OrderRpc {                      // BUG: service 重命名，路由失效
  rpc CreateOrder(CreateOrderReq) returns (CreateOrderResp);
}
```

---

## GO-RPC-007: 新增字段必须为可选语义，不得设为强制必填

**规则描述**: 新增字段时，旧版本调用方不会传该字段，服务端拿到的是零值。新字段不得在语义上被当作"必填"强校验，否则旧调用方请求会被全部拒绝；同理服务端新增 response 字段，旧调用方需能忽略未知字段（protobuf 默认支持）。

**严重级别**: 🟡 Warning (旧调用方被拒)

**检查要点**:
- ❌ 对新增 request 字段做 `if req.NewField == "" { return error }` 强制校验
- ❌ 假设旧调用方一定会传新字段
- ✅ 新字段提供合理默认值/降级逻辑
- ✅ 仅在调用方全部升级后，才在新版本收紧校验
- ✅ 利用 protobuf 对未知字段的前向兼容（旧版反序列化忽略未知字段）

**正例**:
```go
func (l *CreateOrderLogic) CreateOrder(in *pb.CreateOrderReq) (*pb.CreateOrderResp, error) {
    // 新增字段 channel_tag：旧调用方不传时走默认渠道，不强制报错
    channelTag := in.ChannelTag
    if channelTag == "" {
        channelTag = defaultChannel
    }
    // ...
}
```

**反例**:
```go
func (l *CreateOrderLogic) CreateOrder(in *pb.CreateOrderReq) (*pb.CreateOrderResp, error) {
    // BUG: 新增字段就强制必填，导致所有旧版本调用方请求被拒
    if in.ChannelTag == "" {
        return nil, errors.New("channel_tag required")
    }
    // ...
}
```

---

## GO-RPC-008: go-zero logic 层必须对入参字段做 nil/零值防御

**规则描述**: 服务端 logic 层处理 RPC 入参时，**禁止假设对端一定传了某个字段或某个嵌套结构非空**。旧版本调用方、灰度期的混合流量都可能不传新字段或不传嵌套 message，直接解引用会触发空指针 panic，造成线上 RPC 大面积报错。这是 "RPC panic" 的最高频根因。

**严重级别**: 🔴 Critical (服务端 nil panic)

**检查要点**:
- ❌ 直接解引用嵌套 message 指针字段（如 `in.User.Id`）而未判空
- ❌ 直接对 repeated/map 字段取下标而未判 `len`
- ❌ 对 oneof 字段不判断当前激活分支就强转
- ✅ 嵌套 message 先判 `if in.GetUser() == nil` 或用 `in.GetUser().GetId()` 安全访问器
- ✅ repeated/map 先判 `len()` 再访问
- ✅ 对零值字段提供默认值降级

**正例**:
```go
func (l *GetOrderLogic) GetOrder(in *pb.GetOrderReq) (*pb.GetOrderResp, error) {
    // 旧调用方可能不传嵌套的 Operator，使用 getter 安全访问
    operatorID := in.GetOperator().GetId()  // Operator 为 nil 时返回零值，不 panic

    if len(in.GetOrderIds()) == 0 {         // repeated 字段先判空
        return nil, errInvalidParam
    }
    firstID := in.GetOrderIds()[0]
    // ...
}
```

**反例**:
```go
func (l *GetOrderLogic) GetOrder(in *pb.GetOrderReq) (*pb.GetOrderResp, error) {
    operatorID := in.Operator.Id          // BUG: 旧调用方不传 Operator，nil 解引用 → panic
    firstID := in.OrderIds[0]             // BUG: 不判 len，空切片下标越界 → panic
    // ...
}
```

---

## GO-RPC-009: RPC 变更与发布顺序合规、PR 标注兼容性影响

**规则描述**: RPC 接口变更必须遵循"先扩展后收缩、服务端先于调用方"的发布顺序，避免上线时序错位导致短暂不兼容。变更 PR 应显式标注兼容性影响，便于审计与回溯。

**严重级别**: 🟢 Suggestion (变更治理 / 审计)

**检查要点**:
- ❌ 调用方先于服务端使用新字段/新 method（服务端尚未支持）
- ❌ 同一次变更里既新增又删除字段且未拆分发布
- ❌ PR 描述未说明本次接口变更是否破坏兼容
- ✅ 发布顺序：先 .proto + 服务端发布兼容版本 → 验证 → 调用方升级 → 确认无旧流量后再下线旧字段/method
- ✅ 破坏性变更走灰度双跑，新旧 method/字段并存一个迭代周期
- ✅ PR 描述标注："本次新增字段 X（向下兼容）/ 废弃 method Y（保留至 vN）"

**正例**(变更说明示意):
```text
本次 RPC 变更兼容性说明：
- 新增 CreateOrderReq.channel_tag = 4（可选，旧调用方不传走默认渠道，向下兼容）
- CreateOrder 保持不变；新增 CreateOrderV2 用于新协议，旧方法保留至 2026-09 下线
- 发布顺序：rpc 服务端先发 → 灰度验证 → 上游调用方升级
```

**反例**:
```text
本次变更：把 CreateOrder 的入参类型换成新结构，顺手删掉了 channel_tag 字段。
（未标注兼容性影响、删字段无 reserved、调用方未协调升级顺序）
```

---

## 审查建议

发现违反 RPC 兼容性规范时：

1. **明确指出违反的规则编号**（如 GO-RPC-001）与对应的旧版定义差异
2. **区分破坏性变更（Critical）与治理建议（Suggestion）**
3. **给出向下兼容的替代方案**（新增字段/方法 + reserved + 灰度发布顺序）
4. **重点提示 panic 风险点**（GO-RPC-008 的 nil/零值防御）

**报告格式示例**:
```markdown
### 违反 GO-RPC-001: proto 字段编号被改动

**位置**: `order/rpc/pb/order.proto:12`

**问题**: 字段 `channel_tag` 编号由 2 改为 3，旧版本调用方/存量数据将按错误编号解析。

**风险**: 跨版本反序列化错位，上线后字段串值，可能引发下游 panic。

**建议**: 还原 `channel_tag` 编号为 2；如需新增字段，使用未占用的新编号。

