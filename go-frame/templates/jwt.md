# JWT：可组合的 Auth 与 SessionStore

唯一规范来源：[SKILL R7/R8/R12/R13/R18](../SKILL.md#工程规则)。存量 `userId` 的适配/兼容测试只引用该入口，不在这里重定义迁移政策。与 [redis.md](redis.md) 组合：`auth` 定义会话接口，项目 `lib/redis` 实现它；Auth 不依赖 Redis 具体类型或业务 RPC。示例角色、DTO 按已确认契约替换。

## 配置、生成边界与版本证据

`Auth.AccessSecret string`，`Auth.AccessExpire int64`（秒）；REST Config 嵌入 `rest.RestConf`。启动经 `conf.Load(..., conf.UseEnv())` 展开 `Auth.AccessSecret: ${JWT_SECRET_ACCESS_KEY}`，再经下面 `New` 拒绝空密钥/非法生命周期。完整配置与 main 装配见 [config.md](config.md)，不另造配置规范。密钥由配置中心/环境注入，不在源码中给默认值。

保护路由契约使用 `@server(jwt: Auth)`，公开登录另组；骨架依 [R2](../SKILL.md#工程规则) 由 goctl 生成，薄 Handler 仅协议适配，Logic 通过 typed `GetIdentity(ctx)` 获取身份，不重新解释字符串 claims 或请求体 token。`tmp` 与 `role` 为登录业务明确输入，不固定 courier 或强制临时账号。

本机核查 `jwt/v4 v4.5.2` 与 `go-zero v1.10.1`。原生 Auth 从 Authorization 解析 JWT，但不向 ctx 注入 exp/iat/jti，且不能据此证明固定 HS256。因此下例 `Validate` 独立完整验证，原生路由后自定义 Middleware 再调用它：这里**有意额外验签**，不是忽略原生能力；只有目标框架能提供同一 token 的可信算法和完整 claims 证据时才可适配为免重复核查。

## 完整核心：`auth/auth.go`

下面一个 Go 块是完整包，无占位函数；Redis 模板直接导入这些类型。`AccountChecker` 由目标 Model/RPC 适配，服务故障与账号冻结/不存在分开。

```go
package auth

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"math"
	"net/http"
	"strconv"
	"strings"
	"time"

	"github.com/golang-jwt/jwt/v4"
)

var (
	ErrUnauthenticated = errors.New("unauthenticated")
	ErrUnavailable = errors.New("authentication unavailable")
	ErrConfig = errors.New("invalid auth configuration")
)
type AccountID string
type Role string
const (
	RoleDefault Role = ""
	RoleStaff Role = "staff"
	RoleCustomer Role = "cust"
)
func ParseAccountID(s string) (AccountID, error) {
	n, err := strconv.ParseInt(s, 10, 64)
	if err != nil || n <= 0 || strconv.FormatInt(n, 10) != s {
		return "", ErrUnauthenticated
	}
	return AccountID(s), nil
}
func validRole(r Role) bool { return r == RoleDefault || r == RoleStaff || r == RoleCustomer }
type Identity struct { AccountID AccountID; Role Role }
func (i Identity) KeyPart() (string, error) {
	if _, err := ParseAccountID(string(i.AccountID)); err != nil || !validRole(i.Role) {
		return "", ErrUnauthenticated
	}
	if i.Role == RoleDefault { return string(i.AccountID), nil }
	return string(i.AccountID) + ":" + string(i.Role), nil
}
type SessionStore interface {
	Put(ctx context.Context, identity Identity, token string, ttl time.Duration) error
	Matches(ctx context.Context, identity Identity, token string) (bool, error)
	Revoke(ctx context.Context, identity Identity, token string) (bool, error)
}
type AccountChecker interface {
	Active(ctx context.Context, id AccountID, role Role) (bool, error)
}
type Config struct { AccessSecret string; AccessExpire int64 }
type Service struct { cfg Config; store SessionStore; accounts AccountChecker }
func New(cfg Config, store SessionStore, accounts AccountChecker) (*Service, error) {
	if strings.TrimSpace(cfg.AccessSecret) == "" || cfg.AccessExpire <= 0 ||
		cfg.AccessExpire > math.MaxInt64/int64(time.Second) || store == nil || accounts == nil {
		return nil, ErrConfig
	}
	return &Service{cfg: cfg, store: store, accounts: accounts}, nil
}
type Claims struct {
	jwt.RegisteredClaims
	AccountID AccountID `json:"account_id"`
	Role Role `json:"account_type,omitempty"`
	Temporary bool `json:"tmp_account"`
}
type TokenInfo struct {
	AccessToken string `json:"access_token"`
	AccessExpire int64 `json:"access_expire"`
	RefreshAfter int64 `json:"refresh_after"`
}
type VerifiedIdentity struct { Identity; Temporary bool }
func (a *Service) active(ctx context.Context, id Identity) error {
	ok, err := a.accounts.Active(ctx, id.AccountID, id.Role)
	if err != nil { return ErrUnavailable }
	if !ok { return ErrUnauthenticated }
	return nil
}
func (a *Service) Issue(ctx context.Context, id AccountID, role Role, tmp bool) (TokenInfo, error) {
	identity := Identity{AccountID: id, Role: role}
	if _, err := identity.KeyPart(); err != nil { return TokenInfo{}, err }
	if err := a.active(ctx, identity); err != nil { return TokenInfo{}, err }
	now := time.Now().Truncate(time.Second)
	var random [16]byte
	if _, err := rand.Read(random[:]); err != nil { return TokenInfo{}, ErrUnavailable }
	exp := now.Add(time.Duration(a.cfg.AccessExpire) * time.Second)
	claims := Claims{
		RegisteredClaims: jwt.RegisteredClaims{
			ExpiresAt: jwt.NewNumericDate(exp), IssuedAt: jwt.NewNumericDate(now),
			ID: hex.EncodeToString(random[:]),
		},
		AccountID: id, Role: role, Temporary: tmp,
	}
	token, err := jwt.NewWithClaims(jwt.SigningMethodHS256, claims).SignedString([]byte(a.cfg.AccessSecret))
	if err != nil { return TokenInfo{}, ErrUnavailable }
	// TTL uses remaining lifetime, not an independently restarted validity window.
	ttl := time.Until(exp)
	if ttl <= 0 { return TokenInfo{}, ErrUnavailable }
	if err = a.store.Put(ctx, identity, token, ttl); err != nil { return TokenInfo{}, ErrUnavailable }
	if err := ctx.Err(); err != nil { return TokenInfo{}, err }
	return TokenInfo{AccessToken: token, AccessExpire: exp.Unix(),
		RefreshAfter: now.Unix() + a.cfg.AccessExpire/2}, nil
}
func (a *Service) parse(raw string) (Claims, error) {
	var claims Claims
	if raw == "" { return claims, ErrUnauthenticated }
	token, err := jwt.ParseWithClaims(raw, &claims, func(t *jwt.Token) (interface{}, error) {
		if t.Method != jwt.SigningMethodHS256 { return nil, ErrUnauthenticated }
		return []byte(a.cfg.AccessSecret), nil
	}, jwt.WithValidMethods([]string{jwt.SigningMethodHS256.Alg()}))
	if err != nil || token == nil || !token.Valid { return Claims{}, ErrUnauthenticated }
	id := Identity{AccountID: claims.AccountID, Role: claims.Role}
	if _, err = id.KeyPart(); err != nil { return Claims{}, err }
	if claims.ExpiresAt == nil || claims.IssuedAt == nil ||
		!claims.ExpiresAt.After(time.Now()) || !claims.ExpiresAt.After(claims.IssuedAt.Time) {
		return Claims{}, ErrUnauthenticated
	}
	jti, err := hex.DecodeString(claims.ID)
	if err != nil || len(jti) != 16 { return Claims{}, ErrUnauthenticated }
	return claims, nil
}
func (a *Service) Validate(ctx context.Context, raw string) (VerifiedIdentity, error) {
	claims, err := a.parse(raw); if err != nil { return VerifiedIdentity{}, err }
	id := Identity{AccountID: claims.AccountID, Role: claims.Role}
	ok, err := a.store.Matches(ctx, id, raw)
	if err != nil { return VerifiedIdentity{}, ErrUnavailable }
	if !ok { return VerifiedIdentity{}, ErrUnauthenticated }
	if err = a.active(ctx, id); err != nil { return VerifiedIdentity{}, err }
	if err := ctx.Err(); err != nil { return VerifiedIdentity{}, err }
	return VerifiedIdentity{Identity: id, Temporary: claims.Temporary}, nil
}
func (a *Service) Logout(ctx context.Context, raw string) error {
	// No Matches-before-Revoke: stale/missing session remains an idempotent success.
	claims, err := a.parse(raw); if err != nil { return err }
	_, err = a.store.Revoke(ctx, Identity{AccountID: claims.AccountID, Role: claims.Role}, raw)
	if err != nil { return ErrUnavailable }
	if err := ctx.Err(); err != nil { return err }
	return nil
}

type identityKey struct{}
func GetIdentity(ctx context.Context) (VerifiedIdentity, error) {
	id, ok := ctx.Value(identityKey{}).(VerifiedIdentity)
	if !ok { return VerifiedIdentity{}, ErrUnauthenticated }
	if _, err := id.Identity.KeyPart(); err != nil { return VerifiedIdentity{}, err }
	return id, nil
}
func BearerToken(r *http.Request) (string, error) {
	values := r.Header.Values("Authorization")
	if len(values) != 1 { return "", ErrUnauthenticated }
	// Match go-zero's Bearer extraction; reject additional whitespace/credentials.
	const prefix = "Bearer "
	h := values[0]
	if !strings.HasPrefix(h, prefix) { return "", ErrUnauthenticated }
	token := strings.TrimPrefix(h, prefix)
	if token == "" || strings.ContainsAny(token, " \t\r\n,") { return "", ErrUnauthenticated }
	return token, nil
}
type Reject func(http.ResponseWriter, *http.Request, error)
func (a *Service) Middleware(reject Reject) func(http.HandlerFunc) http.HandlerFunc {
	if reject == nil { panic("auth: missing boundary error adapter") }
	return func(next http.HandlerFunc) http.HandlerFunc {
		return func(w http.ResponseWriter, r *http.Request) {
			raw, err := BearerToken(r)
			if err != nil { reject(w, r, err); return }
			id, err := a.Validate(r.Context(), raw)
			if err != nil { reject(w, r, err); return }
			// Native middleware must precede this route middleware.
			account, ok := r.Context().Value("account_id").(string)
			role, roleOK := r.Context().Value("account_type").(string)
			tmp, tmpOK := r.Context().Value("tmp_account").(bool)
			if !ok || account != string(id.AccountID) || !tmpOK || tmp != id.Temporary ||
				(id.Role != RoleDefault && (!roleOK || role != string(id.Role))) ||
				(id.Role == RoleDefault && r.Context().Value("account_type") != nil && (!roleOK || role != "")) {
				reject(w, r, ErrUnauthenticated); return
			}
			if err := r.Context().Err(); err != nil { reject(w, r, err); return }
			next(w, r.WithContext(context.WithValue(r.Context(), identityKey{}, id)))
		}
	}
}
```

## 接入与兼容语义

- `New` 的接口参数不能注入 typed-nil 实现；ServiceContext 在启动阶段检查具体依赖初始化错误。AccountChecker 适配器检查 RPC nil 响应、转换错误与冻结状态，不在 Auth 写死平台/角色。示例 ID 范围为规范十进制正 int64，19 位以内；实际范围冲突走主 SKILL 证据裁决。
- Redis `Put` 按 `AccountID+Role` 覆盖当前 token：这是同账号同角色 SSO，角色之间隔离；每次签发随机 jti 避免同秒同账号重复凭证。临时账号生命周期由显式 tmp 与账号有效性策略控制，不自行增加刷新接口。
- Issue/Validate/Logout 成功出口与 Middleware 放行前重新检查请求取消，取消后不返回成功 DTO/身份或调用下游。取消不回滚已完成的白名单写入/撤销，重试仍按既有 SSO/幂等语义处理；无 deadline 的网络取消不承诺瞬时中断。
- `RefreshAfter` 仅为展示/重新认证提示，不承诺自动刷新。`AccessExpire` 是绝对 Unix 秒；JWT exp 与 Redis TTL 任一失效都拒绝，白名单/账号依赖故障返回 `ErrUnavailable`，不是缓存 miss。
- 原生 JWT 与自定义 Middleware 必须取同一 Authorization，禁止 `Req.Token` 替代；根据目标版本实际生成链验证执行顺序，认证路由都经过自定义检查。Logout 用同一头部 token 调 `Logout`，不要求先 Matches（否则旧 token/重复撤销被挡在幂等分支外）：用独立认证登出分组、完整验签后条件撤销；过期 token 返回未认证，仍有效但 session 已缺失/被替换则成功且不删新 token。
- 对外错误只在 REST 边界将两个稳定内部错误映射到项目 `lib.NewCodeError` + `httpx.ErrorCtx`，正常用 `OkJsonCtx`；适配 `Reject` 同样处理，领域层不携带 HTTP/SDK 错误。编号/文案以项目协议为准，详见 [errors.md](errors.md)。依赖原始错误、token、账号/手机号不得随意输出。
- **原生日志接入阻断项**：核查到 go-zero v1.10.1 `rest/handler/authhandler.go` 在失败时 `DumpRequest(r,true)`，回调不能阻止先行泄漏。目标项目必须提供已验证的安全脱敏实现/日志管道（含 Authorization/body），并测试原生失败路径；不能仅加自定义日志或 callback 就宣称符合 R9/R13。本示例不修改依赖/其它文件。
- 仅在用户协议要求响应头传 token 时由 Handler 设置对应头并精确配置 `Access-Control-Expose-Headers`；默认保持已确认响应 DTO，不擅自增加 `Token` 头。客户端删除 token 不等于服务器撤销；Revoke 故障必须返回错误，离线状态更新是独立业务效果。

## 表驱动验证入口

通用测试约束引用 [SKILL](../SKILL.md#工程规则)。下表是本实现的输入/断言定位；使用 SessionStore/AccountChecker Mock 和受控时钟/预设过期 claims，不以 Sleep 或真实认证服务验证。

| 位置 | 用例与断言 |
|---|---|
| ParseAccountID/KeyPart | 0、负数、前导零、空/溢出/非数字拒绝；最大正 int64、每个允许角色可编码并满足 Redis budget |
| New/Issue | 空密钥、零/负/溢出 expire；账号失败、随机源/存储失败不返回 token；tmp/role 正确，jti 不同，TTL不超过剩余 exp |
| Validate | HS384/none/坏签名、无 exp/iat/jti、过期/未来 iat、非法角色/ID拒绝；Matches miss vs error、冻结 vs RPC error 区分 |
| Middleware | 无/多 Authorization、body token 不参与、原生 ctx 缺失或身份不一致拒绝；typed identity 安全读取；失败日志脱敏 |
| Logout/SSO | 当前 token 删除成功、缺失/旧 token 幂等、新 token 不被旧登出清除；Revoke 故障不报成功；多角色写读删一致 |

离线编译证明包与签名组合；Lua 并发/TTL 与 go-zero 路由执行顺序、原生失败日志还需隔离集成验证，不能用编译通过替代。
