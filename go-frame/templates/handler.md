# Handler 与 Logic 层模板（局部请求链路参考）

规范只引用 [SKILL.md](../SKILL.md#工程规则) R1/R2/R4/R6–R9/R15–R18；本文件不另定义政策。**只选当前接口需要的块**，在已确认契约生成的骨架中增量实现；不是整套 CreateOrderReq/字段脚手架。`Xxx/App`、字段和 svc 名均是示例，不是项目事实；module 从目标 `go.mod` 替换，不因模板把 `Userid/userId` 改成新契约。

链路：HTTP → Handler Parse → Logic 校验/Model/RPC/场景缓存 → OkJsonCtx/ErrorCtx。Model 方法首参 ctx，依赖单例装配见 [svc-context](svc-context.md)，缓存实现见 [redis](redis.md)，固定 REST 错误来自 [errors](errors.md) 的 `internal/types/errors.go`（R8）。不要在 Logic 直接操作 DB、裸 Redis 或保存请求 ctx 到共享客户端。

## 生成 Handler 与 Logic 三要素

下面是**结构参考，不手造生成文件**（R2）。依赖 `<module>` 下已经由真实 `.api` 生成的 types/logic/svc；Parse 依据实际 json/form/path tag，validator tag 另在 Logic 执行。完整工程校验前替换 module 与契约标识。

```go
package handler

import (
	"net/http"

	"github.com/zeromicro/go-zero/rest/httpx"

	"<module>/internal/erroradapter"
	"<module>/internal/logic"
	"<module>/internal/svc"
	"<module>/internal/types"
)

func GetXxxHandler(svcCtx *svc.ServiceContext) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var req types.GetXxxRequest
		if err := httpx.Parse(r, &req); err != nil {
			httpx.ErrorCtx(r.Context(), w, &erroradapter.RequestParseError{Err: err})
			return
		}
		l := logic.NewGetXxxLogic(r.Context(), svcCtx)
		resp, err := l.GetXxx(&req)
		if err != nil {
			httpx.ErrorCtx(r.Context(), w, erroradapter.ToREST(err))
			return
		}
		httpx.OkJsonCtx(r.Context(), w, resp)
	}
}
```

每个生成 Logic 都有 `logx.Logger`、`ctx context.Context`、`svcCtx *svc.ServiceContext`，构造时 `logx.WithContext(ctx)`。下面完整展示一次，其它块仅展示方法增量与所需 imports，不冒充可独立运行的服务。

## 核心示例 1：REST 校验、查询与创建竞争

**依赖片段**：本局部示例的已确认输入是 Get 的 `Key string`，输出 `Id int64`；Create 输入 `Key/Name string, Status int64`，输出 `Id int64`。只用于字段与类型确实匹配的项目，否则按 R1/R15 对账替换，不擅自生成这些字段。真实 `BIGINT UNSIGNED` 生成实体 `Id uint64`；Get 输出前只接受正数且不超过 `math.MaxInt64`，否则返回固定 Internal。Create 的 `LastInsertId` 仍为 `int64`，不与查询实体 ID 混同。Get/Exists/Add 对应 [model](model.md) 的 ctx 契约；读取过滤软删除，但不把禁用等同删除；唯一键预查与唯一索引一致，包含禁用和软删除等所有占用记录。

Get 文件（依赖生成 types、ServiceContext.XxxModel 与 Validator 单例）：

```go
package logic

import (
	"context"
	"errors"
	"math"

	"github.com/zeromicro/go-zero/core/logx"
	basemodel "github.com/your-org/go-libs/go-lib/model"

	"<module>/internal/svc"
	"<module>/internal/types"
)

type GetXxxLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

func NewGetXxxLogic(ctx context.Context, svcCtx *svc.ServiceContext) *GetXxxLogic {
	return &GetXxxLogic{Logger: logx.WithContext(ctx), ctx: ctx, svcCtx: svcCtx}
}

func (l *GetXxxLogic) GetXxx(req *types.GetXxxRequest) (*types.GetXxxResponse, error) {
	if req == nil {
		return nil, types.ErrInvalidInput
	}
	if err := l.svcCtx.Validator.StructCtx(l.ctx, req); err != nil {
		return nil, types.ErrInvalidInput // 不把 validator 内部错误全文对外暴露
	}
	if req.Key == "" {
		return nil, types.ErrInvalidInput
	}
	row, err := l.svcCtx.XxxModel.GetByKey(l.ctx, req.Key)
	if err != nil {
		if errors.Is(err, basemodel.ErrNotFound) {
			return nil, types.ErrNotFound
		}
		// 这里只记录操作/错误类别；驱动原文可能含 SQL、业务键或凭据。
		l.Logger.Error("get xxx failed: model dependency error")
		return nil, types.ErrInternal
	}
	if row == nil || row.Id == 0 || row.Id > math.MaxInt64 {
		l.Logger.Error("get xxx failed: invalid model response")
		return nil, types.ErrInternal
	}
	// 生成实体为 uint64；仅在正数且 int64 可表示后转换，不改变已确认 DTO。
	return &types.GetXxxResponse{Id: int64(row.Id)}, nil
}
```

创建方法增量（放入已生成 `CreateXxxLogic`；此块的 imports 对应该方法）。模型的 AddXxxData 包含 Utime，缺省 ctime 由 BaseModel 自动补；示例初始 utime=0 的含义见 model，不复制生成实体。

```go
package logic

import (
	"<module>/internal/types"
	"<module>/model"
)

func (l *CreateXxxLogic) CreateXxx(req *types.CreateXxxRequest) (*types.CreateXxxResponse, error) {
	if req == nil {
		return nil, types.ErrInvalidInput
	}
	if err := l.svcCtx.Validator.StructCtx(l.ctx, req); err != nil {
		return nil, types.ErrInvalidInput
	}
	if req.Key == "" || (req.Status != 0 && req.Status != 1) {
		return nil, types.ErrInvalidInput
	}
	exists, err := l.svcCtx.XxxModel.ExistsByKey(l.ctx, req.Key)
	if err != nil {
		l.Logger.Error("create xxx stopped: existence check dependency error")
		return nil, types.ErrInternal // 预查失败停止，不能继续插入
	}
	if exists {
		return nil, types.ErrDuplicateKey
	}
	id, err := l.svcCtx.XxxModel.Add(l.ctx, &model.AddXxxData{
		Name: req.Name, Key: req.Key, Status: req.Status,
	})
	if err != nil {
		if model.IsDuplicateKey(err) { // errors.As -> *mysql.MySQLError, Number==1062
			return nil, types.ErrDuplicateKey // 预查后并发竞争仍由唯一索引裁决
		}
		l.Logger.Error("create xxx failed: insert dependency error")
		return nil, types.ErrInternal
	}
	if id <= 0 {
		l.Logger.Error("create xxx failed: invalid inserted id")
		return nil, types.ErrInternal
	}
	return &types.CreateXxxResponse{Id: id}, nil
}
```

若实际项目是 App，局部替换为 `AppModel.ExistsByKey(l.ctx, req.<实际字段>)`、`AppModel.Add(l.ctx, *AddAppData)`，所有占用记录与唯一索引口径一致；不要复用仅查开启状态的 `GetByKey` 预查，也不强制增加 Tag/Secret/Status 字段。

## 核心示例 2：REST → RPC + 场景缓存（订单独立契约）

本例仅用于已确认订单查询契约，独立于示例 1 的 `Key string/Id int64`：输入 `types.GetOrderRequest{ID string}`，响应 `types.GetOrderResponse{ID string, Status string}`。不据此修改既有 DTO 或将整数 Id 强转为订单 ID。缓存直接导入 [redis](redis.md) 的 `OrderDetailCache`：`Get(ctx,id) (OrderDetailDTO,bool,error)`、`Put(ctx,id,dto,ttl)`、`Invalidate(ctx,id)`，不定义平行 Load/Store/Evict 接口。缓存与回源、回填和响应转换使用同一非敏感 DTO。

下面是已生成 `GetOrderLogic` 的方法增量，Logger/ctx/svcCtx 与构造形状同示例 1；依赖 [svc](svc-context.md) 的 OrderCache/OrderSource/OrderCacheTTL。OrderSource.Fetch 由真实 Model/RPC 适配器实现并校验状态值域；RPC 错误用 `erroradapter.FromRPC`，Model 错误用 errors 模板分流，不猜 proto 方法。本例明确选择非安全数据缓存故障降级，不用于 JWT/凭证。

```go
package logic

import (
	"<module>/internal/erroradapter"
	"<module>/internal/types"
	projectredis "<module>/lib/redis"
)

func orderResponse(dto projectredis.OrderDetailDTO) *types.GetOrderResponse {
	return &types.GetOrderResponse{ID: dto.ID, Status: dto.Status}
}

func (l *GetOrderLogic) GetOrder(req *types.GetOrderRequest) (*types.GetOrderResponse, error) {
	if req == nil || req.ID == "" {
		return nil, types.ErrInvalidInput
	}
	if err := l.svcCtx.Validator.StructCtx(l.ctx, req); err != nil {
		return nil, types.ErrInvalidInput
	}
	if err := l.ctx.Err(); err != nil {
		return nil, erroradapter.ToREST(err)
	}
	dto, hit, err := l.svcCtx.OrderCache.Get(l.ctx, req.ID)
	if err != nil {
		l.Logger.Error("order_cache_read_failed: degrading_to_source")
	} else if hit && dto.ID == req.ID {
		return orderResponse(dto), nil
	} else if hit {
		// 防御适配器违约；redis 模板本身将 ID 不匹配作为 error 返回。
		l.Logger.Error("order_cache_invalid_dto: degrading_to_source")
		if err := l.svcCtx.OrderCache.Invalidate(l.ctx, req.ID); err != nil {
			l.Logger.Error("order_cache_invalidation_failed: compensation_required")
		}
	}
	if err := l.ctx.Err(); err != nil {
		return nil, erroradapter.ToREST(err)
	}
	dto, err = l.svcCtx.OrderSource.Fetch(l.ctx, req.ID)
	if err != nil {
		l.Logger.Error("order_source_failed: dependency_error")
		return nil, erroradapter.ToREST(err)
	}
	if dto.ID != req.ID {
		l.Logger.Error("order_source_failed: invalid_dto")
		return nil, types.ErrInternal
	}
	if err := l.svcCtx.OrderCache.Put(l.ctx, req.ID, dto, l.svcCtx.OrderCacheTTL); err != nil {
		l.Logger.Error("order_cache_write_failed: returning_source_result")
	}
	return orderResponse(dto), nil
}
```

请求 ctx 仅由当前 Logic 持有，缓存单例不保存 ctx；Get/Put/Invalidate 每次显式接收该请求 ctx。miss 为零 DTO/false/nil，不是故障；读故障回源，源故障返回固定错误，不返回缓存零值。回填故障记录脱敏类别但返回实际源结果。Status 值域在源适配器按业务契约验证，不擅自设枚举。业务写提交成功后在其已生成 Logic 中调用同一接口：

```go
// 仅在 Model/RPC 确认提交成功后；id 来自实际业务写结果。
if err := l.svcCtx.OrderCache.Invalidate(l.ctx, id); err != nil {
	l.Logger.Error("order_cache_invalidation_failed_after_commit: compensation_required")
	// 接项目已实现的持久补偿/告警链；不重做业务写，不报告回滚。
}
```

补偿需项目具体实现，此片段不是已执行补偿的证据。普通 cache-aside 并发陈旧回填、TTL/一致性诉求见 R11/R17，不宣称 Del 强一致。仅在实际选择场景时装配，不往用户契约新增订单字段。

## 核心示例 3：RPC 领域错误与传输边界

本机已读 `api-sdk@v1.4.54/common/xerr/errors.go`：`NewErrCodeMsg(errCode uint32, errMsg string) *lib.CodeError`。这是**领域错误，不是 gRPC status**。服务端需已注册将 SDK 错误映射成 status 的传输适配器；客户端适配层再转换为 REST 领域错误。具体注册/映射见 [errors](errors.md) 的 UnaryCodeError；没有注册和传输测试不能宣称 wire code 正确（R8）。若项目领域码不等于 grpc codes，使用项目固定码映射，不能机械替换已有编号。

下面使用 `uint32(codes.Xxx)` 只是数值映射明确的局部示例。**方法增量依赖片段**：已生成 `GetXxxRpcLogic`、`pb.GetXxxRequest{Key string}` 与 `pb.GetXxxResponse{Id int64}`；实际字段/类型以 proto 为准，不据此新建 message。输入/返回均有 nil 守卫；本例真实 `BIGINT UNSIGNED` 生成的 `row.Id` 为 `uint64`，已确认 proto 的 `Id` 仍为 `int64`。仅允许 `1..math.MaxInt64` 转换；0 或超上界返回固定 Internal，不修改 proto、不做未经校验的强转。其它实际 ID 类型按已确认值域/格式对账。

```go
package logic

import (
	"errors"
	"math"

	basemodel "github.com/your-org/go-libs/go-lib/model"
	"github.com/your-org/go-libs/api-sdk/common/xerr"
	"google.golang.org/grpc/codes"

	"<module>/pb"
)

func (l *GetXxxRpcLogic) GetXxx(in *pb.GetXxxRequest) (*pb.GetXxxResponse, error) {
	if in == nil || in.Key == "" {
		return nil, xerr.NewErrCodeMsg(uint32(codes.InvalidArgument), "invalid input")
	}
	row, err := l.svcCtx.XxxModel.GetByKey(l.ctx, in.Key)
	if err != nil {
		if errors.Is(err, basemodel.ErrNotFound) {
			return nil, xerr.NewErrCodeMsg(uint32(codes.NotFound), "not found")
		}
		l.Logger.Error("rpc get xxx failed: model dependency error")
		return nil, xerr.NewErrCodeMsg(uint32(codes.Internal), "internal error")
	}
	if row == nil || row.Id == 0 || row.Id > math.MaxInt64 {
		l.Logger.Error("rpc get xxx failed: invalid model response")
		return nil, xerr.NewErrCodeMsg(uint32(codes.Internal), "internal error")
	}
	// DTO/proto 已确认 int64；超范围拒绝，禁止 unchecked casting。
	return &pb.GetXxxResponse{Id: int64(row.Id)}, nil
}
```

## JWT / 限流 / 批量按需入口

JWT 签发/身份读取/会话核查只用 [jwt](jwt.md)（R18），本文件不重复实现或迁移存量 claim。限流装配查 [svc-context](svc-context.md)（R7），批量有界并发查 [testing](testing.md) 与 W8；窗口/速率/并发预算未知时先确认，不从请求 map 猜值或解引用 nil，不把模板预算当项目事实。

## 跨模板交接与验证边界

- testing：与示例 1 同一 Xxx/Key/Name/Status 契约；Mock 覆写 ExistsByKey(ctx,key)，预查错误后零 Add，重复占用与包装 MySQL 1062 均断言实际 CodeError.Code。
- svc：非泛型 ServiceContext；XxxModel/Validator 对齐示例 1，OrderCache/OrderSource/OrderCacheTTL 对齐示例 2；构造器与入口同时调整，不传裸 SDK Client。
- errors：types/errors.go 集中固定错误；newerrors.go 的 ToREST/FromRPC、Parse wrapper 与 JWT Reject 只做边界转换；RPC SDK 的 uint32 领域码经注册 UnaryCodeError 转换，不混 HTTP 编号。
- 完整 types/pb/Logic 骨架来自真实契约与 goctl；隔离 fixture 编译不能证明真实路由、RPC 注册、数据库或 Redis 原子性。按 R3/R5 报告实际验证，不连接业务环境。
