# 错误处理模板（REST 领域错误 / RPC 传输适配）

本文件提供 R8/R9/R13 的实现示例，不另立政策；规范见 [SKILL.md](../SKILL.md#工程规则)。先读取目标项目当前 spec、`go.mod`（含 replace）、实际选定依赖源码、响应处理器和拦截器，再按契约接入。示例不是生成器替代品，不改写已有业务。

## 1. 本地源码核验基线

以下是本次只读缓存核验结果，**不是目标项目的默认版本或已编译兼容组合**。已有项目使用实际锁定版本；缺源码/版本输入则阻断对应实现，不执行 `go get @latest`。

| 缓存版本与源码 | 核实的签名/行为 |
|---|---|
| `go-lib@v0.12.34/lib/error.go` | `NewCodeError(code int, msg string) error`；内部 `errors.Wrapf(err, "")`；`CodeError` 有 `Code int` / `Msg string` 字段；`Error() string`；`Data() *CodeError`，JSON 为 `code/msg` |
| `go-lib@v0.13.14/lib/error.go` | 构造签名与内部包装同上；字段为 `Code int` / `Message string` / `Internal string`；`Data() *CodeError` 只复制公开字段，JSON 为 `code/message`，不含 `Internal` |
| `api-sdk@v1.4.50/common/xerr/errors.go`（历史对照） | `NewErrCodeMsg(errCode uint32, errMsg string) *lib.CodeError`，直接构造 `Code/Msg`，不是原生 gRPC status |
| `api-sdk@v1.4.54/common/xerr/errors.go` | `NewErrCodeMsg(uint32,string) *lib.CodeError`，直接构造 `Code int/Message string`；可与 v0.13.14 错误结构对齐 |
| SDK v1.4.54 的 `go.mod` | go-lib v0.13.6、go-zero v1.10.2、grpc v1.82.1；实际 fixture 选定版本单独报告，不冒充项目锁定版本 |
| SDK v1.4.50 的 `go.mod` | 声明 go-lib v0.12.5、go-zero v1.10.0、grpc v1.79.3；这些声明不等于目标项目最终选定版本 |
| `go-zero@v1.10.0` 与 `v1.10.1/zrpc/server.go` | `func (rs *RpcServer) AddUnaryInterceptors(interceptors ...grpc.UnaryServerInterceptor)`，入口是 `*zrpc.RpcServer` |
| `go-zero@v1.10.1/rest/httpx/responses.go` | `SetErrorHandlerCtx(func(context.Context, error) (int, any))`；无自定义处理器时普通 Parse 错误走 400；注册后由处理器决定 |
| `go-zero@v1.10.1/rest/handler/authhandler.go` | JWT 拒绝默认 401，不经过普通 Logic 错误处理器；其错误日志会 dump 请求，需要单独核验日志安全 |

上述 `CodeError` **没有 `Code()` 方法**，断言和适配使用 `e.Code`（int）；不要凭预期写 `e.Code()` 或假定 uint32。若目标版本确有方法，按该版本重写并编译核验。SDK v1.4.50 使用 `Msg`，不能直接搭配已改为 `Message` 的 go-lib v0.13.14；先解决项目版本兼容证据，不盲目升级。`Data()` 也不保证永远返回 map 或相同 JSON 字段。

本次离线 fixture 使用真实缓存依赖：go-lib v0.13.14、SDK v1.4.54、go-zero v1.10.3、grpc v1.84.0、go-redis/v9 v9.23.0、validator/v10 v10.30.5、jwt/v4 v4.5.2。由 Go MVS 选定，不使用 replace/stub 替代依赖；这仅证明抽取示例组合，不是修改目标项目锁定版本。go-zero v1.10.3 的相关边界签名在验证中再次核实。

## 2. REST：独立适配器保留项目响应契约

`internal/types/errors.go` 集中定义固定公开错误；以下码段仅用于例子，不能覆盖项目明确的业务码、HTTP 状态或 payload 政策。

```go
package types

import "github.com/your-org/go-libs/go-lib/lib"

var (
	ErrInvalidInput = lib.NewCodeError(400, "invalid input")
	ErrUnauthorized = lib.NewCodeError(401, "unauthorized")
	ErrForbidden    = lib.NewCodeError(403, "forbidden")
	ErrNotFound     = lib.NewCodeError(404, "not found")
	ErrDuplicateKey = lib.NewCodeError(409, "duplicate key")
	ErrInternal     = lib.NewCodeError(500, "internal error")
	ErrUnavailable  = lib.NewCodeError(503, "temporarily unavailable")
	ErrDeadline     = lib.NewCodeError(504, "deadline exceeded")
	ErrCanceled     = lib.NewCodeError(499, "request canceled")
	ErrRateLimited  = lib.NewCodeError(429, "rate limited")
	ErrConflict     = lib.NewCodeError(409, "conflict")
	ErrPrecondition = lib.NewCodeError(412, "precondition failed")
)
```

适配器示例放应用手写的 `internal/erroradapter/newerrors.go`，将状态选择、公开 payload 适配与框架注册分开。它不决定项目协议：`publicBody` 按明确契约选用非 error 的显式 DTO（如固定 `message` 字段），未知错误兜底也必须使用项目既有公开格式。

```go
package erroradapter

import (
	"context"
	"errors"
	"net/http"

	"<module>/internal/types"
	"github.com/your-org/go-libs/go-lib/lib"
)

// RequestParseError 只标记 Parse 失败，不把 DB/业务错误误判为 400。
type RequestParseError struct{ Err error }

func (e *RequestParseError) Error() string { return "invalid request" }
func (e *RequestParseError) Unwrap() error { return e.Err }

func REST(
	publicStatus func(*lib.CodeError) int,
	publicBody func(*lib.CodeError) any,
	parseBody any,
	internalBody any,
) func(context.Context, error) (int, any) {
	return func(_ context.Context, err error) (int, any) {
		var parseErr *RequestParseError
		if errors.As(err, &parseErr) && parseErr != nil {
			return http.StatusBadRequest, parseBody
		}
		// 包括 JWT Reject 的原始场景错误；普通未知故障仍是 HTTP 500。
		publicErr := ToREST(err)
		if errors.Is(publicErr, types.ErrInternal) {
			return http.StatusInternalServerError, internalBody
		}
		return publicStatus(PublicCodeError(publicErr)), publicBody(PublicCodeError(publicErr))
	}
}
```

应用入口在 `server.Start()` 前注册。以下为**已确认存量业务错误 HTTP 200、body 使用已确认 code/message 格式**时的接入片段；项目显式政策优先。如果项目用按码映射状态或统一 envelope，应注入现有映射和 DTO，而不是复制此 200 分支。

```go
// main.go 中的接入片段；imports 按项目 module 添加 erroradapter/types/lib/httpx。
httpx.SetErrorHandlerCtx(erroradapter.REST(
	func(_ *lib.CodeError) int { return http.StatusOK }, // 仅该存量契约
	func(e *lib.CodeError) any { return erroradapter.PublicData(e) },
	erroradapter.PublicData(types.ErrInvalidInput),
	erroradapter.PublicData(types.ErrInternal),
))
// handler.RegisterHandlers(server, svcCtx)
// server.Start()
```

兜底与领域 payload 均使用下面的 PublicData 非 error DTO。实读 go-zero v1.10.3 的 doHandleError：body 若实现 error 则走 http.Error 纯文本；`Data()` 返回的 *CodeError 也实现 error，不能直接传它或构造器返回的包装 error 作为 JSON body。项目 envelope 则使用已有 DTO。本示例未知/内部故障仍固定 HTTP 500；已确认项目若要求内部业务错误也为 200，按原策略注入/调整并测试，不强改契约。`HTTP 200` 只描述其余公开领域错误，不代表每个错误请求都是 200：JWT middleware 可能先返回 401；Parse 默认 400，注册全局处理器后需保留明确的 Parse 分流。按 R2，在 goctl 生成的薄 Handler 中增量调整 **Parse 的错误分支**（其余 Parse→Logic→响应链不变）：

```go
// 片段：仅替换生成 Handler 的 Parse 失败分支，不在 Handler 写业务。
if err := httpx.Parse(r, &req); err != nil {
	httpx.ErrorCtx(r.Context(), w, &erroradapter.RequestParseError{Err: err})
	return
}
```

如果项目已有 parser 错误分类/处理器，复用现有方案。JWT 拒绝和 404/405 等直接写响应的路径需独立验证，不能宣称全局适配器覆盖全部框架错误。HTTP 状态、成功 envelope、错误字段和公开消息均对账接口文档。

### newerrors.go：场景错误在边界收口

以下完整块与上面的 REST/RequestParseError 同属 `package erroradapter`，可合入同一个手写 `newerrors.go`；它不是 go-lib/go-zero 的文件或新 API。`newerrors.go` 是本示例的项目适配文件名，不假定目标工程已有此文件或某个外部 issue 的实现。固定错误仍只在 R8 指定的 `internal/types/errors.go` 定义，不另建平行规范。下列码仅示例，项目既有编号/HTTP 策略不能偷偷替换。

```go
package erroradapter

import (
	"context"
	"errors"
	"net/http"

	"github.com/go-playground/validator/v10"
	"github.com/zeromicro/go-zero/rest/httpx"
	"github.com/your-org/go-libs/go-lib/lib"
	basemodel "github.com/your-org/go-libs/go-lib/model"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"

	"<module>/auth"
	"<module>/internal/types"
	projectredis "<module>/lib/redis"
	"<module>/model"
)

// 非 error DTO：httpx 会将 error 类型 body 当纯文本写出。
// 此字段名属于已确认 code/message 示例，存量 msg/envelope 用项目原 DTO。
type PublicErrorDTO struct {
	Code    int    `json:"code"`
	Message string `json:"message"`
}

func PublicCodeError(err error) *lib.CodeError {
	var e *lib.CodeError
	if !errors.As(err, &e) || e == nil {
		panic("missing fixed public CodeError")
	}
	return e.Data()
}
func PublicData(err error) PublicErrorDTO {
	e := PublicCodeError(err)
	return PublicErrorDTO{Code: e.Code, Message: e.Error()}
}

// 只对本项目审核过的固定错误开放；不把上游任意 CodeError 原文暴露。
func ToREST(err error) error {
	if err == nil {
		return nil
	}
	for _, fixed := range []error{
		types.ErrInvalidInput, types.ErrUnauthorized, types.ErrForbidden,
		types.ErrNotFound, types.ErrDuplicateKey, types.ErrInternal,
		types.ErrUnavailable, types.ErrDeadline, types.ErrCanceled,
		types.ErrRateLimited, types.ErrConflict, types.ErrPrecondition,
	} {
		if errors.Is(err, fixed) {
			return fixed
		}
	}
	var validation validator.ValidationErrors
	switch {
	case errors.Is(err, auth.ErrUnavailable):
		return types.ErrUnavailable // 白名单/账号故障 fail-closed，不冒充 401 或 miss
	case errors.Is(err, auth.ErrUnauthenticated):
		return types.ErrUnauthorized
	case errors.Is(err, context.DeadlineExceeded):
		return types.ErrDeadline
	case errors.Is(err, context.Canceled):
		return types.ErrCanceled
	case errors.As(err, &validation), errors.Is(err, model.ErrInvalidModelInput):
		return types.ErrInvalidInput
	case errors.Is(err, basemodel.ErrNotFound):
		return types.ErrNotFound
	case model.IsDuplicateKey(err):
		return types.ErrDuplicateKey
	default:
		// Redis ErrInput 可能是损坏缓存/预算配置，不归咎请求；未分类 Model 故障同样兜底。
		return types.ErrInternal
	}
}

// 场景参数/数据缓存故障不透传；允许降级的订单读/回填在 Logic 消费错误。
func CacheFailure(err error) error {
	if err == nil {
		return nil
	}
	if errors.Is(err, projectredis.ErrInput) {
		return types.ErrInternal
	}
	if errors.Is(err, context.Canceled) || errors.Is(err, context.DeadlineExceeded) {
		return ToREST(err)
	}
	return types.ErrUnavailable // 仅用于项目选择不降级的场景；JWT 经 auth.ErrUnavailable
}

// 只在收到真实 RPC 传输错误时使用，不把 SDK CodeError 当 status。
func FromRPC(err error) error {
	if err == nil {
		return nil
	}
	if errors.Is(err, context.Canceled) || errors.Is(err, context.DeadlineExceeded) {
		return ToREST(err)
	}
	st, ok := status.FromError(err)
	if !ok {
		return types.ErrInternal
	}
	switch st.Code() {
	case codes.InvalidArgument:
		return types.ErrInvalidInput
	case codes.Unauthenticated:
		return types.ErrUnauthorized
	case codes.PermissionDenied:
		return types.ErrForbidden
	case codes.NotFound:
		return types.ErrNotFound
	case codes.AlreadyExists:
		return types.ErrDuplicateKey
	case codes.ResourceExhausted:
		return types.ErrRateLimited
	case codes.FailedPrecondition:
		return types.ErrPrecondition
	case codes.Aborted:
		return types.ErrConflict
	case codes.DeadlineExceeded:
		return types.ErrDeadline
	case codes.Canceled:
		return types.ErrCanceled
	case codes.Unavailable:
		return types.ErrUnavailable
	default:
		return types.ErrInternal
	}
}

func RejectAuth(w http.ResponseWriter, r *http.Request, err error) {
	httpx.ErrorCtx(r.Context(), w, ToREST(err))
}
```

Validator 的 `InvalidValidationError` 是配置/编程错误，兜底 Internal，不当作用户参数错误。`auth.ErrConfig` 是启动错误，不向用户当成 401。Model 唯一键预查用 `ExistsByKey(ctx,key) (bool,error)`，范围与实际唯一索引一致（示例包含禁用、软删除占用），不能用过滤软删除的 GetByKey：false/nil 才允许 Add，true 返回 DuplicateKey，预查故障停止；Add 的包装 MySQL 1062 仍映射 DuplicateKey。完整实际方法见 [handler](handler.md)，不再复制 GetByKey 预查逻辑。

JWT Issue/Logout 返回错误时，REST 薄边界调用 `ToREST(err)`；Middleware 使用 `authSvc.Middleware(erroradapter.RejectAuth)`。白名单写/校验/撤销失败不返回 Token/成功。RPC 使用下面 `ToRPC`（SDK 领域错误），最终经 UnaryCodeError 转成 status；JWT/Model 原始错误不直接穿过协议边界。REST handler 的 Parse 必须包 RequestParseError；全局 REST 适配器不覆盖原生 JWT 401、404/405。

内部可 `fmt.Errorf("app lookup: %w", err)` 保留链；`%w` 不会自动采集堆栈，go-lib 构造器的内部包装也不应丢弃。标准 `errors.As` 能沿 Unwrap 链找到 `*lib.CodeError`。只有经过审核的公开领域消息能创建 CodeError，禁止 `lib.NewCodeError(500, err.Error())`。内部原因使用项目上下文日志及安全原因分类/必要标识；不要 `fmt.Print`、输出完整请求、Token、DSN 或未经脱敏的依赖错误。

## 3. RPC：SDK 领域错误与传输 status 分开

Logic 参数错误返回示例（SDK v1.4.54）：

```go
return nil, xerr.NewErrCodeMsg(uint32(codes.InvalidArgument), "app_key is required")
```

`codes.Code` 必须显式转为 uint32。直接调用 Logic 的测试断言 `errors.As` 与 `e.Code`；只有经过服务端传输适配，客户端才应断言 gRPC status。

以下 `internal/erroradapter/rpc.go` 示例只转公开 CodeError。原生 status 保持原错误；普通内部错误、未知/业务大码及作为错误返回的 0 均兜底 Internal，不向客户端泄露内部消息。合法 gRPC 数值为 0–16，但 0 表示成功，不能把非 nil 错误转换成 OK。此例仅公开非 Internal 的合法领域码消息，前提是 Logic 已遵守公开消息创建边界。

```go
package erroradapter

import (
	"context"
	"errors"

	"github.com/zeromicro/go-zero/core/logx"
	"github.com/your-org/go-libs/go-lib/lib"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
)

func UnaryCodeError() grpc.UnaryServerInterceptor {
	return func(ctx context.Context, req any, info *grpc.UnaryServerInfo,
		handler grpc.UnaryHandler) (any, error) {
		resp, err := handler(ctx, req)
		if err == nil {
			return resp, nil
		}
		// 识别原生 status 类型（包括包装链），不解析普通领域错误为 status。
		var native interface{ GRPCStatus() *status.Status }
		if errors.As(err, &native) && native.GRPCStatus() != nil {
			return nil, err // 已有原生 status 自身也必须只含公开消息
		}
		var e *lib.CodeError
		if errors.As(err, &e) && e != nil && e.Code > 0 && e.Code <= 16 {
			code := codes.Code(e.Code)
			if code != codes.Internal {
				return nil, status.Error(code, e.Error()) // 不用包装层 err.Error()
			}
		}
		logx.WithContext(ctx).Error("rpc_error_adapter: internal_or_unsupported_error")
		return nil, status.Error(codes.Internal, "internal error")
	}
}
```

SDK 也能携带 1001 等业务码，但它们不能直接 cast 成 gRPC code；如需保留业务码，通过已确认的显式映射/status details 契约实现并测试，否则本例返回 Internal。不把 400/401/500 这些 HTTP 数值当作 gRPC 数值。

### 应用入口注册位置

放在 goctl 生成的应用启动入口的增量接入点，不在 ServiceContext 或每次 Logic 调用中注册；不要把 `*grpc.Server` 和 `*zrpc.RpcServer` 的方法混用。

```go
// 入口片段：c 与 svcCtx 由现有配置和装配提供，pb/server 为生成包。
zrpcServer := zrpc.MustNewServer(c.RpcServerConf, func(grpcServer *grpc.Server) {
	pb.RegisterAppServer(grpcServer, server.NewAppServer(svcCtx))
})
defer zrpcServer.Stop()
zrpcServer.AddUnaryInterceptors(erroradapter.UnaryCodeError())
zrpcServer.Start()
```

按实际生成的 Config 字段替换 `c.RpcServerConf`。已有 SDK/项目传输拦截器优先复用，核对顺序与重复转换；本例只覆盖 unary，stream 需独立设计。不声称 AddUnaryInterceptors 的存在就证明真实服务链已验证。

### RPC 场景错误 → SDK 领域码

下列块与 newerrors.go 同包。按示例固定领域码显式映射，禁止把 HTTP 的 400/503 强转为 gRPC code；存量业务编号不同则接项目已确认映射。

```go
package erroradapter

import (
	"errors"

	"<module>/internal/types"
	"github.com/your-org/go-libs/api-sdk/common/xerr"
	"google.golang.org/grpc/codes"
)

func ToRPC(err error) error {
	if err == nil {
		return nil
	}
	public := ToREST(err)
	mappings := []struct {
		err  error
		code codes.Code
	}{
		{types.ErrInvalidInput, codes.InvalidArgument},
		{types.ErrUnauthorized, codes.Unauthenticated},
		{types.ErrForbidden, codes.PermissionDenied},
		{types.ErrNotFound, codes.NotFound},
		{types.ErrDuplicateKey, codes.AlreadyExists},
		{types.ErrRateLimited, codes.ResourceExhausted},
		{types.ErrPrecondition, codes.FailedPrecondition},
		{types.ErrConflict, codes.Aborted},
		{types.ErrDeadline, codes.DeadlineExceeded},
		{types.ErrCanceled, codes.Canceled},
		{types.ErrUnavailable, codes.Unavailable},
	}
	for _, m := range mappings {
		if errors.Is(public, m.err) {
			return xerr.NewErrCodeMsg(uint32(m.code), m.err.Error())
		}
	}
	return xerr.NewErrCodeMsg(uint32(codes.Internal), "internal error")
}
```

收到 RPC 错误的源适配器返回 `FromRPC(err)`，检查响应非 nil 与真实字段值域后才构造 OrderDetailDTO。任何上游原文都不进入 REST 响应。直接 SDK 错误、错误中的 OK、未知业务大码返回 Internal；RPC Logic 直接测试 CodeError.Code，客户端只有真实传输后测试 status.Code。

常用映射：参数 InvalidArgument(3)、未认证 Unauthenticated(16)、无权限 PermissionDenied(7)、未找到 NotFound(5)、唯一键 AlreadyExists(6)、限流 ResourceExhausted(8)、前置条件 FailedPrecondition(9)、并发冲突 Aborted(10)、超时 DeadlineExceeded(4)、依赖不可用 Unavailable(14)、内部 Internal(13)。领域码与传输码的验证见 [testing.md](testing.md)，不要以错误字符串或框架自动序列化的假设代替断言。
