# Golang 命名规范

## GO-NAME-001: 包命名规范

**规则描述**: 包名称使用小写字母,尽量使用单个词语。多词可以使用下划线连接,不要使用大写字母,不要驼峰。避免使用常见的局部变量名作为包名,包名不要简写。

**检查要点**:
- ❌ 包名使用驼峰命名 (httpServer)
- ❌ 包名过度简写 (us, err, util)
- ❌ 包名使用通用词 (data, common, base)
- ✅ 使用小写字母和下划线
- ✅ 包名具有明确含义

**正例**:
```go
import "github.com/your-org/go-libs/go-lib/net/http_server"
import "project-test/user_status/http_error"
```

**反例**:
```go
import "github.com/your-org/go-libs/go-lib/net/httpServer"  // 驼峰
import "project-test/us/error"  // 过度简写
```

---

## GO-NAME-002: 文件命名规范

**规则描述**: 文件名使用小写字母,使用下划线分割单词。

**检查要点**:
- ❌ 文件名使用驼峰 (httpServer.go)
- ❌ 文件名使用大写字母开头
- ✅ 使用小写字母和下划线
- ✅ 测试文件使用 `_test.go` 后缀

**正例**:
```
http_server.go
user_handler.go
order_logic_test.go
```

**反例**:
```
httpServer.go
UserHandler.go
orderLogicTest.go
```

---

## GO-NAME-003: 函数命名规范

**规则描述**:
- 公有函数首字母大写,私有函数首字母小写
- 函数名必须准确表达业务意图、核心动作和对象
- 优先使用清晰动词 + 业务名词组合,保证语义化和可读性
- 自定义方法名不应包含所属 package 名字

**检查要点**:
- ❌ 使用含义模糊的函数名,如 `doTask`、`handle`、`processData`、`func1`
- ❌ 名称过度缩写,如 `calcAmt`、`updOrd`
- ❌ 函数名与真实行为不一致 (如函数名为 `Get` 实际执行删除)
- ❌ 方法名包含包名 (如 `ParseYAMLConfig` 在 `yamlconfig` 包中)
- ✅ 使用统一的动词前缀约定 (`Create/Add`、`Update`、`Get/List`、`Delete`)
- ✅ 命名可直接看出输入输出和副作用

**正例**:
```go
package order

func CreateDelivery(delivery *Delivery) error
func UpdateOrderStatus(orderID int64, status string) error
func GetOrderInfo(orderID int64) (*Order, error)
func ListDeliveriesByCourier(courierID int64) ([]*Delivery, error)
func DeleteOrder(orderID int64) error
func CalculatePayableAmount(order *Order) int64
```

**反例**:
```go
package order

func Do(delivery *Delivery) error                 // 含义不清
func Proc(o *Order) error                         // 过度缩写
func GetOrder(orderID int64) error                // 函数名与行为不匹配
func CalcAmt(o *Order) int64                      // 语义不完整
func HandleData(data []byte)                      // 无法看出处理目的
```

**方法名包含包名示例 (反例)**:
```go
package yamlconfig

func ParseYAMLConfig(input string) (*Config, error) // 包含包名
```

**修正 (正例)**:
```go
package yamlconfig

func Parse(input string) (*Config, error) // 不包含包名
```

---

## GO-NAME-004: 结构体命名规范

**规则描述**: 
- 请求结构体使用 `{Action}Req` 格式
- 响应结构体使用 `{Action}Resp` 格式
- 业务模型使用有意义的名词
- 避免使用 `Request`/`Response` 全称

**检查要点**:
- ❌ 使用 `OrderInfoRequest` 而非 `GetOrderInfoReq`
- ❌ 使用 `Response` 而非 `Resp`
- ✅ 请求用 `Req` 后缀
- ✅ 响应用 `Resp` 后缀

**正例**:
```go
type GetOrderInfoReq struct {
    OrderID int64 `json:"order_id"`
}

type GetOrderInfoResp struct {
    Order *Order `json:"order"`
}
```

**反例**:
```go
type OrderInfoRequest struct {
    OrderID int64 `json:"order_id"`
}

type OrderInfoResponse struct {
    Order *Order `json:"order"`
}
```

---

## GO-NAME-005: 变量命名规范

**规则描述**:
- 可导出类型使用大写驼峰式
- 非导出类型使用小写驼峰式
- ID 字段统一使用大写 `ID`
- 布尔变量使用 `is`、`has`、`can` 前缀
- 常量使用驼峰式命名,不使用全大写加下划线
- 首字母缩略词使用全大写或者全小写,而不是驼峰式

**检查要点**:
- ❌ ID 使用 `Id` 而非 `ID`
- ❌ 常量使用 `ORDER_NOT_EXIST` 而非 `OrderNotExist`
- ❌ 布尔变量缺少前缀 (如 `active` 而非 `isActive`)
- ❌ 缩略词使用驼峰 (如 `XmlApi` 而非 `XMLAPI`)
- ✅ ID 全大写
- ✅ 常量驼峰式
- ✅ 布尔变量有前缀
- ✅ 缩略词全大写或全小写

**正例**:
```go
const (
    OrderNotExist = "order_not_exist"
    MaxLength     = 100
)

var (
    OrderID       int64
    courierID     int64
    isActive      bool
    hasPermission bool
    canEdit       bool
    XMLAPI        string
    urlFormat     string
)
```

**反例**:
```go
const (
    ORDER_NOT_EXIST = "order_not_exist" // 应使用驼峰式
    MAX_LENGTH      = 100               // 应使用驼峰式
)

var (
    OrderId     int64        // ID 应大写
    CourierId   int64        // ID 应大写
    active      bool         // 布尔变量应有前缀
    permission  bool         // 布尔变量应有前缀
    edit        bool         // 布尔变量应有前缀
    XmlApi      string       // 缩略词应全大写或全小写
    UrlFormat   string       // 缩略词应全大写或全小写
)
```

---

## GO-NAME-006: 接收者命名规范

**规则描述**: 方法接受者避免使用 `this`、`self` 等通用名称,应该采用简短的 (1或2个字符) 并且能反映出结构体名的命名风格。同一接收者的命名保持一致。

**检查要点**:
- ❌ 使用 `this` 或 `self`
- ❌ 同一类型不同方法使用不同接收者名称
- ❌ 接收者名称过长
- ✅ 使用结构体名称的缩写 (1-2字符)
- ✅ 所有方法使用相同接收者名称

**正例**:
```go
type WhereClause struct {
    isMultiTable bool
}

func (wc *WhereClause) EnableMultiTable() *WhereClause {
    wc.isMultiTable = true
    return wc
}

func (wc *WhereClause) DisableMultiTable() *WhereClause {
    wc.isMultiTable = false
    return wc
}

type Client struct {
    name string
}

func (c *Client) GetName() string {
    return c.name
}

func (c *Client) SetName(name string) {
    c.name = name
}
```

**反例**:
```go
type WhereClause struct {
    isMultiTable bool
}

func (this *WhereClause) EnableMultiTable() *WhereClause { // 不要用 this
    this.isMultiTable = true
    return this
}

func (self *WhereClause) DisableMultiTable() *WhereClause { // 不一致
    self.isMultiTable = false
    return self
}
```

---

## GO-NAME-007: 注释规范

**规则描述**: 注释需要是完整的句子,使用被声明的名字作为开头,句号结尾。

**检查要点**:
- ❌ 注释不是完整句子
- ❌ 注释未以声明的名字开头
- ❌ 注释缺少句号
- ✅ 公有函数/类型必须有文档注释
- ✅ 复杂逻辑有解释注释

**正例**:
```go
// MaskSensitive 对敏感信息进行脱敏。
// 保留前4位和后4位,中间用星号替换。
//
// 示例:
//
//	MaskSensitive("1234567890") => "1234**7890"
//	MaskSensitive("123") => "***" (长度不足8位全部脱敏)
//
// 参数:
//   - s: 原始字符串
//
// 返回:
//   - string: 脱敏后的字符串
func MaskSensitive(s string) string {
    if len(s) <= 8 {
        return strings.Repeat("*", len(s))
    }
    prefix := s[:4]
    suffix := s[len(s)-4:]
    return prefix + "**" + suffix
}
```

**反例**:
```go
// 脱敏函数
func MaskSensitive(s string) string {
    // 处理逻辑
}
```

---

## 命名检查清单

在代码审查时,按以下清单逐项检查:

### 包级别
- [ ] 包名全小写,多词用下划线
- [ ] 包名不过度简写
- [ ] 包名避免通用词 (util, common, base)

### 文件级别
- [ ] 文件名全小写,多词用下划线
- [ ] 测试文件使用 `_test.go` 后缀

### 函数级别
- [ ] 公有函数首字母大写
- [ ] 私有函数首字母小写
- [ ] 函数名语义准确,使用清晰动词 + 业务名词
- [ ] 方法名不包含包名

### 结构体级别
- [ ] 请求使用 `Req` 后缀
- [ ] 响应使用 `Resp` 后缀
- [ ] 业务模型名词明确

### 变量级别
- [ ] ID 全大写
- [ ] 布尔变量有 is/has/can 前缀
- [ ] 常量使用驼峰式
- [ ] 缩略词全大写或全小写

### 接收者级别
- [ ] 不使用 this/self
- [ ] 使用结构体缩写 (1-2字符)
- [ ] 同一类型保持一致

### 注释级别
- [ ] 公有声明必须有文档注释
- [ ] 注释是完整句子
- [ ] 注释以声明名开头
- [ ] 注释有句号结尾

---

## 审查报告示例

```markdown
### 违反 GO-NAME-001: 包名使用驼峰

**位置**: `service/api/httpServer/server.go:1`

**问题**: 包名 `httpServer` 使用了驼峰命名,应该使用下划线分割。

**当前代码**:
```go
package httpServer
```

**建议修改**:
```go
package http_server
```

同时需要更新目录名: `httpServer/` → `http_server/`

**参考**: 规则 GO-NAME-001
```

```markdown
### 违反 GO-NAME-003: 查询方法命名不规范

**位置**: `service/api/model/delivery.go:45`

**问题**: 批量查询方法使用了 `GetDeliveryList`,应该使用 `Gets` 前缀。

**当前代码**:
```go
func GetDeliveryList(ids []int64) ([]*Delivery, error) {
    // ...
}
```

**建议修改**:
```go
func GetsDelivery(ids []int64) ([]*Delivery, error) {
    // ...
}
```

**参考**: 规则 GO-NAME-003
```
