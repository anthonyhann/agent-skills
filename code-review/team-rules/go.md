#### 团队 Go 审查规则（go-zero 项目）

> 精准优先于召回：只报告你确信是真缺陷的问题（含可达上下文），上下文不清晰时保持沉默。正确性与安全为阻塞级，风格建议为非阻塞。做非局部判断前先用 file_read / code_search 确认调用点、所有权、同步与输入边界；不要仅凭函数名或 import 推断并发调用、攻击者控制或错误契约。
> 不重复报告 go vet、Staticcheck、gofmt、编译器及 golangci 已启用 linter（含 goconst/dupl/gocritic）已能可靠判定的问题，除非 diff 展现了这些工具无法表达的实际后果。

#### RPC 接口防御（线上 panic 最高频根因，GO-RPC-007/008）
- go-zero logic 层禁止假设对端一定传字段：`in.Operator.Id` 直接解引用嵌套指针、`in.OrderIds[0]` 不判 len、oneof 不判激活分支就强转 → nil panic。正确写法：getter 链 `in.GetOperator().GetId()`（nil 安全返回零值）、`len(in.GetOrderIds())` 先判空
- 新增 request 字段必须保持可选语义（零值默认/降级），logic 层对**本次新增**字段做 `if req.NewField == "" { return err }` 强校验 = 破坏向下兼容；存量字段的必填校验不受此限。response 新增字段靠 protobuf 前向兼容自动忽略，无需处理
- `*.pb.go` 生成代码出现手改痕迹、或与 `.proto` 未同 PR 同步 = 违规；proto 定义变更的兼容性判定（字段编号/reserved/enum）见 proto 专项规则
- 变更发布顺序：先扩展后收缩、服务端先于调用方；一次 PR 混合新增+删除应建议拆分（Suggestion）

#### 并发安全（团队历史事故规则，最高优先级）
- **共享对象方法内禁止写入接收者字段**（GO-CONC-008）：快速判定链——指针接收者 → 方法内 `c.xxx = ...` → 对象被 ServiceContext/全局变量/sync.Once 持有 → 无 Mutex 保护 → 🔴 Critical（并发请求互相覆写）。per-request `NewXxx()` 创建的对象各 goroutine 独立，不报
- **禁止修改带 `validate:"required"` 的结构体指针入参字段**（GO-CORE-015）：框架可能将同一请求对象分发给多 goroutine → data race → panic。正确姿势：`channelTag := in.ChannelTag` 局部变量承接后只操作局部变量；确需修改必须加锁或构造新结构体
- 全局 map 无锁并发写 = `fatal error: concurrent map writes`（不可 recover 的 crash）：包级 map 在 handler 路径写 → 用 sync.RWMutex 包裹或 sync.Map；多 goroutine 并发 append 同一 slice 同理
- Mutex 必须 `mu.Lock(); defer mu.Unlock()`；含 Mutex 的结构体必须指针接收器（值接收器拷贝 Mutex = 锁失效）；读多写少用 RWMutex
- `wg.Add` 必须在 goroutine 启动前调用；goroutine 必须有退出机制（`select { case <-ctx.Done(): return }`）；发送方负责关闭 channel
- 锁定并发/死锁结论前必须有状态可被并发触达的证据；不报不可变数据、per-goroutine 局部变量、所有权保证同步的场景

#### Context 与错误（团队规范）
- ctx 必须第一参数、命名 `ctx`、禁止嵌入结构体；中间层禁止用 `context.Background()` 顶替上游 ctx 切断取消链（仅入口函数可用）
- 外部调用（HTTP/RPC/DB）必须 ctx 超时防雪崩：`context.WithTimeout` + `defer cancel()` 成对出现
- 错误码必须用团队 `xerr.NewErrCodeMsg(goLibConst.Xxx, msg)` + consts 包常量，禁止硬编码错误码
- `err != nil` 分支返回成功语义（`types.NewSuccessResponse(空结构)`、`code=200` 包装、空数据假装业务空态）= 🔴 Critical：依赖故障被伪装成「成功但无数据」，故障静默吞掉；正确姿势 `return nil, err` 交 handler 统一转错误信封
- 显式忽略外部依赖错误的 `_ =` / `, _ :=`（Rpc 调用、copier.Copy、文件/缓存操作）= Warning：至少 `logger.Errorc(ctx, tag, ...)` 留痕；settle 资金/对账路径显式忽略 = Critical
- 错误被忽略/覆盖/转为成功默认值隐藏失败操作；`fmt.Errorf` 丢失原始因（需 `errors.Is/As` 的场景应 `%w`）；defer 清理覆盖主错误
- 长生命周期 goroutine 必须 defer-recover；HTTP handler 挂团队 `httpr.RecoveryMiddleware`
- `panic`/`log.Fatal`/`os.Exit` 出现在请求、worker、库或清理路径（可返回错误时）

#### 安全边界（报告前确认攻击者控制或信任边界，给出具体利用路径与修复）
- SQL 禁止字符串拼接：`fmt.Sprintf("... WHERE x='%s'", userInput)` → 用 `?` 占位符或团队 ORM `model.Where{}` map 传参；动态表名/列名需白名单
- 生产代码禁止 `tls.Config{InsecureSkipVerify: true}` 与直接返回 nil 的自定义证书校验
- `os/exec` 禁止 `sh -c` + 用户输入拼接：`exec.Command("sh", "-c", fmt.Sprintf("convert %s", userFile))` → 改为参数列表 `exec.Command("convert", filepath.Base(userFile))` 并校验
- 外部提供的 URL 必须白名单校验 + 禁私网段（SSRF：`169.254.169.254` 云元数据窃取；判定 `ip.IsPrivate() || ip.IsLoopback()`）；强制 HTTPS，禁硬编码 IP
- 禁止硬编码密钥/token/密码；手机号等敏感信息日志与展示必须脱敏，统一走 maskutil 单源实现（见 GO-MASK-001/002）；密钥走环境变量/配置中心
- 路径穿越、不可信输入拼 SQL/shell/URL/路径/模板、math/rand 用于安全用途（token/nonce/盐）→ 均需确认可达性后报告

#### 逻辑漏洞模式（跨语言团队专项，模拟攻击者视角）
- 水平越权：接口只验登录不验资源归属（`order.UserID == userID` 缺失）；垂直越权：普通用户可达管理操作
- 金额篡改：金额以客户端提交为准，未按商品价×数量服务端重算；负数金额未校验（`amount <= 0`）导致资金逆流；金额计算禁用 float，用整数「分」
- 幂等缺失：支付/写操作可重复提交（网络重试属正常路径，必须幂等键或状态前置校验，非仅报错）
- 状态机绕过：状态可任意跳转（如 completed → pending 逆向回退），需对照业务状态机定义判合法性
- 时序竞争：先查再改非原子（`FindOne` 判库存再 `Update` → 超卖），应用 `UPDATE ... WHERE stock >= ?` 原子操作或锁

#### 性能（报告前确认数据规模或热路径证据）
- N+1 查询：循环内逐条查库/逐个 RPC/HTTP 调用 → 收集 ID 批量 `FindMany`/批量接口 + map 组装。团队基线：100 次循环调用 = Critical
- 无上限并发：循环内 `go fn()` 无 worker pool 限制 → OOM 风险，限并发数（如 100）
- goroutine/timer/资源泄漏：缺 `ctx.Done()` 退出分支；`http.Response.Body`/`sql.Rows`/文件未在所有可达路径关闭；循环内 defer 延迟释放
- 串行可并行：无依赖的多个外部调用顺序 await → 并发执行（响应时间从累加变为取最大值）
- 大事务：事务内含网络请求（发邮件/RPC）→ 移到事务外；`rows.Err()` 循环后遗漏

#### 数值与集合边界
- 整数转换/收窄/符号比较/大小计算可溢出、截断、回绕，或负数输入变超大 size（注意架构相关的 int 宽度）
- 空输入/边界输入下越界的索引、切片、长度运算；`sql.Rows` 迭代提前停止未 Close
- 返回/缓存共享底层存储的 slice/map/buffer，后续被复用方改写导致另一持有方数据被污染（确认所有权后再报）

#### 枚举与常量统一（GO-CONST-001）
- 业务枚举（int 状态/类型、字符串枚举）在比较、赋值、落库、出参处必须引用 `service/consts` 常量；diff 新增内联魔法值（`Status: 1`、`NodeType: 1`、`TriggerType: "MANUAL"`）= Warning，报出建议常量名
- 常量已存在但未引用（如 `consts.AdjustItemStatusSuccess` 与 `Status: 1` 并存）= Warning，给常量名让作者一行替换
- 新枚举域（整族值首次出现）无 consts 定义 = Warning：先在 `service/consts` 落定义再使用
- 「不过滤」哨兵值必须具名（如 `Status = -1` 表示全量时先定义 `StatusAll = -1`），裸哨兵 = Warning
- 豁免：SQL 字面量与列名、日志 TAG 短字符串、validator `oneof` 值（建议与 consts 同源生成但非违规）、纯展示文案
- 报告范围：本 diff 触及的代码；未触碰的存量文件不翻旧账（存量清障由 OCR 全量批处理）

#### 脱敏实现单源与边界（GO-MASK-001/002）
- 掩码边界（GO-MASK-001）：`len(s) <= head+tail` 必须全掩。写成 `len(s) < head+tail` 时 `len == head+tail` 的掩码段长度为 0 → 整串明文返回 = 🔴 Critical（7 位手机号走 head=3+tail=4 即中招：`1380000` 原样出）
- 实现单源（GO-MASK-002）：同一脱敏语义 ≥2 份实现（自拼 `phone[:3]+"****"+phone[7:]` 与 maskutil 并存）= Warning：收敛到 `service/api/developer/internal/lib/maskutil` 单源，调用点改引用
- 同一敏感字段（request_body/mobile/idcard）不同出参路径一条掩一条不掩（日志掩了导出没掩、或反之）= 🔴 Critical（泄露面分叉）；判据 = 同 diff 内两处输出同字段且掩码口径不一致
- 豁免：脱敏函数自身的边界测试、mock 造数明文

#### 金额精度单源（GO-AMT-001）
- 金额单位换算（分↔元）同一 diff/模块出现两种舍入策略（Round / Truncate / 无控制直出 InexactFloat64）= 🔴 Critical：对账必不平（一方 Round 一方 Truncate 时 ±0.0001 系统性漂移）
- 换算入口必须单源：统一走 `service/lib/utils.FenToYuan` 或项目唯一 decimal 入口；换算逻辑内联散落在新 diff = Warning
- 实测样例：`decimal.NewFromInt(fen).Div(100).Round(4)` 与 `decimal.NewFromFloat(x).Div(100).Truncate(4)` 并存即报 Critical；收敛方向（统一 Round 还是 Truncate）以结算域现网口径裁决，审查只报不一致不擅自定方向
- 豁免：非金额的纯展示比率/百分比换算

#### copier 静默丢字段（GO-COPY-001）
- `_ = copier.Copy(...)` 忽略返回错误 = Warning（拷贝失败静默零值传递）；至少判 err 或注释说明为何可忽略
- diff 新增 proto/entity 字段 + 同 PR 存在 `copier.Copy(含该消息/结构)` → 必须核对目标结构有同名列（含 json/tag 名）；无同名列 = 死传递 = Warning，报出字段名与两端结构名
- 资金（amount/fee）、状态（status）、归属（id/company_id/app_id）字段经 copier 传递时建议显式赋值替代反射拷贝
- 豁免：字段名与类型完全一致的简单透传、测试造数

#### 缓存读路径与树递归（GO-CACHE-001/GO-TREE-001）
- 缓存「只删不填」：model 写路径维护 cache key（`Update/UpdateByWhere(..., IdKey)` 变参、DelCacheCtx）而同一 model 的读路径全走 `GetRow`/`GetsByWhere`/`QueryRowNoCacheCtx` 等无缓存读（未用 `HGetOrSetWithCallback` 或带键缓存读）= Warning——失效代码全无效，须给出读写成对证据（写带 key 的行号 + 读无 key 的行号）；新增读路径必须声明缓存策略（go-lib `HGetOrSetWithCallback` 或 sqlc 带键读）
- TTL 按安全语义档位表：账号 ≤120s、token/凭证 ≤300s（对齐换 token 宽限窗口）、静态字典 1h、settle 资金/对账域禁缓存；超档 = Warning
- 缓存键必须含数据归属维度（租户/应用/ISV 标识），无归属维度的裸业务键可跨租户命中 = 🔴 Critical（P0 越权）；外部输入入键先 hash（防击穿与键污染）；「不存在也是有效结果」的键加短 TTL 空标记防穿透
- 父子链递归组装树必须有 visited 集合 + maxDepth 双防护，缺任一 = Warning（脏数据成环 → 栈溢出且不可 recover）；同域两棵树防御口径不一致，按较高口径报低的那棵
- 豁免：一次性工具/脚本、深度有界（≤3）的固定小目录树

#### 团队命名与结构约定（Warning 级）
- 请求/响应结构体用 `{Action}Req`/`{Action}Resp` 后缀（非 Request/Response 全称）；ID 全大写；常量驼峰；bool 带 is/has/can 前缀
- 包名/文件名全小写下划线（团队 import 前缀 `github.com/your-org/go-libs/go-lib/...` 依赖此约定）
- 控制流嵌套 ≤ 3 层（卫语句/函数拆分）；废弃代码必须 `@deprecated` + 替代方案 + 下线时间，无保留价值直接删

#### 明确不报
- go vet / staticcheck / gofmt / 编译器覆盖的问题（nil slice vs `[]string{}`、crypto/rand 选型、comma-ok 断言等）
- 框架/调用方持有关闭责任的资源、有文档的 best-effort 忽略错误、不可变值对象拷贝、Go 1.23+ 未 Stop 的 timer（GC 可回收）
- 测试文件（OCR 默认过滤）除非用户显式包含；仅为格式、import 顺序、命名偏好的非阻塞建议
