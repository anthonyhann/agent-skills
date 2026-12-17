# Model 层模板（双文件与带 ctx 数据访问）

本文件是实现参考，规范只引用 [SKILL.md](../SKILL.md#工程规则) 的 R2/R4/R6/R7/R10/R11/R13；字段、类型、状态和方法名以目标项目证据为准。**局部使用：只选当前需要的查询、分页或事务块，不把示例表/字段整套加入项目。**

## 生成边界与已核实指纹

| 文件 | 来源 / 扩展位置 |
|---|---|
| `xxx_model_gen.go` | 修改版 goctl 生成；不手造、不手改（R2/R10） |
| `xxx_model.go` | 保留已有自定义文件，增量实现业务方法（R4） |

确认的生成计划按 [执行闭环](../SKILL.md#执行闭环) apply；等价入口是 `goctl model mysql ddl -c -src=<已确认DDL> -dir=<目标目录> --style=go_zero`，有效模板来源见 [安装与依赖](../SKILL.md#安装与依赖)。不以此速查命令绕过计划/碰撞保护。

本次只读核实：`doc/1.10.1.tar.gz` 中 `model/model-gen.tpl`、`types.tpl`、`model-new.tpl`、`err.tpl`；归档 SHA-256 为 `347b21464c131f2d5e0ca0a5a878fe16cba5ef510c5c514f30e006091dd7ac7c`。它是本地证据摘要，不是新的版本政策，也不证明某个同版本二进制可信。

生成指纹的紧凑参考（不是可复制的 `_gen.go`）：

- `xxxModel` 嵌入 `model.IBaseModel`，`defaultXxxModel` 嵌入 `*model.BaseModel`。
- `Xxx` 字段由 DDL 的 `.fields` 渲染；真实 `id BIGINT UNSIGNED` 经 goctl 生成 `Id uint64`，有符号 `ctime/utime INT` 与 `status BIGINT` 生成 `int64`。不在模板手抄或改写生成实体。
- 构造器 `newXxxModel(conn sqlx.SqlConn, c cache.CacheConf, opts ...cache.Option)` 使用 `model.NewBaseModel(sqlc.NewConn(conn, c, opts...), <生成表名>, "id", &Xxx{})`。
- 生成错误别名来自 `sqlx.ErrNotFound`；`customized.tpl` 当前为空，已有自定义文件仍受 R4 保护。
- 有缓存连接不等于业务查询自动命中缓存：下表查询实际走 NoCache。此归档不保证生成每个唯一键的 key 常量，实际产物逐项核验后才能引用。

## go-lib v0.13.14 实际 API

已读本机模块缓存 `github.com/your-org/go-libs/go-lib@v0.13.14/model/base_model.go`。目标项目若锁定其它版本，重新核对（R3），不自动升级。

| 方法 / 参数顺序 | 返回 / 行为 |
|---|---|
| `GetRowCtx(ctx, where, fields *[]string, orderBy string, resp any)` | `(any, error)`；成功返回 resp，未命中 `(nil, ErrNotFound)`，**不是 found bool**。旧 `GetRow` 同语义但使用 Background |
| `GetCtx(ctx, id any, resp any)` | `(any, error)`；同样用 ErrNotFound，不依靠返回的 any 做业务断言 |
| `ExistsByWhereCtx(ctx, where)` | `(bool, error)`；调用 CountCtx，零条为 `(false, nil)` |
| `InsertCtx(ctx, data any, fields *[]string)` | `(sql.Result, error)`；第二参不是 session，走 ExecNoCacheCtx |
| `GetsByWhereWithOrderByCtx(ctx, where, fields, orderBy, resp)` | `(any, error)`；无分页上限，无 `GetRows` API |
| `GetsByWhereLimitWithOrderByCtx(ctx, where, fields, orderBy, limit int64, offset int64, resp)` | `(any, error)`；支持明确 limit/offset |
| `GetListCtx(ctx, where, orderBy, page uint64, pageSize uint64, fields, listData)` | `(*model.List, error)`；有 LIMIT，但内部调用 **Count(where)**，count 使用 Background；pageSize 未校验，offset 乘法未防溢出 |
| `CountCtx(ctx, where)` | `(uint64, error)`；下面分页示例用它配合 limit 查询保持 ctx |
| `UpdateByWhereCtx(ctx, data any, fields *[]string, where, keys ...string)` | `(sql.Result, error)`；**data 在 where 前**；keys 为失效缓存 key，不是 session |
| `UpdateCtx(ctx, data, fields, id uint64, keys...)` | 按主键更新；有符号 ID 不能未经值域校验转换 |
| `WithSession(session sqlx.Session)` | `*model.BaseModel`；新建实例，不修改接收者；不是 custom Model，也不复制任意运行时多表/分片配置 |

普通更新/条件更新可用 BaseModel（也有 `UpdateByWhereModeCtx` 算术模式），不要把表达式字符串塞进 RowData 当 SQL。只有已核实 API 不能完整表达的场景才用 Model 内参数化 SQL（R10）。`Delete*` 是物理删除，不用于业务软删除；数据库语义见主 SKILL 的契约语法与业务门禁。

## 自定义查询、新增、软删除与有界分页

**依赖片段，不是独立工程**：放入真实 `xxx_model.go`，依赖 goctl 生成的 `xxxModel/defaultXxxModel/newXxxModel/Xxx`。此局部示例假定 DDL 已确认 `key/name/status/is_deleted`；表基础列是 `id BIGINT UNSIGNED AUTO_INCREMENT`、`ctime/utime INT` Unix 秒；真实 goctl 生成实体的 `Id` 为 `uint64`，`Ctime/Utime/Status` 为 `int64`。查询与分页 `Items []*Xxx` 保留原生 `uint64` ID，不改写 `_gen.go`。已确认 REST/RPC DTO 的 `Id int64` 在 handler 边界按 `1..math.MaxInt64` 校验后转换，0/超界返回固定 Internal，不改 DTO/proto。`Add` 的 `sql.Result.LastInsertId()` 返回 `int64`，保留正数校验与原返回类型；`SoftDelete(ctx, id int64)` 已正数校验，条件更新传参兼容该 unsigned 列，不需强转。不要据示例改目标项目类型。`is_deleted=0/1` 是此块的独立删除标记，`status=0/1` 仅表示禁用/开启，禁用不等于删除。若项目用明确删除状态，按契约替换所有读取/列表/count/更新条件，不额外增加列。

```go
package model

import (
	"context"
	"errors"
	"math"

	"github.com/go-sql-driver/mysql"
	"github.com/zeromicro/go-zero/core/stores/cache"
	"github.com/zeromicro/go-zero/core/stores/sqlx"
	basemodel "github.com/your-org/go-libs/go-lib/model"
)

var _ XxxModel = (*customXxxModel)(nil)

var ErrInvalidModelInput = errors.New("invalid model input")
var ErrUnexpectedResult = errors.New("unexpected database result")

type XxxModel interface {
	xxxModel
	GetByKey(ctx context.Context, key string) (*Xxx, error)
	GetByStatus(ctx context.Context, status int64) ([]*Xxx, error)
	ExistsByKey(ctx context.Context, key string) (bool, error)
	Add(ctx context.Context, data *AddXxxData) (int64, error)
	ListByStatus(ctx context.Context, status int64, page, pageSize uint64) (*XxxPage, error)
	SoftDelete(ctx context.Context, id int64) error
}

type customXxxModel struct {
	*defaultXxxModel
}

type AddXxxData struct {
	Name      string `db:"name"`
	Key       string `db:"key"`
	Status    int64  `db:"status"`
	IsDeleted int64  `db:"is_deleted"`
	Utime     int64  `db:"utime"`
}

type XxxPage struct {
	Items    []*Xxx
	Total    uint64
	Page     uint64
	PageSize uint64
}

func NewXxxModel(conn sqlx.SqlConn, c cache.CacheConf, opts ...cache.Option) XxxModel {
	return &customXxxModel{defaultXxxModel: newXxxModel(conn, c, opts...)}
}

func (c *customXxxModel) GetByKey(ctx context.Context, key string) (*Xxx, error) {
	if key == "" {
		return nil, ErrInvalidModelInput
	}
	row := &Xxx{}
	_, err := c.GetRowCtx(ctx, basemodel.Where{"key": key, "is_deleted": 0}, nil, "", row)
	if err != nil {
		return nil, err // 包括 ErrNotFound，不能返回零值实体假装查到
	}
	return row, nil
}

func (c *customXxxModel) ExistsByKey(ctx context.Context, key string) (bool, error) {
	if key == "" {
		return false, ErrInvalidModelInput
	}
	// 示例 uk_key(key) 占用全部记录：包含禁用和软删除记录。
	// 若实际唯一索引作用域不同，按索引精确调整；不能复用只查有效记录的方法。
	return c.ExistsByWhereCtx(ctx, basemodel.Where{"key": key})
}

func (c *customXxxModel) GetByStatus(ctx context.Context, status int64) ([]*Xxx, error) {
	// 本示例仅取首个有界窗口，不声称返回全部；完整列表使用 ListByStatus。
	page, err := c.ListByStatus(ctx, status, 1, 100)
	if err != nil {
		return nil, err
	}
	return page.Items, nil
}

func (c *customXxxModel) ListByStatus(ctx context.Context, status int64, page, pageSize uint64) (*XxxPage, error) {
	// 100 是示例局部预算，按已确认项目预算替换，不静默截断。
	if (status != 0 && status != 1) || page == 0 || pageSize == 0 || pageSize > 100 {
		return nil, ErrInvalidModelInput
	}
	if page-1 > uint64(math.MaxInt64)/pageSize {
		return nil, ErrInvalidModelInput
	}
	offset := int64((page - 1) * pageSize)
	where := basemodel.Where{"status": status, "is_deleted": 0}
	items := make([]*Xxx, 0)
	_, err := c.GetsByWhereLimitWithOrderByCtx(ctx, where, nil, "`id` DESC", int64(pageSize), offset, &items)
	if err != nil {
		return nil, err
	}
	total, err := c.CountCtx(ctx, where)
	if err != nil {
		return nil, err
	}
	return &XxxPage{Items: items, Total: total, Page: page, PageSize: pageSize}, nil
}

func (c *customXxxModel) Add(ctx context.Context, data *AddXxxData) (int64, error) {
	if data == nil || data.Key == "" || (data.Status != 0 && data.Status != 1) || data.IsDeleted != 0 {
		return 0, ErrInvalidModelInput
	}
	result, err := c.InsertCtx(ctx, data, nil)
	if err != nil {
		return 0, err // 保留 MySQL 错误链，Logic 可用 IsDuplicateKey 识别竞争
	}
	if result == nil {
		return 0, ErrUnexpectedResult
	}
	id, err := result.LastInsertId()
	if err != nil {
		return 0, err
	}
	if id <= 0 {
		return 0, ErrUnexpectedResult
	}
	return id, nil
}

func IsDuplicateKey(err error) bool {
	var mysqlErr *mysql.MySQLError
	return errors.As(err, &mysqlErr) && mysqlErr != nil && mysqlErr.Number == 1062
}

func (c *customXxxModel) SoftDelete(ctx context.Context, id int64) error {
	if id <= 0 {
		return ErrInvalidModelInput
	}
	data := basemodel.RowData{"is_deleted": int64(1)}
	result, err := c.UpdateByWhereCtx(ctx, data, nil, basemodel.Where{"id": id, "is_deleted": 0})
	if err != nil {
		return err
	}
	if result == nil {
		return ErrUnexpectedResult
	}
	n, err := result.RowsAffected()
	if err != nil {
		return err
	}
	if n != 1 {
		return basemodel.ErrNotFound
	}
	return nil
}
```

- `NewBaseModel` 默认启用系统时间：InsertCtx 在字段缺省时补 `ctime`，**不自动补 utime**；本例 Add 显式包含 Utime（此示例允许初始 0），也可按项目约定传创建时间。更新缺省时补 `utime`，不修改 `ctime`。传整个含零值 Ctime 的实体会把 0 当显式值，不会补时间。
- `mysql` 为本机锁定依赖已有驱动（v1.10.0），无需新依赖或解析错误文本。预查不能消除唯一索引竞争；Handler 示例展示预查故障停止与插入 1062 分流。
- limit/count 使用相同删除/状态条件且传播同一 ctx；两次查询不是快照一致性保证，有此要求时另选 Model 事务方案。排序/列名是 Model 内固定值，不传用户 SQL 字符串。
- 此块只使用 NoCache 查询/插入；SoftDelete 未传 keys，因为此示例无已定义缓存 key。若项目另有缓存读路径，增加实际 key 失效及提交后补偿，不把空 keys 当成完整缓存方案。CachedConn.ExecCtx 在 DB 成功而删缓存失败时可返回 `(result, error)`，不能据此宣称数据回滚。

### App 表的局部适配

原 App 字段参考保留为数据来源提示：`Id/PlatformId/Tag/Name/Key/Secret/ServiceName/ExpireTime/TokenAuthType/CallbackUrl/TestCallbackUrl/RequestRate/RequestBurst/Status/Breaker/Utime/Ctime`；不是目标项目事实或生成实体副本。`Secret` 不进入响应/SQL日志。旧示例的 status 0/1 仅禁用/开启，不能冒充完整删除状态；先确认独立删除列或明确删除状态再采用读取过滤。

仅在实际 App DDL/契约匹配时复用上面的局部方法：`GetByKey(ctx, key)`、`GetByTag(ctx, tag)` 用相同删除条件；需要“仅开启”的查询另加 `status=1`，名称明确其语义。`ExistsByKey(ctx, key)` 按实际唯一索引检查所有占用记录，包含禁用记录；`Add(ctx, *AddAppData)` 的字段逐项来自契约，不强制新增 Tag/Secret/Status。不要把这些方法与非 App 项目绑定。GetByTag 可复用 GetByKey 的 GetRowCtx 错误分支，不再抄一套 `_gen`。

## Model 内事务：条件扣减、目标上限与提交后失效

**可选依赖片段**：只适用于已确认的 `account` 表，`balance BIGINT` 是非负整数单位，`is_deleted=0/1`，ID 值域限正 int64，ctime/utime 为 INT 秒。实际金额单位、租户条件、锁顺序/死锁重试、幂等与审计另按业务证据设计，本例不承诺完整支付实现。此 SQL 示例需要同时表达余额下限、目标上限、两步 RowsAffected 与时间戳；不用未经核实的 Base 表达式组合。

`customAccountModel` 保存构造时的 `sqlx.SqlConn`；go-lib 的 `BaseModel.Conn` 未由 NewBaseModel 初始化，不能依赖它。Logic 只调用 `AccountModel.Transfer(ctx, from, to, amount)`，不访问 `l.svcCtx.DB`。事务内简单 Base 查询可用局部 `txModel := c.WithSession(session)`；本例直接 `session.ExecCtx`，不替换共享模型的 BaseModel，也不在事务内做缓存读/失效。

```go
package model

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"math"
	"time"

	"github.com/zeromicro/go-zero/core/stores/cache"
	"github.com/zeromicro/go-zero/core/stores/sqlx"
)

// 示例适配契约，不是 SDK 已有接口。实现只处理缓存，不发起业务写入。
type AccountCacheInvalidator interface {
	Invalidate(ctx context.Context, ids ...int64) error
}

type TransferResult struct {
	Committed  bool
	CacheError error // DB 已提交后的失效错误，不伪装成事务回滚
}

type AccountModel interface {
	accountModel
	Transfer(ctx context.Context, from, to, amount int64) (*TransferResult, error)
}

type customAccountModel struct {
	*defaultAccountModel
	conn        sqlx.SqlConn
	invalidator AccountCacheInvalidator // 项目存在缓存读路径时提供实现
}

func NewAccountModel(conn sqlx.SqlConn, c cache.CacheConf, invalidator AccountCacheInvalidator, opts ...cache.Option) AccountModel {
	return &customAccountModel{defaultAccountModel: newAccountModel(conn, c, opts...), conn: conn, invalidator: invalidator}
}

func requireOne(result sql.Result) error {
	if result == nil {
		return errors.New("missing update result")
	}
	n, err := result.RowsAffected()
	if err != nil {
		return fmt.Errorf("rows affected: %w", err)
	}
	if n != 1 {
		return errors.New("conditional update did not affect exactly one row")
	}
	return nil
}

func (c *customAccountModel) Transfer(ctx context.Context, from, to, amount int64) (*TransferResult, error) {
	if from <= 0 || to <= 0 || from == to || amount <= 0 {
		return nil, errors.New("invalid transfer parameters")
	}
	now := time.Now().Unix()
	if now < 0 || now > math.MaxInt32 { // 本示例 INT 为有符号秒字段
		return nil, errors.New("timestamp out of column range")
	}
	err := c.conn.TransactCtx(ctx, func(ctx context.Context, session sqlx.Session) error {
		debit, err := session.ExecCtx(ctx,
			"UPDATE `account` SET `balance` = `balance` - ?, `utime` = ? WHERE `id` = ? AND `is_deleted` = 0 AND `balance` >= ?",
			amount, now, from, amount)
		if err != nil {
			return fmt.Errorf("debit failed: %w", err)
		}
		if err := requireOne(debit); err != nil {
			return fmt.Errorf("debit rejected: %w", err)
		}
		credit, err := session.ExecCtx(ctx,
			"UPDATE `account` SET `balance` = `balance` + ?, `utime` = ? WHERE `id` = ? AND `is_deleted` = 0 AND `balance` >= 0 AND `balance` <= ?",
			amount, now, to, int64(math.MaxInt64)-amount)
		if err != nil {
			return fmt.Errorf("credit failed: %w", err)
		}
		return requireOne(credit) // 目标零行/多行/RowsAffected 错误也使扣减回滚
	})
	if err != nil {
		return nil, err // 提交失败也从 TransactCtx 返回；不声称已提交
	}
	result := &TransferResult{Committed: true}
	if c.invalidator != nil {
		result.CacheError = c.invalidator.Invalidate(ctx, from, to)
	}
	return result, nil
}
```

两条 SQL 都保留 ctime，显式更新 utime，过滤软删除；amount 正数且来源/目标不同，扣减条件防负值，入账条件防有符号溢出。目标不合法/被删/余额越界时零行回滚。SQL 参数化，不包含凭据，不把原 SQL 或驱动错误全文直接对外输出（R8/R9/R13）。

提交后失效失败时 `Committed=true, CacheError!=nil`：调用方记录脱敏原因并触发已设计的补偿/告警，不自动重做转账，也不报“已回滚”。请求 ctx 取消可能造成失效失败；持久补偿或独立有界 ctx 由项目方案实现，不能用无界 Background 掩盖错误。nil invalidator 仅用于确认没有相关缓存读路径的工程。

## 交给后续模板维护者的契约

- testing：Mock 同步所有自定义方法的首参 ctx；覆盖 ErrNotFound 与 `(false,nil)` 区别、nil result、分页 0/超上限/offset 溢出、停用键占用及包装的 MySQL 1062、软删除过滤、事务两步零行/错误回滚、目标上限、提交后失效错误。
- config/svc：构造器与配置成套；只有选事务块才装配 AccountModel 的 conn/invalidator，不凭示例给 ServiceContext 加 DB。Xxx 常规构造器仍为 `NewXxxModel(conn, CacheRedis, opts...)`。
- errors：调用方保留内部错误链；重复键、未找到、数据库失败分流；已提交/缓存失败不能映射为“数据已回滚”。RPC SDK 签名与传输边界见 [handler](handler.md)。
