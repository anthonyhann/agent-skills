# 测试模板（有效断言、依赖隔离与协议分层）

本文件只提供示例，规则与覆盖率目标引用 [SKILL.md](../SKILL.md#工程规则)，不维护政策副本。先读当前 spec、Logic、ServiceContext、Model 接口与锁定依赖源码；[errors.md](errors.md#1-本地源码核验基线) 给出本次缓存签名证据，不代表项目版本已兼容。

**示例状态**：下列含 `<module>`、App/请求类型的代码是项目接入片段，需按项目注入 Mock、替换类型与字段并编译运行；没有声称可直接复制为完整 passing 工程。测试不代替 goctl 生成业务骨架。正常路径也必须准备全部必需依赖，禁止仅提供一个空 ServiceContext。

## 1. 测试层次与证据

| 层次 | 验证内容 | 不证明什么 |
|---|---|---|
| Logic 单元测试 | 校验、编排、ctx 传播、依赖失败、公开领域码与响应字段 | 不证明路由注册、JWT middleware 或 RPC 传输 |
| Handler 组件测试 | 直接调用 Handler 的 Parse→Logic→响应、状态与 payload | 不是路由集成/e2e；不执行注册路由附加的 middleware |
| HTTP 路由集成 | 经真实注册的 rest server 发 net/http 请求，包含 JWT、方法/路径、middleware | 不等于生产环境验证 |
| RPC 适配器边界测试 | 直接调用 unary interceptor，领域错误转换为 status | 不证明生成 RPC 注册或真实网络链 |
| RPC 传输集成 | bufconn/隔离监听器 + 生成 client/server + 实际拦截器链 | 不替代 Logic 领域测试 |
| Model/Redis 包装器测试 | 真实被测方法的查询、事务/TTL/原子性/错误分流 | Mock 返回成功不证明 SQL 或 Redis 协议正确 |

每个子测试独立准备依赖。不用日志、空字符串 Contains、Sleep 或执行顺序作断言。代码示例使用标准库 `testing/errors`，不引入新的 testify/sqlmock/miniredis 依赖；项目已经锁定这些库时可复用。

## 2. REST Logic：表驱动 + 编译期 Mock 检查

本例与 handler 示例 1 的 `Xxx/Key/Name/Status` **同一局部契约**，不是偷偷将项目 AppKey 改名。若项目实际为 App/其它字段，Model、svc、Logic 与 fixture 成套替换并对账。Mock 显式覆写 `GetByKey(ctx,key)`、`ExistsByKey(ctx,key) (bool,error)`、`Add(ctx,*AddXxxData)`；嵌入 nil 大接口仅补齐未调用方法，所有会调用的方法都有 guard 与计数，不依赖 nil 嵌入的默认转发。

以下完整测试文件放 `package logic`，直接调用 handler 中的 CreateXxx 实际方法（骨架与类型由项目生成，测试不手造生产实现）：

```go
package logic

import (
	"context"
	"errors"
	"fmt"
	"strings"
	"testing"

	"<module>/internal/svc"
	"<module>/internal/types"
	"<module>/model"
	"github.com/go-playground/validator/v10"
	"github.com/go-sql-driver/mysql"
	"github.com/your-org/go-libs/go-lib/lib"
)

type mockXxxModel struct {
	model.XxxModel
	getByKeyFn    func(context.Context, string) (*model.Xxx, error)
	existsByKeyFn func(context.Context, string) (bool, error)
	addFn         func(context.Context, *model.AddXxxData) (int64, error)
}

var _ model.XxxModel = (*mockXxxModel)(nil)

func (m *mockXxxModel) GetByKey(ctx context.Context, key string) (*model.Xxx, error) {
	if m.getByKeyFn == nil {
		panic("unexpected GetByKey")
	}
	return m.getByKeyFn(ctx, key)
}
func (m *mockXxxModel) ExistsByKey(ctx context.Context, key string) (bool, error) {
	if m.existsByKeyFn == nil {
		panic("unexpected ExistsByKey")
	}
	return m.existsByKeyFn(ctx, key)
}
func (m *mockXxxModel) Add(ctx context.Context, data *model.AddXxxData) (int64, error) {
	if m.addFn == nil {
		panic("unexpected Add")
	}
	return m.addFn(ctx, data)
}
func requireCodeError(t *testing.T, err error, want int) {
	t.Helper()
	var e *lib.CodeError
	if err == nil || !errors.As(err, &e) || e == nil {
		t.Fatal("expected CodeError")
	}
	if e.Code != want {
		t.Fatalf("code=%d, want=%d", e.Code, want)
	}
}

func TestCreateXxxLogic_CreateXxx(t *testing.T) {
	failure := errors.New("synthetic-private-marker")
	duplicate := fmt.Errorf("wrapped insert: %w", &mysql.MySQLError{Number: 1062, Message: "private"})
	cases := []struct {
		name                 string
		req                  *types.CreateXxxRequest
		exists               bool
		existsErr            error
		id                   int64
		addErr               error
		wantCode             int
		wantExists, wantAdds int
	}{
		{"success", &types.CreateXxxRequest{Key: "new", Name: "test", Status: 1}, false, nil, 42, nil, 0, 1, 1},
		{"nil", nil, false, nil, 0, nil, 400, 0, 0},
		{"empty key", &types.CreateXxxRequest{Name: "test", Status: 1}, false, nil, 0, nil, 400, 0, 0},
		{"invalid status", &types.CreateXxxRequest{Key: "new", Name: "test", Status: 2}, false, nil, 0, nil, 400, 0, 0},
		{"occupied disabled key", &types.CreateXxxRequest{Key: "disabled", Name: "test", Status: 1}, true, nil, 0, nil, 409, 1, 0},
		{"occupied soft-deleted key", &types.CreateXxxRequest{Key: "deleted", Name: "test", Status: 1}, true, nil, 0, nil, 409, 1, 0},
		{"existence failure", &types.CreateXxxRequest{Key: "new", Name: "test", Status: 1}, false, failure, 0, nil, 500, 1, 0},
		{"duplicate race", &types.CreateXxxRequest{Key: "new", Name: "test", Status: 1}, false, nil, 0, duplicate, 409, 1, 1},
		{"insert failure", &types.CreateXxxRequest{Key: "new", Name: "test", Status: 1}, false, nil, 0, failure, 500, 1, 1},
		{"invalid id", &types.CreateXxxRequest{Key: "new", Name: "test", Status: 1}, false, nil, 0, nil, 500, 1, 1},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			existsCalls, adds := 0, 0
			m := &mockXxxModel{
				existsByKeyFn: func(gotCtx context.Context, key string) (bool, error) {
					existsCalls++
					if existsCalls > tc.wantExists {
						t.Fatal("unexpected existence call")
					}
					if gotCtx != ctx || tc.req == nil || key != tc.req.Key {
						t.Fatal("existence ctx/key mismatch")
					}
					return tc.exists, tc.existsErr
				},
				addFn: func(gotCtx context.Context, data *model.AddXxxData) (int64, error) {
					adds++
					if existsCalls != 1 || tc.existsErr != nil || tc.exists || adds > tc.wantAdds {
						t.Fatal("insert after failed/occupied/omitted check or unexpected insert")
					}
					if gotCtx != ctx || data == nil || tc.req == nil {
						t.Fatal("insert ctx/data mismatch")
					}
					if data.Key != tc.req.Key || data.Name != tc.req.Name || data.Status != tc.req.Status || data.IsDeleted != 0 || data.Utime != 0 {
						t.Fatal("insert fields mismatch")
					}
					return tc.id, tc.addErr
				},
			}
			sc := &svc.ServiceContext{Validator: validator.New(), XxxModel: m}
			resp, err := NewCreateXxxLogic(ctx, sc).CreateXxx(tc.req)
			if existsCalls != tc.wantExists || adds != tc.wantAdds {
				t.Fatalf("calls exists/add=%d/%d", existsCalls, adds)
			}
			if tc.wantCode != 0 {
				requireCodeError(t, err, tc.wantCode)
				if resp != nil {
					t.Fatal("error returned response")
				}
				if strings.Contains(err.Error(), failure.Error()) || strings.Contains(err.Error(), "private") {
					t.Fatal("private cause escaped")
				}
				return
			}
			if err != nil || resp == nil || resp.Id != 42 {
				t.Fatal("unexpected create result")
			}
		})
	}
}
```

停用/软删除占用 fixture 验证 Logic 尊重 Exists 结果；真实查询包含停用/删除记录必须另在 Model SQL 测试验证。`false,nil` 是成功预查，不是 ErrNotFound；bool 不存在“nil 结果”用例。Model Get nil/ID 无效仍在查询测试覆盖。真实必填字段/validate tags 与固定码以项目为准，正常 fixture 必须完整。

### CodeError 包装链与 REST 适配器测试

在 `erroradapter` 同包测试中直接调用 `REST` 返回函数，不修改进程全局处理器。表至少包含：`lib.NewCodeError` 原始返回、再 `%w` 包装两层、Parse wrapper、普通内部错误、不同项目 HTTP 策略。用 `errors.As` 断言包装链中的数值码，并同时验证 HTTP 状态、JSON 字段名/类型和值；marshal/unmarshal 错误必须检查。`Data()` 的公开格式按锁定源码；经 httpx 写出时使用非 error DTO，检查 Content-Type 与 JSON，不能只 marshal Data() 假装覆盖 HTTP。

## 3. RPC Logic 领域测试与适配器测试分开

RPC Logic 测试片段（`package logic`，**需按 RPC 项目注入本包 Mock**；不能引用另一 REST module 的非导出 helper）：

```go
// 参数失败例：配置 Mock 为 unexpected-call guards，验证不访问依赖。
resp, err := NewGetAppInfoLogic(ctx, svcCtx).GetAppInfo(&api.GetInfoByKeyReq{AppKey: ""})
var e *lib.CodeError
if err == nil || !errors.As(err, &e) || e == nil {
	t.Fatal("expected SDK CodeError, not native gRPC status")
}
if e.Code != int(codes.InvalidArgument) {
	t.Fatalf("domain code=%d", e.Code)
}
if resp != nil {
	t.Fatal("error returned response")
}
```

RPC 表还应有正常查询（完整 Mock、字段断言）、不存在 NotFound、依赖失败 Internal、ctx 取消/超时。这里不调用 `status.FromError` 来判定 SDK 领域错误。

以下测试与 [errors.md](errors.md#3-rpcsdk-领域错误与传输-status-分开) 的 `UnaryCodeError` 同属 `package erroradapter`。它直接调用实际适配器和 UnaryHandler，验证转换边界，**不是传输集成测试**。SDK 与 go-lib 的兼容版本须先确认。

```go
package erroradapter

import (
	"context"
	"errors"
	"fmt"
	"testing"

	"github.com/your-org/go-libs/api-sdk/common/xerr"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
)

func TestUnaryCodeError(t *testing.T) {
	native := status.Error(codes.Unavailable, "temporarily unavailable")
	cases := []struct {
		name    string
		input   error
		want    codes.Code
		message string
	}{
		{"wrapped", fmt.Errorf("outer: %w", xerr.NewErrCodeMsg(uint32(codes.NotFound), "app not found")), codes.NotFound, "app not found"},
		{"native", native, codes.Unavailable, "temporarily unavailable"},
		{"private", errors.New("synthetic-private-marker"), codes.Internal, "internal error"},
		{"internal", xerr.NewErrCodeMsg(uint32(codes.Internal), "synthetic-private-marker"), codes.Internal, "internal error"},
		{"business", xerr.NewErrCodeMsg(1001, "business detail"), codes.Internal, "internal error"},
		{"zero-as-error", xerr.NewErrCodeMsg(0, "not success"), codes.Internal, "internal error"},
		{"success", nil, codes.OK, ""},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			calls := 0
			resp, err := UnaryCodeError()(context.Background(), nil,
				&grpc.UnaryServerInfo{FullMethod: "/test.App/Get"},
				func(context.Context, any) (any, error) { calls++; return "ok", tc.input })
			if calls != 1 {
				t.Fatalf("handler calls=%d", calls)
			}
			if tc.input == nil {
				if err != nil || resp != "ok" {
					t.Fatal("success changed")
				}
				return
			}
			if err == nil || resp != nil {
				t.Fatal("error became success")
			}
			st, ok := status.FromError(err)
			if !ok || st.Code() != tc.want || st.Message() != tc.message {
				t.Fatal("status mismatch")
			}
			if tc.input == native && err != native {
				t.Fatal("native status replaced")
			}
		})
	}
}
```

另扩展所有选用 gRPC 数值码（含上界 16 与越界 17）、普通 `%w` 内部链、原生 status 包装链。原生 status 的上游公开消息边界也要审查。

**独立 transport fixture**：隔离的 `interop_test.go` 中以 `bufconn` + `grpc.NewServer(grpc.UnaryInterceptor(UnaryCodeError()))` 注册项目生成 server，生成 client 发实际请求，断言 `status.Code(err)` 和公开消息。fixture 使用真正 RPC 注册方法，不使用直接 Logic 调用来冒充；它证明 gRPC 转换，不证明 zrpc 装配。再通过实际应用 zrpc 启动测试核对 `AddUnaryInterceptors`、顺序、auth/timeout、生成注册与重试行为。不靠睡眠等服务启动：用 readiness channel/带 deadline 的连接，并在 cleanup 停服/关闭 listener/conn。未搭建或未运行分别报告 SKIP/BLOCKED，而非“RPC 集成通过”。

## 4. Handler 组件测试：本包 fixture 与真实响应

以下完整组件测试放 `package handler`，fixture 使用同一 Xxx 契约，覆写创建实际调用的 ExistsByKey/Add，并断言计数、ctx、字段。GetByKey 显式 unexpected-call guard，若创建错误地调用它会立即失败，而非依靠 nil 嵌入触发 panic；不连接真实 svc 构造器。

```go
package handler

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"<module>/internal/svc"
	"<module>/internal/types"
	"<module>/model"
	"github.com/go-playground/validator/v10"
)

type handlerXxxModel struct {
	model.XxxModel
	t                 *testing.T
	ctx               context.Context
	existsCalls, adds int
}

var _ model.XxxModel = (*handlerXxxModel)(nil)

func (m *handlerXxxModel) GetByKey(context.Context, string) (*model.Xxx, error) {
	m.t.Fatal("unexpected GetByKey in create")
	return nil, nil
}
func (m *handlerXxxModel) ExistsByKey(ctx context.Context, key string) (bool, error) {
	m.existsCalls++
	if m.existsCalls != 1 || ctx != m.ctx || key != "new" {
		m.t.Fatal("existence ctx/key mismatch")
	}
	return false, nil
}
func (m *handlerXxxModel) Add(ctx context.Context, data *model.AddXxxData) (int64, error) {
	m.adds++
	if m.existsCalls != 1 || m.adds != 1 || ctx != m.ctx || data == nil || data.Key != "new" || data.Name != "test" || data.Status != 1 {
		m.t.Fatal("insert fixture mismatch")
	}
	return 42, nil
}
func TestCreateXxxHandler_Component(t *testing.T) {
	// 仅适用于真实契约 Key/Name/Status 与对应 json tag 匹配的请求。
	r := httptest.NewRequest(http.MethodPost, "/v1/xxx", strings.NewReader(`{"key":"new","name":"test","status":1}`))
	r.Header.Set("Content-Type", "application/json")
	m := &handlerXxxModel{t: t, ctx: r.Context()}
	sc := &svc.ServiceContext{Validator: validator.New(), XxxModel: m}
	w := httptest.NewRecorder()
	CreateXxxHandler(sc)(w, r)
	if w.Code != http.StatusOK {
		t.Fatalf("status=%d", w.Code)
	}
	var resp types.CreateXxxResponse // 有成功 envelope 时用实际 DTO
	if err := json.Unmarshal(w.Body.Bytes(), &resp); err != nil {
		t.Fatal("invalid response JSON")
	}
	if resp.Id != 42 || m.existsCalls != 1 || m.adds != 1 {
		t.Fatal("response/call mismatch")
	}
}
```

错误用例也要调用实际 Handler：损坏 JSON、缺必填/金额边界、Model 故障、包装 CodeError，**同时**断言状态 + 业务码 + 公开字段（不是把所有 200 都当成功）。全局 `httpx.SetErrorHandlerCtx` 只在测试包的受控初始化中注册项目适配器，不在并行子测试中改全局状态；需要隔离策略时独立测试进程，不遗留状态影响其它测试。

### 真实路由集成（单独搭建，不宣称上例完成）

核验基线 go-zero v1.10.1 的 `Server.Routes()` 存在，但只返回注册定义；`build/serve` 是非导出方法，不能从应用包调用。不要把 Routes 中的 Handler 重绑到 httptest router 后宣称包含完整 JWT/middleware。

使用项目现有受控启动 fixture，在隔离地址启动 `rest.NewServer` → 生成的 `handler.RegisterHandlers` → 实际 middleware/错误注册 → 服务就绪 → `net/http.Client` 请求真实 URL，关闭 body 并 cleanup 服务。没有安全启动/停止 harness 时，明确路由集成未执行，不猜不存在的 `Server.ServeHTTP` API。验证真实方法/路径、404/405、公开登录与保护分组、无凭证/无效签名/过期 JWT 默认 401、Parse 400 或项目明确覆盖、业务码状态策略。框架鉴权请求日志可能 dump Token/body，必须捕获并确认安全处理；不因使用测试凭证就忽略生产泄漏风险。

## 5. Model 测试：Mock SQL 与测试 DB 不能混称

- **已有 sqlmock**：只在项目已锁定依赖时使用；先核对该版本 sqlmock 与 `sqlx` 的 `*sql.DB` 绑定入口、go-lib 构造及 cache 行为，再注入。Expectation 验证 SQL、参数、事务顺序、RowsAffected 和错误；最终 `ExpectationsWereMet`。不猜 `sqlx.NewMock`，不未经确认添加依赖。
- **真实测试 DB**：`sqlx.NewMysql` 是真实客户端，不是 Mock。仅显式授权的隔离数据库，DSN 从用户指定的测试环境变量（如 `MODEL_TEST_DSN`）读取，空值 SKIP；运行前确认网络访问、认证和数据准备/清理范围。不得发现或读取生产凭据、不打印 DSN、不用 `test_dsn` 假字符串宣称成功。
- Mock 只验证编排；查询和缓存行为还需被测 Model 的真实 SQL/隔离环境证据。写入测试由项目测试流程明确授权，不对生产执行。

| Model 场景 | 有效断言 |
|---|---|
| ctx 取消/超时、查询/写入故障 | ctx 真正到达数据库操作；错误不被吞，调用不继续 |
| 软删除 | 单条/列表/count 一致排除删除记录，删除是逻辑更新 |
| 分页与 count | 零/负/极大页边界，排序稳定、结果数与过滤条件一致 |
| 唯一键竞争 | 预查不存在后 Insert duplicate，真实驱动类型映射正确且无二次写 |
| 事务 | 成功提交、任一步失败回滚、无部分余额/订单变化 |
| 条件更新/扣减零行 | RowsAffected=0 不是成功；LastInsertId/RowsAffected 的错误也断言 |
| 字段契约 diff | 新增 Source 等字段的实际名称/type/tag/presence 与 spec/entity/DB/响应逐字段对账；缺 Source 必须失败，非仅编译通过 |
| 缓存失效 | 修改后主键/唯一键/列表路径不返回旧值，故障策略与契约一致 |

## 6. Redis/JWT：测试真实场景方法，不用假客户端 API

不猜 `go-lib/redis.NewClient` 的 Config/返回签名，也不直接把 miniredis 当业务包装器。若项目已有 miniredis，核对版本和客户端构造后在包装器测试接入；否则复用已有窄 backend interface 并注入 fake。没有 seam 时先报告阻断，不写只测试 fake 自己的“通过案例”。

下面仅展示**局部 backend fixture 形状**，不是 go-lib 客户端签名或完整 Redis 模拟器；按项目真实接口改名/签名后注入被测包装器。三个函数都由用例显式配置，遗漏调用 panic，返回值区分未命中与故障。fake 的原子结果可验证调用选择，不能证明远端 GETDEL/脚本原子性。

```go
// 测试包片段；imports 为 context/time。仅适用于项目已有相同窄接口。
type redisBackendFake struct {
	setFn    func(context.Context, string, []byte, time.Duration) error
	getFn    func(context.Context, string) ([]byte, bool, error)
	getDelFn func(context.Context, string) ([]byte, bool, error)
}

func (f *redisBackendFake) Set(ctx context.Context, key string, value []byte, ttl time.Duration) error {
	if f.setFn == nil {
		panic("unexpected Set")
	}
	return f.setFn(ctx, key, value, ttl)
}
func (f *redisBackendFake) Get(ctx context.Context, key string) ([]byte, bool, error) {
	if f.getFn == nil {
		panic("unexpected Get")
	}
	return f.getFn(ctx, key)
}
func (f *redisBackendFake) GetDel(ctx context.Context, key string) ([]byte, bool, error) {
	if f.getDelFn == nil {
		panic("unexpected GetDel")
	}
	return f.getDelFn(ctx, key)
}
```

必须调用**项目真实包装器/JWT 场景服务**，下表是待实现的测试场景，不是完成证明。不得用占位空测试/硬编码期望通过替代实现。

| 场景 | setup 与断言 |
|---|---|
| key/value 字节边界 | policy 读取上限，测 limit−1/limit/limit+1 及多字节字符；完整 key 长度包含前缀；超限显式错误且 backend 零调用、不截断 |
| TTL/过期 | Set 捕获实际 TTL；注入时钟推进到过期边界，不 Sleep；安全凭证无永久有效路径 |
| 未命中/故障 | Get 分别返回 found=false 与 error，场景行为不同；数据缓存按已确认降级，安全凭证 fail-closed |
| 一次性消费 | 实际包装器选择 GetDel/原子脚本而非 Get+Del；隔离 Redis 并发两次仅一次成功；失败不放行 |
| 请求 ctx | 同一客户端不同请求传各自 ctx，取消及时传播，不复用陈旧 ctx |
| 锁所有权 | 错误 owner 不释放、新 owner 不被旧请求删，释放失败被报告；真实原子脚本单独验证 |
| 登录 | 密码成功/失败、账号冻结/删除、参数错误与依赖故障；Mock 密钥/账号仅测试数据，不打印密码/Token |
| JWT 白名单写失败 | Put/Set 报错，登录不返回可用 Token/成功响应；不能只断言有日志 |
| JWT 校验 | 同一请求凭证验签与白名单核查；account_id 非字符串/空/非正整数/溢出、角色不匹配、唯一 jti、exp/TTL 到期 |
| JWT 上下文 | 缺失/陈旧身份不放行；核对框架是否注入 jti（基线默认忽略标准 claim），场景从已验凭证安全取值，不假定 ctx 自带 |
| 撤销失败与并发登录 | 撤销 error 不报登出成功；旧登出原子比较后不删除新会话，读/写/删角色 key 一致 |
| 支付/限流 | 金额单位/边界、幂等重复、唯一键竞争、事务零行/回滚；配额边界、依赖故障策略、取消与有界并发 |

[JWT](jwt.md) / [Redis](redis.md) 其它示例若与当前 SKILL 的 ctx/fail-closed/撤销要求冲突，以当前规则及项目契约为准，本模板不将那些片段的成功返回当成测试预期，也不擅自修改其它文件。

### 订单 cache-aside 的实际 Logic 测试

下列完整测试与 handler 的 GetOrder 方法同包，直接复用 redis.OrderDetailCache/DTO，不测试另造 fake 实现的缓存业务。Get/Put/Invalidate 与 Source 调用均检查 ctx/id/DTO/TTL，未期望调用会在次数断言失败。命中和源返回的 Status 分别设不同值，以检测误用缓存零值或读写 DTO 不对齐。

```go
package logic

import (
	"context"
	"errors"
	"testing"
	"time"

	"<module>/internal/svc"
	"<module>/internal/types"
	projectredis "<module>/lib/redis"
	"github.com/go-playground/validator/v10"
)

type orderCacheMock struct {
	get        func(context.Context, string) (projectredis.OrderDetailDTO, bool, error)
	put        func(context.Context, string, projectredis.OrderDetailDTO, time.Duration) error
	invalidate func(context.Context, string) error
}

var _ projectredis.OrderDetailCache = (*orderCacheMock)(nil)

func (m *orderCacheMock) Get(ctx context.Context, id string) (projectredis.OrderDetailDTO, bool, error) {
	return m.get(ctx, id)
}
func (m *orderCacheMock) Put(ctx context.Context, id string, dto projectredis.OrderDetailDTO, ttl time.Duration) error {
	return m.put(ctx, id, dto, ttl)
}
func (m *orderCacheMock) Invalidate(ctx context.Context, id string) error {
	return m.invalidate(ctx, id)
}

type orderSourceMock func(context.Context, string) (projectredis.OrderDetailDTO, error)

func (f orderSourceMock) Fetch(ctx context.Context, id string) (projectredis.OrderDetailDTO, error) {
	return f(ctx, id)
}

var _ svc.OrderSource = orderSourceMock(nil)

func TestGetOrderLogic_CacheAside(t *testing.T) {
	failure := errors.New("synthetic-private-marker")
	cached := projectredis.OrderDetailDTO{ID: "42", Status: "cached"}
	sourced := projectredis.OrderDetailDTO{ID: "42", Status: "source"}
	cases := []struct {
		name                                    string
		dto                                     projectredis.OrderDetailDTO
		hit                                     bool
		readErr, sourceErr, putErr, invalidateErr error
		wantSource, wantPut, wantInvalidate      int
		wantStatus                              string
		wantCode                                int
	}{
		{"hit", cached, true, nil, nil, nil, nil, 0, 0, 0, "cached", 0},
		{"miss", projectredis.OrderDetailDTO{}, false, nil, nil, nil, nil, 1, 1, 0, "source", 0},
		{"read failure degrades", projectredis.OrderDetailDTO{}, false, failure, nil, nil, nil, 1, 1, 0, "source", 0},
		{"invalid hit", projectredis.OrderDetailDTO{ID: "other"}, true, nil, nil, nil, nil, 1, 1, 1, "source", 0},
		{"invalidation failure degrades", projectredis.OrderDetailDTO{}, true, nil, nil, nil, failure, 1, 1, 1, "source", 0},
		{"put failure returns source", projectredis.OrderDetailDTO{}, false, nil, nil, failure, nil, 1, 1, 0, "source", 0},
		{"source not found", projectredis.OrderDetailDTO{}, false, nil, types.ErrNotFound, nil, nil, 1, 0, 0, "", 404},
		{"source unavailable", projectredis.OrderDetailDTO{}, false, failure, types.ErrUnavailable, nil, nil, 1, 0, 0, "", 503},
		{"source private error", projectredis.OrderDetailDTO{}, false, nil, failure, nil, nil, 1, 0, 0, "", 500},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			gets, sources, puts, invalidates := 0, 0, 0, 0
			check := func(got context.Context, id string) {
				if got != ctx || id != "42" {
					t.Fatal("ctx/id mismatch")
				}
			}
			cache := &orderCacheMock{
				get: func(c context.Context, id string) (projectredis.OrderDetailDTO, bool, error) {
					gets++
					check(c, id)
					return tc.dto, tc.hit, tc.readErr
				},
				put: func(c context.Context, id string, dto projectredis.OrderDetailDTO, ttl time.Duration) error {
					puts++
					check(c, id)
					if dto != sourced || ttl != time.Minute {
						t.Fatal("DTO/TTL mismatch")
					}
					return tc.putErr
				},
				invalidate: func(c context.Context, id string) error { invalidates++; check(c, id); return tc.invalidateErr },
			}
			source := orderSourceMock(func(c context.Context, id string) (projectredis.OrderDetailDTO, error) {
				sources++
				check(c, id)
				return sourced, tc.sourceErr
			})
			sc := &svc.ServiceContext{Validator: validator.New(), OrderCache: cache, OrderSource: source, OrderCacheTTL: time.Minute}
			resp, err := NewGetOrderLogic(ctx, sc).GetOrder(&types.GetOrderRequest{ID: "42"})
			if gets != 1 || sources != tc.wantSource || puts != tc.wantPut || invalidates != tc.wantInvalidate {
				t.Fatal("cache/source call mismatch")
			}
			if tc.wantCode != 0 {
				requireCodeError(t, err, tc.wantCode)
				if resp != nil {
					t.Fatal("error returned response")
				}
				return
			}
			if err != nil || resp == nil || resp.ID != "42" || resp.Status != tc.wantStatus {
				t.Fatal("response mismatch")
			}
		})
	}
}
```

### newerrors.go 的 REST/RPC 映射测试

此完整测试文件放 `package erroradapter`，直接调用 errors 模板实现。数值期望属于本局部示例，不覆盖存量码；同时检查真实 REST 公开 JSON 与 RPC 领域码/传输码，不用日志代替断言。

```go
package erroradapter

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"testing"

	"<module>/auth"
	"<module>/internal/types"
	projectredis "<module>/lib/redis"
	"<module>/model"
	"github.com/go-playground/validator/v10"
	"github.com/go-sql-driver/mysql"
	"github.com/zeromicro/go-zero/rest/httpx"
	"github.com/your-org/go-libs/go-lib/lib"
	basemodel "github.com/your-org/go-libs/go-lib/model"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/status"
)

func TestBoundaryMappings(t *testing.T) {
	validation := validator.New().Struct(struct {
		Key string `validate:"required"`
	}{})
	cases := []struct {
		name  string
		input error
		rest  int
		rpc   codes.Code
	}{
		{"validation", validation, 400, codes.InvalidArgument},
		{"model input", model.ErrInvalidModelInput, 400, codes.InvalidArgument},
		{"not found", fmt.Errorf("wrap: %w", basemodel.ErrNotFound), 404, codes.NotFound},
		{"duplicate", fmt.Errorf("wrap: %w", &mysql.MySQLError{Number: 1062}), 409, codes.AlreadyExists},
		{"jwt unavailable", fmt.Errorf("wrap: %w", auth.ErrUnavailable), 503, codes.Unavailable},
		{"jwt unauthenticated", auth.ErrUnauthenticated, 401, codes.Unauthenticated},
		{"cache invalid", projectredis.ErrInput, 500, codes.Internal},
		{"model failure", errors.New("synthetic-private-marker"), 500, codes.Internal},
		{"canceled", context.Canceled, 499, codes.Canceled},
		{"deadline", context.DeadlineExceeded, 504, codes.DeadlineExceeded},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			public := ToREST(tc.input)
			var e *lib.CodeError
			if !errors.As(public, &e) || e == nil || e.Code != tc.rest {
				t.Fatal("REST code mismatch")
			}
			encoded, err := json.Marshal(PublicData(public))
			if err != nil {
				t.Fatal(err)
			}
			var body map[string]any
			if err := json.Unmarshal(encoded, &body); err != nil {
				t.Fatal(err)
			}
			if body["code"] != float64(tc.rest) || body["message"] != e.Error() || len(body) != 2 {
				t.Fatal("public payload mismatch")
			}
			domain := ToRPC(tc.input)
			e = nil
			if !errors.As(domain, &e) || e == nil || e.Code != int(tc.rpc) {
				t.Fatal("RPC domain mismatch")
			}
			resp, wire := UnaryCodeError()(context.Background(), nil, &grpc.UnaryServerInfo{}, func(context.Context, any) (any, error) { return nil, domain })
			if resp != nil || status.Code(wire) != tc.rpc {
				t.Fatal("RPC wire mapping mismatch")
			}
		})
	}
	for _, tc := range []struct {
		rpc  codes.Code
		rest int
	}{
		{codes.InvalidArgument, 400}, {codes.Unauthenticated, 401}, {codes.PermissionDenied, 403},
		{codes.NotFound, 404}, {codes.AlreadyExists, 409}, {codes.ResourceExhausted, 429},
		{codes.FailedPrecondition, 412}, {codes.Aborted, 409}, {codes.DeadlineExceeded, 504},
		{codes.Canceled, 499}, {codes.Unavailable, 503}, {codes.Internal, 500}, {codes.Unknown, 500},
	} {
		public := FromRPC(status.Error(tc.rpc, "synthetic-private-marker"))
		var e *lib.CodeError
		if !errors.As(public, &e) || e == nil || e.Code != tc.rest || e.Error() == "synthetic-private-marker" {
			t.Fatal("upstream mapping mismatch")
		}
		// SDK 领域错误不是原生 status，只用 errors.As 断言领域码。
	}
	if ToREST(nil) != nil || ToRPC(nil) != nil || FromRPC(nil) != nil || CacheFailure(nil) != nil {
		t.Fatal("nil changed")
	}
	if !errors.Is(CacheFailure(errors.New("private")), types.ErrUnavailable) || !errors.Is(CacheFailure(projectredis.ErrInput), types.ErrInternal) {
		t.Fatal("cache failure mapping")
	}
}

func TestRESTAndAuthReject(t *testing.T) {
	adapter := REST(func(e *lib.CodeError) int { return e.Code },
		func(e *lib.CodeError) any { return PublicData(e) }, PublicData(types.ErrInvalidInput), PublicData(types.ErrInternal))
	for _, tc := range []struct {
		name             string
		err              error
		httpStatus, code int
	}{
		{"fixed wrapped", fmt.Errorf("outer: %w", types.ErrDuplicateKey), 409, 409},
		{"parse", &RequestParseError{Err: errors.New("private")}, 400, 400},
		{"jwt unavailable", auth.ErrUnavailable, 503, 503},
		{"jwt unauthorized", auth.ErrUnauthenticated, 401, 401},
		{"private CodeError", lib.NewCodeError(400, "synthetic-private-marker"), 500, 500},
		{"unknown", errors.New("synthetic-private-marker"), 500, 500},
	} {
		t.Run(tc.name, func(t *testing.T) {
			statusCode, body := adapter(context.Background(), tc.err)
			if statusCode != tc.httpStatus {
				t.Fatal("HTTP status mismatch")
			}
			encoded, err := json.Marshal(body)
			if err != nil {
				t.Fatal(err)
			}
			var payload map[string]any
			if err := json.Unmarshal(encoded, &payload); err != nil {
				t.Fatal(err)
			}
			if payload["code"] != float64(tc.code) || payload["message"] == "synthetic-private-marker" || len(payload) != 2 {
				t.Fatal("REST payload mismatch")
			}
		})
	}
	// 受控包内全局注册，不能 Parallel；cleanup 重置以免影响其它测试。
	httpx.SetErrorHandlerCtx(adapter)
	t.Cleanup(func() { httpx.SetErrorHandlerCtx(nil) })
	for _, tc := range []struct {
		err  error
		code int
	}{{auth.ErrUnavailable, 503}, {auth.ErrUnauthenticated, 401}} {
		w := httptest.NewRecorder()
		r := httptest.NewRequest(http.MethodGet, "/protected", nil)
		RejectAuth(w, r, tc.err)
		var body map[string]any
		if err := json.Unmarshal(w.Body.Bytes(), &body); err != nil {
			t.Fatal(err)
		}
		if w.Code != tc.code || body["code"] != float64(tc.code) {
			t.Fatal("JWT Reject status/payload mismatch")
		}
	}
}
```

公开 JSON 字段 `message` 对应本次 v0.13.14；旧 Msg/envelope 项目应按契约精确替换并执行相应断言。ToRPC 返回领域 CodeError，不用 status.Code 判定其领域码；FromRPC 对每个选用状态断言确切 REST code 与公开消息隔离。

## 7. 运行与覆盖率

在确认测试没有生产连接/敏感日志后执行；首次仅选定隔离用例。离线模块参数不禁止测试业务访问网络，仍需审查 fixture。

```bash
# 使用项目锁定依赖，不下载、不升级、不 tidy；依赖缺失如实 BLOCKED
GOPROXY=off GOTOOLCHAIN=local go test -mod=readonly ./internal/logic/... -count=1
GOPROXY=off GOTOOLCHAIN=local go test -mod=readonly ./internal/handler/... -count=1
GOPROXY=off GOTOOLCHAIN=local go test -mod=readonly ./... -count=1

# 覆盖率与针对性运行（目标见 SKILL，不以总覆盖率掩盖支付/鉴权缺口）
go test ./internal/logic/... -coverprofile=coverage.out -count=1
go tool cover -func=coverage.out
go tool cover -html=coverage.out -o coverage.html
go test ./internal/logic/... -run TestCreateXxx -count=1 -v
# 并发/锁/会话场景，确保 fixture 可并发；全局 HTTP 处理器不并行改写
go test -race ./... -count=1
```

交付分别记录 Logic、Handler 组件、HTTP 路由、RPC 领域/适配器/传输、Model、Redis/JWT 的 PASS/FAIL/SKIP/BLOCKED 与实际命令和依赖版本。仅修改 Markdown、未搭建工程或未运行用例，不能宣称测试通过。参考 [执行闭环](../SKILL.md#执行闭环) 与 [安全约束](../SKILL.md#安全约束)。

## 8. 边界用例清单（R20/R21 配套）

以下边界是 R20/R21 及相关 GO 规则的回归位：落到对应业务时必须有用例覆盖；无该业务不必生造。

| 场景 | 构造 | 期望断言 |
|---|---|---|
| 掩码 `len == head+tail` | 7 位手机号走 `maskHeadTail(s, 3, 4)` | 输出全 `*`，不含任何原文数字（GO-MASK-001） |
| 掩码短于 head+tail | 6 位串 | 全 `*`，不 panic、不越界 |
| 分页空结果 | `total = 0`、`page = 1` | `list` 为空集合、`total = 0`，不返回 nil 列表导致前后端判空分叉 |
| 缓存 miss 空标记 | 首次 miss → 回填空标记 → 二次读 | 二次读命中空标记，回源计数仍为 1（不重复穿透） |
| 缓存写后失效 | 写成功后立即读 | 读到新值；写路径 cache key 与读路径成对（只删不填 = 失败） |
| 金额舍入口径 | `FenToYuan(1)` / `FenToYuan(12345)` | 与 `Round(4)` 期望值一致；同域换算不出现第二口径 |
| 枚举哨兵值 | 传入 `StatusAll` | 走不过滤分支，与裸 `-1` 行为等价且断言到具体条数 |

