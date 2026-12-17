# Redis：项目场景包装器

规则唯一来源：[SKILL R7/R11/R17](../SKILL.md#工程规则)。以下是可组合实现示例，不是项目业务事实；`example.com/app` 替换为目标 module。三个 Go 块分别放入所标包，不能合并为一个包。身份类型与会话接口来自 [jwt.md](jwt.md)，不存在反向依赖。

## 装配与常量

本机已核查 `go-lib@v0.13.14`：`redis.New(conf *Config) (*Client, error)`，`Client` 内嵌 `*github.com/redis/go-redis/v9.Client`；配置字段为 `Address/Db/Username/Password` 等，锁定 `go-redis/v9 v9.23.0`。目标工程按 R3 再核对锁定版本，不自动升级。基础库未开启 `ContextTimeoutEnabled`；下面仅在启动时复制原生配置、关闭未使用的客户端并重建，保留连接参数且让网络 I/O 使用请求 deadline，不修改运行中客户端。无 deadline 的取消仍受 socket 超时边界约束，不能宣称瞬时中断。下例在项目 `lib/redis` 内使用内嵌原生客户端的逐操作 ctx API，而非假设基础库存在场景方法；Logic 只持有场景接口，无 `GetClient`。

`consts/redis.go`（独立包）：

```go
package consts

const (
	RedisPrefix = "myt"
	RedisSystem = "api"
	JWTFlag     = "jwt"
	OrderFlag   = "ord"
	StatusFlag  = "sta"
	CounterFlag = "cnt"
	ProofFlag   = "otp"
	LockFlag    = "lck"
)
```

## 完整场景核心：`lib/redis/redis.go`

预算值从主 SKILL policy 装配进 `Limits`，这里不建立规则副本。key 编码集中、按字节检查；示例 `myt:api:jwt:9223372036854775807:staff` 为 37 字节，角色受 auth 控制。ID 不哈希/截断；身份中的冒号仅由 `Identity.KeyPart` 插入，其它场景 ID 按项目契约使用无冒号字符集，超限返回错误。

```go
package redis

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"strings"
	"time"

	"example.com/app/auth"
	"example.com/app/consts"
	base "github.com/your-org/go-libs/go-lib/redis"
	goredis "github.com/redis/go-redis/v9"
)

type Limits struct{ KeyBytes, ValueBytes int }
type Client struct {
	r *goredis.Client
	limits Limits
}
var ErrInput = errors.New("invalid redis scene input")

func New(conf *base.Config, limits Limits) (*Client, error) {
	if limits.KeyBytes <= 0 || limits.ValueBytes <= 0 { return nil, ErrInput }
	r, err := base.New(conf)
	if err != nil { return nil, err }
	// Clone pristine options before use; never mutate a live client's Options().
	options := *r.Client.Options()
	// NewClient normalizes -1 to 0; recreating with 0 would enable default retries.
	if options.MaxRetries == 0 { options.MaxRetries = -1 }
	options.ContextTimeoutEnabled = true
	if err := r.Close(); err != nil { return nil, err }
	return &Client{r: goredis.NewClient(&options), limits: limits}, nil
}
func (c *Client) Close() error { return c.r.Close() }
func (c *Client) key(flag, part string) (string, error) {
	if part == "" || (flag != consts.JWTFlag && strings.Contains(part, ":")) { return "", ErrInput }
	for _, b := range part {
		if !strings.ContainsRune("0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_-:", b) {
			return "", ErrInput
		}
	}
	k := consts.RedisPrefix + ":" + consts.RedisSystem + ":" + flag + ":" + part
	if len(k) > c.limits.KeyBytes { return "", ErrInput }
	return k, nil
}
func (c *Client) set(ctx context.Context, flag, part, value string, ttl time.Duration) error {
	if ttl <= 0 || len(value) > c.limits.ValueBytes { return ErrInput }
	k, err := c.key(flag, part); if err != nil { return err }
	return c.r.Set(ctx, k, value, ttl).Err()
}
func (c *Client) get(ctx context.Context, flag, part string, consume bool) (string, bool, error) {
	k, err := c.key(flag, part); if err != nil { return "", false, err }
	var v string
	if consume { v, err = c.r.GetDel(ctx, k).Result() } else { v, err = c.r.Get(ctx, k).Result() }
	if errors.Is(err, goredis.Nil) { return "", false, nil }
	if err != nil { return "", false, err }
	if len(v) > c.limits.ValueBytes { return "", false, ErrInput }
	return v, true, nil
}

// SessionStore: raw token is security state, not part of a business DTO cache.
var _ auth.SessionStore = (*Client)(nil)
func (c *Client) Put(ctx context.Context, id auth.Identity, token string, ttl time.Duration) error {
	part, err := id.KeyPart(); if err != nil || token == "" { return ErrInput }
	return c.set(ctx, consts.JWTFlag, part, token, ttl)
}
func (c *Client) Matches(ctx context.Context, id auth.Identity, token string) (bool, error) {
	part, err := id.KeyPart(); if err != nil || token == "" { return false, ErrInput }
	v, found, err := c.get(ctx, consts.JWTFlag, part, false)
	return found && v == token, err
}
const compareDelete = `if redis.call('GET', KEYS[1]) == ARGV[1] then
 return redis.call('DEL', KEYS[1]) else return 0 end`
func (c *Client) deleteOwned(ctx context.Context, flag, part, value string) (bool, error) {
	if value == "" || len(value) > c.limits.ValueBytes { return false, ErrInput }
	k, err := c.key(flag, part); if err != nil { return false, err }
	n, err := c.r.Eval(ctx, compareDelete, []string{k}, value).Int64()
	return n == 1, err
}
func (c *Client) Revoke(ctx context.Context, id auth.Identity, token string) (bool, error) {
	part, err := id.KeyPart(); if err != nil { return false, ErrInput }
	return c.deleteOwned(ctx, consts.JWTFlag, part, token)
}

// DTO is illustrative: substitute confirmed non-sensitive fields, not full DB rows.
type OrderDetailDTO struct {
	ID string `json:"id"`
	Status string `json:"status"`
}
type OrderDetailCache interface {
	Get(context.Context, string) (OrderDetailDTO, bool, error)
	Put(context.Context, string, OrderDetailDTO, time.Duration) error
	Invalidate(context.Context, string) error
}
type orderCache struct{ c *Client }
func (c *Client) Orders() OrderDetailCache { return orderCache{c} }
func (o orderCache) Get(ctx context.Context, id string) (OrderDetailDTO, bool, error) {
	var dto OrderDetailDTO
	v, found, err := o.c.get(ctx, consts.OrderFlag, id, false)
	if err != nil || !found { return dto, false, err }
	if err = json.Unmarshal([]byte(v), &dto); err != nil { return OrderDetailDTO{}, false, err }
	if dto.ID != id { return OrderDetailDTO{}, false, ErrInput }
	return dto, true, nil
}
func (o orderCache) Put(ctx context.Context, id string, dto OrderDetailDTO, ttl time.Duration) error {
	if dto.ID != id { return ErrInput }
	b, err := json.Marshal(dto); if err != nil { return err }
	return o.c.set(ctx, consts.OrderFlag, id, string(b), ttl)
}
func (o orderCache) Invalidate(ctx context.Context, id string) error {
	k, err := o.c.key(consts.OrderFlag, id); if err != nil { return err }
	return o.c.r.Del(ctx, k).Err()
}

// Temporary state has an explicit TTL; no shared/request context is stored.
func (c *Client) PutStatus(ctx context.Context, id, status string, ttl time.Duration) error {
	return c.set(ctx, consts.StatusFlag, id, status, ttl)
}
func (c *Client) Status(ctx context.Context, id string) (string, bool, error) {
	return c.get(ctx, consts.StatusFlag, id, false)
}
func (c *Client) PutProof(ctx context.Context, id, proof string, ttl time.Duration) error {
	if proof == "" { return ErrInput }
	return c.set(ctx, consts.ProofFlag, id, proof, ttl)
}
func (c *Client) ConsumeProof(ctx context.Context, id string) (string, bool, error) {
	return c.get(ctx, consts.ProofFlag, id, true)
}
const countWindow = `local n = redis.call('INCR', KEYS[1])
 if n == 1 or redis.call('PTTL', KEYS[1]) < 0 then
 redis.call('PEXPIRE', KEYS[1], ARGV[1]) end; return n`
func (c *Client) Count(ctx context.Context, id string, window time.Duration) (int64, error) {
	if window.Milliseconds() <= 0 { return 0, ErrInput }
	k, err := c.key(consts.CounterFlag, id); if err != nil { return 0, err }
	return c.r.Eval(ctx, countWindow, []string{k}, window.Milliseconds()).Int64()
}
// Lock handle owns the random token; callers cannot supply a release token.
type Lock struct { c *Client; part, token string }
func (c *Client) Acquire(ctx context.Context, id string, ttl time.Duration) (*Lock, bool, error) {
	if ttl <= 0 { return nil, false, ErrInput }
	k, err := c.key(consts.LockFlag, id); if err != nil { return nil, false, err }
	var b [16]byte
	if _, err = rand.Read(b[:]); err != nil { return nil, false, err }
	token := hex.EncodeToString(b[:])
	if len(token) > c.limits.ValueBytes { return nil, false, ErrInput }
	ok, err := c.r.SetNX(ctx, k, token, ttl).Result()
	if err != nil || !ok { return nil, false, err }
	return &Lock{c: c, part: id, token: token}, true, nil
}
func (l *Lock) Release(ctx context.Context) (bool, error) {
	if l == nil || l.c == nil { return false, ErrInput }
	return l.c.deleteOwned(ctx, consts.LockFlag, l.part, l.token)
}
```

## 业务接入（R6/R17）

ServiceContext 单例初始化 `New(&c.RedisConf, limits)`，处理错误及生命周期关闭；`limits` 取主 policy。Auth 仅注入 `auth.SessionStore`，订单 Logic 仅注入 `OrderDetailCache`；状态/计数/凭证/锁也按上述签名声明窄接口注入。命令、flag、完整 key、基础客户端不进入 Logic。

Cache-aside 编排：`Orders.Get(ctx,id)` 命中返回同一 DTO；未命中由 Model/RPC 读取并映射 DTO，`Orders.Put(ctx,id,dto,ttl)` 回填；提交成功后 `Invalidate(ctx,id)`。故障不同于 miss：只有确认允许的数据缓存降级才回源，回填/失效失败不可无声吞掉。并发陈旧回填需按项目方案加版本或协调，不声称普通 Del 完成强一致。

临时状态用 `PutStatus/Status`；计数用 `Count(ctx,id,window)`（首增原子设过期，不滑动延长窗口）；一次性凭证用 `PutProof/ConsumeProof`（Redis ≥6.2，GETDEL 不支持/故障直接拒绝，不退化两步）；锁用 `Acquire` 和句柄 `Release`，超时后不误删新锁。释放需有仍可用的有界 ctx；TTL 不保证业务执行权，长任务/强一致资源另外设计续租与 fencing。

基础库 Hash/TTL/限流能力未被删除：新增明确的聚合场景，在包装器内以 ctx 调 `HGet/HSet/Expire/PTTL`，字段和值逐项校验并原子绑定 TTL；适配限流器的原生客户端仅在基础设施装配层使用，不向 Logic 暴露通用裸命令接口。不要把 JWT、密码、手机号等放入订单 DTO；安全会话存储应限制访问且日志不记录 token/key/value/原始依赖错误。

## TTL 档位表（R21）

新增读路径先按数据类别选档位，再声明缓存策略。档位是安全语义上限，不是性能调优参数；改档需独立技术裁决，不得在调用点随手改数字。

| 数据类别 | TTL 档位 | 依据 |
|---|---|---|
| 账号/账号状态 | ≤120s | 禁用/恢复的生效窗口 |
| token/凭证/session | ≤300s | 对齐换 token 宽限窗口（R18） |
| 静态字典（渠道/系统/展示枚举） | 1h | 低频变更，允许长缓存 |
| settle 资金/对账域 | 禁缓存 | 对账必须读现值，缓存即错账 |

### 正反例（四组）

1. **防击穿（正例）**：go-lib `HGetOrSetWithCallback(ctx, key, field, ttl, callback)`，账号域取 60s 档位（仓内正例 `get_dashboard_stats_logic.go:64`）：

```go
key := fmt.Sprintf("%s%s:%d", consts.RedisPrefix, consts.DashboardStatsFlag, companyId)
val, err := client.HGetOrSetWithCallback(ctx, key, "stats", 60*time.Second, func() (any, error) {
    resp, err := compute(companyId)
    if err != nil {
        return nil, err // 回源失败上抛，不写空值冒充有效结果
    }
    b, _ := jsoniter.Marshal(resp)
    return string(b), nil
})
```

2. **键归属维度**：反例 `user:123`（无租户/应用/ISV 维度，跨租户可命中 = 越权）；正例 `app:{app_id}:user:123`（R21 强制；无归属维度裸键禁止上线）。

3. **空标记防穿透**：反例「未命中就直接回源、不回填」，每个请求都打穿 DB；正例「不存在也是有效结果」时回填短 TTL（如 30s）空标记，读路径先判标记再回源，并断言二次读未触发回源。

4. **外部输入入键**：反例 `list:{keyword}`（用户可控串直接拼键，可制造键碰撞/超长键）；正例先 hash 再入键，如 `list:{sha256(keyword)[:16]}`，并保持 hash 长度固定。

## 验证入口

通用要求引用 [SKILL 测试门禁](../SKILL.md#工程规则)，以下为本示例的表驱动输入/断言，不是另一份规范：

| 场景 | 输入边界与断言 |
|---|---|
| 编码/预算 | 19 位正 ID × 每个允许角色；key 上限/上限+1 字节、非法字符；value 上限/上限+1、非 JSON/DTO ID 不同均明确错误 |
| Cache-aside | miss、命中 DTO 往返、读故障、回填故障、事务后失效及并发回填策略 |
| 会话 | Put 故障、不匹配、到期；旧 token Revoke 返回 false 且新 token 保留 |
| 状态/计数 | TTL≤0 拒绝；并发首增与过期原子、非滑动窗口、无 TTL 的旧计数修复 |
| 凭证/锁 | 并发消费仅一次；GETDEL 故障拒绝；争抢仅一成功、旧锁释放不删除新锁、ctx 取消 |

Lua 原子语义需隔离测试 Redis 或支持相应命令的模拟器证明；编译及接口 Mock 不能代替它。当前 Markdown 核心由 [模板回归](../scripts/test_templates.py) 原样抽取验证，不先修补测试副本；正式独立源码模板需另行确认。
