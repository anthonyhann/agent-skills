# Entity 层示例模板（一 command 一 entity）

本文件只提供示例；规范以[工程规则](../SKILL.md#工程规则)为准，项目事实优先于示例。

规则引用：R15/R16/R19；入口见[按需资源](../SKILL.md#按需资源)。已确认契约优先于示例字段；路径按项目真实 module、门户与域目录适配。

> 适用：命令分发模式项目（`/:channel/:command` 统一入口 + `init()` 自注册 Command，如 open-api 三门户）。command 文件承载接口实现入口，entity 层承载接口入参/出参定义，两者是接口契约的代码落点（R15/R16/R19）。

## 目录与文件组织

```
service/api/<portal>/
├── commands/
│   └── <domain>/                  # 按 channel 域分包（如 account、app、debug）
│       ├── <action>_command.go    # 一个接口一个文件（R19），init() 内自注册 Command
│       │                          #   例：account/get_info → commands/account/get_info_command.go
│       └── ...                    #   域内其余命令逐个独立成文件
└── entity/
    └── <domain>/                  # 与 commands 同域分包（如 account、sms、captcha）
        ├── <command>_entity.go    # 一个 command 一个文件，与 command 同名对应（R16）
        │                          #   例：account/get_info → entity/account/get_info_entity.go
        ├── <domain>_entity.go     # 域内多 command 共用的公共结构（合并场景，唯一例外）
        └── ...
```

## 一接口一 command 文件（R19 正反样例）

**正面样板（account 域，一接口一文件）**：

```go
// commands/account/get_info_command.go —— account/get_info 接口的唯一实现入口。
package account

// GetInfoCommand 对应路由 account/get_info；init() 自注册，命令名与路由 command 段一致。
func init() {
	Register(&GetInfoCommand{}) // 注册入口以项目真实 CommandRegistry 为准
}
```

同域每个接口各成一个文件：`get_info_command.go`、`change_name_command.go`、`change_email_command.go`……entity 同名对应 `get_info_entity.go` 等。文件粒度与接口文档命令清单一一对应，评审可逐条对账。

**反面样例（app 域 `*_commands.go` 合并式，MAI-1315 实际教训）**：

```
commands/app_commands.go   ← ❌ app 域 21 个命令（get_app_list/create_app/view_app_secret/…）
                               全部合并进一个文件 + init() 里 21 次注册
app_commands_test.go       ← ❌ 每域仅 1 个合并测试文件，无法逐 command 验收
```

合并式的实际代价（MAI-1315 developer v2 交付复盘）：单文件数千行导致 review 与合并冲突成本激增；测试粒度崩塌，一域一测无法覆盖逐命令接口能力验收与 8 类边际场景；与接口文档 66 命令清单无法逐条对账，QA 终审也拦不住漏测。禁止新增 `*_commands.go` 合并式文件；存量合并文件按域拆回一接口一文件后再扩展。

## 局部适配说明

契约与文件组织见[工程规则](../SKILL.md#工程规则)（R15/R16/R19）。以下是命令分发模式的落点示例：

- `account/login` → `login_entity.go`（`LoginReq` / `LoginResp`）；`account/mobile_login` → `mobile_login_entity.go`（`MobileLoginReq` / `MobileLoginResp`）。
- 域公共文件 `<domain>_entity.go` 承载同结构、同场景的共用视图；本例 `AccountInfo` 供 `get_info` / 列表 / 详情使用，注释标出共用范围。
- **校验联动**：命令分发项目如已有 `BaseCommand.Validate()` 与中文 validator 适配，可使用其入口；先读真实实现确认解码与触发行为，不假设 go-zero 原生提供该方法。tag（`omitempty` / `numeric` / `len=11`）来自已确认契约。
- **包注释**：本例说明域定位、DB 列名 → 出参 json tag 映射、存量兼容约定。
- **存量兼容适配**：旧别名并存时用「存量兼容」注释识别，出新走新字段；重构时根据已确认契约规划字段，并说明弃用关系。
- entity 的局部职责是契约定义与轻量取值辅助方法；持久层和外部调用落在对应依赖层。

## 正例

```go
// Package account 提供 developer 门户 account channel 的请求/响应实体。
//
// 字段命名约定：DB 列 login_time/login_ip → 出参 last_login_time/last_login_ip。
// 兼容约定：存量请求字段名以别名并存，出新走新字段。
package account

// AccountInfo get_info / 列表 / 详情统一账号视图（多 command 共用，放域公共文件 account_entity.go）。
type AccountInfo struct {
	AccountId     int64    `json:"account_id"`
	Username      string   `json:"username"`
	Mobile        string   `json:"mobile"` // 脱敏输出
	Status        int64    `json:"status"`
	LastLoginTime int64    `json:"last_login_time"`
	LastLoginIp   string   `json:"last_login_ip"`
}

// LoginReq 登录字段示例（command: account/login）。account_name 是本例存量兼容字段。
type LoginReq struct {
	Mobile      string `json:"mobile,optional" validate:"omitempty,numeric,len=11"`
	AccountName string `json:"account_name,optional"` // 存量兼容
	Password    string `json:"password,optional"`
	SmsCode     string `json:"sms_code,optional" validate:"omitempty,numeric,len=6"`
}

// LoginResp 出参 token + account。
type LoginResp struct {
	Token   string       `json:"token"`
	Account *AccountInfo `json:"account,omitempty"`
}
```

`LoginReq`/`LoginResp` 落在 `entity/account/login_entity.go`；`AccountInfo` 落在 `entity/account/account_entity.go`（域公共文件）。本例没有 `pwd` 字段，不宣称存在该别名；是否保留任何别名由真实契约决定。Mobile 输出的脱敏由响应映射完成，json tag 不会自动脱敏（R13）。

## 存在性与组合校验：独立演示 DTO

以下不是 LoginReq 扩展，只演示解码/校验知识。目标接口字段与组合条件先按 R15/R16 确认。

```go
// 若契约要求“手机号+短信码”或密码至少一种，且使用 encoding/json：
type CredentialExample struct {
    Mobile   *string `json:"mobile,omitempty" validate:"omitempty,numeric,len=11"`
    SmsCode  *string `json:"sms_code,omitempty" validate:"omitempty,numeric,len=6"`
    Password *string `json:"password,omitempty" validate:"omitempty,min=8"`
}

// field tag 校验后再执行契约确认的组合校验；不把全部 optional 当作合法空请求。
func (r CredentialExample) ValidateCombination() error {
    sms := r.Mobile != nil && r.SmsCode != nil
    password := r.Password != nil
    if !sms && !password {
        return errors.New("credentials are missing")
    }
    if (r.Mobile == nil) != (r.SmsCode == nil) {
        return errors.New("mobile and sms_code must be provided together")
    }
    return nil
}
```

片段需要标准库 `errors`。`encoding/json` 指针能区分未提供/显式非 null 零值，但缺失和 null 都为 nil；若契约区分 null 与缺失，用项目已有 presence DTO/解码器并单测，不猜其 API。`omitempty` 是 validator 跳过空值的选项，`json:",omitempty"` 是编码省略选项；goctl/command 的 `optional` 绑定语义取实际解码器，三者不能互换。

## 枚举 consts 正反例（R20）

业务枚举先在 `service/consts` 定义并在同 PR 引用；entity/logic/model 只引用具名常量，validator `oneof` 与 consts 同源（对齐知识库枚举字典）。

```go
// consts/auto_test.go —— 先定义
const (
    AutoTestNodeTypeScene  = 1        // 场景根节点
    AutoTestTriggerManual  = "MANUAL" // 人工触发
    AutoTestStatusWaiting  = 0        // 等待中
)

// entity/auto_test/run_auto_test_entity.go —— 正例：引用具名常量
type RunAutoTestEntity struct {
    NodeType    int    `json:"node_type"`
    TriggerType string `json:"trigger_type"`
    Status      int    `json:"status"`
}

// 反例：Status: 0、TriggerType: "MANUAL"、NodeType: 1 裸字面量，且 consts 无对应定义
```

- 查询哨兵值（`-1` 表示不过滤）必须具名（如 `StatusAll = -1`），禁止裸 `-1` 分支与注释解释并存。
- validator `oneof` 值必须与 consts 同源生成或逐项核对：一处加值、另一处漏 = 校验与落库口径分叉。
- 存量 `parseDateRange` 一类已收口的口径继续保留正例，不因新增枚举规则重建第二份实现（R23）。

