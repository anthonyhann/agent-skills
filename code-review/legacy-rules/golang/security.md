# Golang 安全规范

## GO-SEC-001: SQL 注入防护

**规则描述**: 在执行 SQL 语句时,应避免通过字符串拼接将参数与 SQL 语句合并,以降低潜在的 SQL 注入风险。在处理参数查询时,强烈建议使用预编译 SQL 语句的技术或者采用 ORM 框架。

**检查要点**:
- ❌ 使用 `fmt.Sprintf` 拼接 SQL 参数
- ❌ 使用字符串拼接构造 SQL
- ✅ 使用预编译语句 (placeholder `?`)
- ✅ 使用 ORM 框架的安全 API

**严重级别**: 🔴 Critical (高危安全漏洞)

**正例**:
```go
import "github.com/your-org/go-libs/go-lib/model"

func GetByKeySourceMerchantId(appKey string, sourceId string, merchantId int64) (token *Token, err error) {
    token = &Token{}
    _, err = c.GetRow(model.Where{
        "app_key":     appKey,
        "source_id":   sourceId,
        "merchant_id": merchantId,
    }, nil, "", token)
    return token, err
}
```

**反例**:
```go
import (
    "database/sql"
    "fmt"
    "net/http"
)

func handler(db *sql.DB, req *http.Request) {
    // ❌ fmt.Sprintf 拼接参数导致SQL注入风险
    q := fmt.Sprintf("SELECT ITEM,PRICE FROM PRODUCT WHERE ITEM_CATEGORY='%s' ORDER BY PRICE",
        req.URL.Query()["category"])
    db.Query(q)
}
```

**攻击示例**:
```
category=' OR '1'='1
结果 SQL: SELECT ITEM,PRICE FROM PRODUCT WHERE ITEM_CATEGORY='' OR '1'='1' ORDER BY PRICE
→ 绕过分类过滤,返回所有商品
```

---

## GO-SEC-002: 通讯安全

**规则描述**:
- 避免使用未加密的协议进行通信,比如: HTTP、FTP、WebSocket,推荐 HTTPS、SFTP、WSS
- 避免在代码中使用固定的 IP 地址标识服务地址
- 发起网络请求并且请求地址由外部提供时,应当对请求目的地址进行安全检查

**检查要点**:
- ❌ 使用 HTTP 而非 HTTPS
- ❌ 硬编码 IP 地址
- ❌ 未验证外部提供的 URL
- ❌ 允许访问内网地址 (SSRF 风险)
- ✅ 强制使用 HTTPS
- ✅ 验证目标域名白名单
- ✅ 禁止访问私有 IP 段

**严重级别**: 🔴 Critical

**正例**:
```go
func CallAPI(url string) error {
    // ✅ 验证 URL 是否为 HTTPS
    if !strings.HasPrefix(url, "https://") {
        return fmt.Errorf("only HTTPS is allowed")
    }
    
    // ✅ 验证域名白名单
    if !isAllowedDomain(url) {
        return fmt.Errorf("domain not in whitelist")
    }
    
    // ✅ 禁止访问私有地址段
    if isPrivateIP(url) {
        return fmt.Errorf("private IP not allowed")
    }
    
    resp, err := http.Get(url)
    // 处理响应
    return err
}

func isPrivateIP(urlStr string) bool {
    u, err := url.Parse(urlStr)
    if err != nil {
        return false
    }
    
    ip := net.ParseIP(u.Hostname())
    if ip == nil {
        return false
    }
    
    // 检查是否为私有 IP 段
    return ip.IsPrivate() || ip.IsLoopback()
}
```

**反例**:
```go
// ❌ 使用 HTTP,未加密
func CallAPI(url string) error {
    resp, err := http.Get(url) // 使用 HTTP,不安全
    return err
}

// ❌ 硬编码 IP 地址
func CallAPI() error {
    url := "http://203.0.113.15:8080/api" // 硬编码 IP
    resp, err := http.Get(url)
    return err
}

// ❌ 未验证外部提供的 URL (SSRF 漏洞)
func CallAPI(userProvidedURL string) error {
    resp, err := http.Get(userProvidedURL) // 可能被 SSRF 攻击
    return err
}
```

**SSRF 攻击示例**:
```
userProvidedURL = "http://169.254.169.254/latest/meta-data/"
→ 攻击者可以访问云服务器元数据,窃取凭证
```

---

## GO-SEC-003: 敏感信息保护

**规则描述**:
- 禁止在源码硬编码认证凭据类信息,如私钥、密码、API 密钥、签名私钥等
- 个人敏感信息需脱敏后展示

**检查要点**:
- ❌ 硬编码 API Key、密码、token
- ❌ 敏感信息未脱敏直接展示
- ❌ 日志中记录敏感信息
- ✅ 使用环境变量或配置中心
- ✅ 敏感信息脱敏后展示
- ✅ 日志中不记录密码、token

**严重级别**: 🔴 Critical

**正例**:
```go
import "os"

// ✅ 使用环境变量
func GetAPIKey() string {
    return os.Getenv("API_KEY") // 从环境变量获取
}

// ✅ 敏感信息脱敏
func MaskPhone(phone string) string {
    if len(phone) != 11 {
        return phone
    }
    return phone[:3] + "******" + phone[9:] // 隐藏中间6位
}

func MaskIDCard(idCard string) string {
    if len(idCard) < 2 {
        return idCard
    }
    return idCard[:1] + strings.Repeat("*", len(idCard)-2) + idCard[len(idCard)-1:]
}
```

**反例**:
```go
// ❌ 硬编码密钥
const API_KEY = "***" // 示例占位，禁止硬编码真实密钥

func GetAPIKey() string {
    return API_KEY
}

// ❌ 未脱敏展示敏感信息
func DisplayUserInfo(user *User) {
    fmt.Printf("Phone: %s\n", user.Phone)      // 未脱敏
    fmt.Printf("IDCard: %s\n", user.IDCard)     // 未脱敏
    fmt.Printf("BankCard: %s\n", user.BankCard) // 未脱敏
}
```

---

## GO-SEC-004: 加密算法选择

**规则描述**: 不使用弱密码算法,推荐使用安全的加密算法。

**算法对照表**:

| 算法类型 | 推荐使用 | 不推荐使用 |
|---------|---------|-----------|
| 对称加密 | AES, ChaCha20, SM4 | DES, 3DES, RC4 |
| 非对称加密 | RSA (≥2048位), ECC, Ed25519, SM2 | RSA (<2048位) |
| HMAC | HMAC-SHA256, HMAC-SHA3 | HMAC-MD5, HMAC-SHA1 |
| 哈希算法 | SHA-256, SHA-3, BLAKE2, SM3 | MD5, SHA-1 |

**检查要点**:
- ❌ 使用 MD5、SHA-1 进行加密
- ❌ 使用 DES、3DES 对称加密
- ❌ RSA 密钥长度小于 2048 位
- ✅ 使用 AES-256 对称加密
- ✅ 使用 SHA-256 哈希
- ✅ 使用 HMAC-SHA256 签名

**严重级别**: 🔴 Critical

**正例**:
```go
import (
    "crypto/aes"
    "crypto/cipher"
    "crypto/hmac"
    "crypto/sha256"
    "crypto/rand"
)

// ✅ 使用 AES 加密
func EncryptAES(plaintext []byte, key []byte) ([]byte, error) {
    block, err := aes.NewCipher(key)
    if err != nil {
        return nil, err
    }
    // 加密逻辑
    return ciphertext, nil
}

// ✅ 使用 HMAC-SHA256
func GenerateHMAC(data []byte, key []byte) []byte {
    h := hmac.New(sha256.New, key)
    h.Write(data)
    return h.Sum(nil)
}
```

**反例**:
```go
import (
    "crypto/md5"
    "crypto/sha1"
    "crypto/des"
)

// ❌ 使用弱加密算法
func EncryptDES(plaintext []byte, key []byte) ([]byte, error) {
    block, err := des.NewCipher(key) // DES 不安全
    // ...
}

// ❌ 使用弱哈希算法
func HashMD5(data []byte) []byte {
    h := md5.New() // MD5 不安全
    h.Write(data)
    return h.Sum(nil)
}
```

---

## GO-SEC-005: 接口安全

**规则描述**: 对外开放的 HTTP 接口必须要有合理认证和权限控制。

**检查要点**:
- ❌ 公开 API 无认证
- ❌ 无权限控制
- ❌ token 未验证有效性
- ✅ 使用认证中间件
- ✅ 验证 token 有效性
- ✅ 检查用户权限

**严重级别**: 🔴 Critical

**正例**:
```go
func AuthMiddleware(next http.HandlerFunc) http.HandlerFunc {
    return func(w http.ResponseWriter, r *http.Request) {
        token := r.Header.Get("Authorization")
        if token == "" {
            http.Error(w, "Unauthorized", http.StatusUnauthorized)
            return
        }
        
        // ✅ 验证 token
        if !validateToken(token) {
            http.Error(w, "Forbidden", http.StatusForbidden)
            return
        }
        
        next(w, r)
    }
}

func ProtectedHandler(w http.ResponseWriter, r *http.Request) {
    // 需要认证的业务逻辑
}
```

**反例**:
```go
// ❌ 没有认证和权限控制
func PublicAPI(w http.ResponseWriter, r *http.Request) {
    // 任何人都可以访问,没有认证
    // 可能泄露敏感数据
    data := getSensitiveData()
    json.NewEncoder(w).Encode(data)
}
```

---

## GO-SEC-006: 类型安全规范

**规则描述**:
- 必须使用 comma, ok 模式进行类型断言
- 指针访问前必须校验 nil

**检查要点**:
- ❌ 强制类型转换 `data.(string)`
- ❌ 未检查指针是否为 nil
- ✅ 使用 `if val, ok := data.(string); ok`
- ✅ 指针访问前检查 nil

**严重级别**: 🔴 Critical (可能导致 panic)

**正例**:
```go
// ✅ 使用 comma, ok 模式
func processData(data interface{}) error {
    // 字符串类型断言
    if str, ok := data.(string); ok {
        return processString(str)
    }
    
    // 数字类型断言
    if num, ok := data.(int64); ok {
        return processNumber(num)
    }
    
    // map类型断言
    if m, ok := data.(map[string]interface{}); ok {
        return processMap(m)
    }
    return xerr.NewErrCodeMsg(consts.InvalidReq, "不支持的数据类型")
}

// ✅ 指针访问前校验
func processOrder(order *Order) error {
    if order == nil {
        return xerr.NewErrCodeMsg(consts.ParamIsEmpty, "订单信息为空")
    }
    
    if len(order.Items) == 0 {
        return xerr.NewErrCodeMsg(consts.ParamIsEmpty, "订单项为空")
    }
    
    total := order.Items[0].Price
    return nil
}
```

**反例**:
```go
// ❌ 强制类型转换,可能导致 panic
func processData(data interface{}) {
    value := data.(string) // 如果类型不匹配会 panic
    processString(value)
}

// ❌ 直接访问可能为 nil 的指针
func processOrder(order *Order) {
    total := order.Items[0].Price // 可能 panic
}
```

---

## GO-SEC-007: 输入验证

**规则描述**: 所有外部输入必须进行验证,包括参数范围、格式、长度等。

**检查要点**:
- ❌ 未验证参数范围
- ❌ 未验证参数格式
- ❌ 未限制输入长度
- ✅ 验证参数有效性
- ✅ 使用白名单验证
- ✅ 限制输入长度

**严重级别**: 🔴 Critical

**正例**:
```go
func CreateUser(req *CreateUserReq) error {
    // ✅ 验证必填字段
    if req.Name == "" {
        return xerr.NewErrCodeMsg(consts.ParamIsEmpty, "用户名不能为空")
    }
    
    // ✅ 验证字段长度
    if len(req.Name) > 50 {
        return xerr.NewErrCodeMsg(consts.InvalidReq, "用户名长度不能超过50字符")
    }
    
    // ✅ 验证字段格式
    if !isValidEmail(req.Email) {
        return xerr.NewErrCodeMsg(consts.InvalidReq, "邮箱格式不正确")
    }
    
    // ✅ 验证参数范围
    if req.Age < 0 || req.Age > 150 {
        return xerr.NewErrCodeMsg(consts.InvalidReq, "年龄必须在0-150之间")
    }
    
    return nil
}
```

**反例**:
```go
func CreateUser(req *CreateUserReq) error {
    // ❌ 未验证输入,直接使用
    user := &User{
        Name:  req.Name,  // 可能为空或过长
        Email: req.Email, // 可能格式错误
        Age:   req.Age,   // 可能为负数
    }
    return db.Insert(user)
}
```

---

## GO-SEC-008: InsecureSkipVerify 禁止

**规则描述**: 禁止在生产代码中设置 `tls.Config{InsecureSkipVerify: true}`，这会跳过 TLS 证书验证，使通信可被中间人攻击。

**检查要点**:
- ❌ `InsecureSkipVerify: true`
- ❌ 自定义 `VerifyConnection` 或 `VerifyPeerCertificate` 直接返回 nil
- ✅ 使用默认 TLS 配置（自动验证证书）
- ✅ 开发环境需要时通过环境变量控制，并有明确注释

**严重级别**: 🔴 Critical (中间人攻击)

**正例**:
```go
// 生产环境：使用默认 TLS 配置
client := &http.Client{
    Transport: &http.Transport{
        TLSClientConfig: &tls.Config{
            // 不设置 InsecureSkipVerify，默认验证证书
        },
    },
}
```

**反例**:
```go
client := &http.Client{
    Transport: &http.Transport{
        TLSClientConfig: &tls.Config{
            InsecureSkipVerify: true, // ❌ 跳过证书验证
        },
    },
}
```

---

## GO-SEC-009: Context 超时控制

**规则描述**: 所有外部调用（HTTP/RPC/DB）必须通过 `context.Context` 设置超时，防止请求永久阻塞。

**检查要点**:
- ❌ HTTP 请求未设置超时
- ❌ RPC 调用使用 `context.Background()` 无超时
- ❌ 数据库查询无 ctx 传递
- ✅ `context.WithTimeout(ctx, timeout)` 设置超时
- ✅ `context.WithCancel(ctx)` 配合信号处理
- ✅ `defer cancel()` 确保释放资源

**严重级别**: 🔴 Critical (资源泄漏/雪崩)

**正例**:
```go
func CallAPI(ctx context.Context, url string) ([]byte, error) {
    ctx, cancel := context.WithTimeout(ctx, 5*time.Second)
    defer cancel()

    req, err := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)
    if err != nil {
        return nil, fmt.Errorf("create request: %w", err)
    }

    resp, err := http.DefaultClient.Do(req)
    if err != nil {
        return nil, fmt.Errorf("call api: %w", err)
    }
    defer resp.Body.Close()

    return io.ReadAll(resp.Body)
}
```

**反例**:
```go
func CallAPI(url string) ([]byte, error) {
    resp, err := http.Get(url) // ❌ 无超时控制，可能永久阻塞
    if err != nil {
        return nil, err
    }
    defer resp.Body.Close()
    return io.ReadAll(resp.Body)
}
```

---

## GO-SEC-010: 命令注入防护

**规则描述**: 禁止将用户输入直接拼接到 `os/exec` 命令参数中，必须使用参数列表传递。

**检查要点**:
- ❌ `exec.Command("sh", "-c", userInput)` 命令注入
- ❌ `exec.Command(fmt.Sprintf("convert %s ...", userFile))`
- ✅ `exec.Command("convert", userFile, "...")` 参数列表
- ✅ 使用 `filepath.Base()` 限制文件名
- ✅ 白名单校验用户输入

**严重级别**: 🔴 Critical (命令注入)

**正例**:
```go
func ConvertImage(filename string) error {
    // 限制文件名，去除路径
    safeName := filepath.Base(filename)
    
    // 使用参数列表，不通过 shell 解析
    cmd := exec.Command("convert", safeName, "output.png")
    return cmd.Run()
}
```

**反例**:
```go
func ConvertImage(filename string) error {
    // ❌ 通过 shell 解析用户输入，可注入任意命令
    cmd := exec.Command("sh", "-c", fmt.Sprintf("convert %s output.png", filename))
    return cmd.Run()
}
```

**攻击示例**:
```
filename = "test.png; rm -rf /"
实际执行: convert test.png; rm -rf / output.png
```

---

## GO-SEC-011: 安全扫描工具

**规则描述**: Go 项目应集成安全扫描工具，在 CI 和审查中自动检测已知漏洞。

**推荐工具与命令**:
```bash
# 静态安全分析
gosec ./...

# 已知漏洞检测
govulncheck ./...

# 综合代码检查（含安全规则）
golangci-lint run

# 竞态检测
go test -race ./...
```

**检查要点**:
- ❌ 项目未集成任何安全扫描工具
- ❌ CI 中未运行 `govulncheck`
- ✅ CI 中集成 `gosec` 和 `govulncheck`
- ✅ 审查前运行 `golangci-lint`

**严重级别**: 🟡 Suggestion

---

## 安全检查清单

在代码审查时,按以下清单逐项检查:

### SQL 注入
- [ ] 未使用字符串拼接构造 SQL
- [ ] 使用预编译语句或 ORM
- [ ] 动态表名/列名使用白名单验证

### 网络安全
- [ ] 强制使用 HTTPS
- [ ] 未硬编码 IP 地址
- [ ] 外部 URL 经过白名单验证
- [ ] 禁止访问内网地址 (SSRF 防护)

### 敏感信息
- [ ] 未硬编码密钥/密码/token
- [ ] 敏感信息已脱敏展示
- [ ] 日志中未记录敏感信息

### 加密算法
- [ ] 未使用弱加密算法 (MD5/DES/SHA-1)
- [ ] 使用推荐的安全算法
- [ ] RSA 密钥长度 ≥ 2048 位

### 接口安全
- [ ] 公开接口有认证
- [ ] 有权限控制
- [ ] Token 验证有效性

### 类型安全
- [ ] 类型断言使用 comma-ok 模式
- [ ] 指针访问前检查 nil
- [ ] 避免 panic 导致服务崩溃

### 输入验证
- [ ] 验证必填字段
- [ ] 验证字段格式
- [ ] 验证参数范围
- [ ] 限制输入长度

### TLS 安全
- [ ] 未使用 `InsecureSkipVerify: true`
- [ ] 使用 HTTPS 而非 HTTP

### 超时控制
- [ ] 外部调用通过 ctx 设置超时
- [ ] `defer cancel()` 确保释放

### 命令执行
- [ ] 不使用 `sh -c` + 用户输入
- [ ] `os/exec` 使用参数列表传递

### 安全扫描
- [ ] 集成 `gosec` 或 `govulncheck`
- [ ] CI 中运行安全扫描

---

## 审查报告示例

```markdown
### 违反 GO-SEC-001: SQL 注入漏洞

**位置**: `service/api/logic/user.go:89`

**问题**: 使用 `fmt.Sprintf` 拼接 SQL 参数,存在 SQL 注入风险。

**当前代码**:
```go
query := fmt.Sprintf("SELECT * FROM users WHERE status = '%s'", req.Status)
users, err := db.Query(query)
```

**风险影响**: 
- 攻击者可以构造恶意 status 参数绕过查询条件
- 示例攻击: `status=' OR '1'='1` 可以查询所有用户
- **严重级别: 🔴 Critical**

**修复建议**:
```go
users, err := l.svcCtx.UserModel.Find(l.ctx, model.Where{
    "status": req.Status,
})
```

**参考**: 规则 GO-SEC-001
```
