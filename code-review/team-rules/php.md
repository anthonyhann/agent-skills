#### 团队 PHP 审查规则（Yaf + QFramework 项目）

> 精准优先于召回：只报告你确信是真缺陷的问题，上下文不清晰时保持沉默。正确性与安全为阻塞级，风格建议为非阻塞。做非局部判断前先用 file_read / code_search 验证调用方、输入来源、框架配置与资源所有权。
> **审查前置**：① PHP 版本以项目根 `php_version` 文件为准（无则查 composer.json 的 require.php），代码出现高于该版本的语法特性 = Critical；② `public/index.php` 含 `require_once '/www/QFSDK/init.php'` 即为 QFramework 项目，启用框架 API 形态检查；③ Model 层事务落点不作违规项（团队口径：只关注并发一致性结果，不约束事务层级）。

#### Queue 一致性专项（历史事故规则，触发路径：`application/library/QueueTopic.php`、`conf/*Queue.php`、`service/Queue/Worker/**`、`service/Queue/Worker.php`、`service/Queue/Client.php`）
- **QUEUE-CASE-001 Topic→Worker 类名推导闭环**：固定推导算法 `$_worker = strtr(str_replace('_', '', ucwords($topic, ':_')), ':', '\\');` 再拼前缀 `\Service\Queue\Worker\{$_worker}`，推导结果必须与实际类名、命名空间逐字一致。例：topic `delivery:atshop_overtime_tag` → 期望类 `Delivery\AtshopOvertimeTag`；实际类为 `AtshopOverTimeTag` 则 Critical
- **QUEUE-CASE-002 Worker 文件名大小写敏感比对**：由推导类名计算期望路径与实际文件名做大小写敏感比对。macOS 开发环境大小写不敏感"看起来正常"，Linux 上 `class_exists` 失败、Worker 无法消费——不能因本地能跑而放行
- **QUEUE-CASE-003 三段链路闭环**：QueueTopic 常量定义 → `conf/*Queue.php` TOPICS 注册 → Worker 文件。topic 只需在**任一** `*Queue.php` 注册即可（存在 Queue.php/OrderQueue.php/DeliveryQueue.php 多文件），勿误报"未在所有配置文件注册"。topic 定义但未注册 TOPICS → 消息进 Redis 永不消费（等同丢失）；action 未声明在 topic 配置的 `actions` 数组 → Worker 无法匹配
- **QUEUE-CASE-005 TYPE_DELAY 与 $ttl 一致性**：扫描 `\Service\Queue\Client::instance()->add($topic, $action, $data, $ttl)`——`$ttl > 0` 时该 topic 在 conf 中 `type` **必须**为 `Queue::TYPE_DELAY`。混合调用（同一 topic 任一调用传 `$ttl > 0`）按最严格判定；`$ttl` 为变量时默认按 `> 0` 处理。判定矩阵：有值 + TYPE_REAL = 🔴 Critical（延迟消息不被消费、队列积压），其余组合不报
- **PHP-CORE-016 常量约定**：QueueTopic 常量名 UPPER_SNAKE ↔ 值 `module:topic_name` 一一对应；调用必须用常量而非字符串字面量（`'delivery:callbck'` 拼写错误无法静态发现）；新增 topic/action 常量后必须同步 conf 注册
- **Client::instance() module 传参一致性**（真实事故 664c49b01c）：Worker 重试/投递路径的 `Client::instance()` 必须显式传 module（`Client::instance(self::$_module)`）；无参调用会落到硬编码默认 module，多模块部署时消息投错队列。发现无参 `Client::instance()` 且上下文存在多 module 判定（`self::$_module`/`$_module` 字段）→ Critical
- **跨仓同步（仅 app_saas 项目）**：Queue 关键文件（`service/Queue/Client.php`、`Worker.php`、`Worker/**`、`conf/*Queue.php`、`QueueTopic.php`）必须与 saas 仓同路径比对；两侧 Topic/Action 常量、TOPICS 注册、Worker 类名/文件名大小写三者一致，单边遗漏即 Critical（历史事故：2026.03 两侧未同步致 97,587 条配送回传消息未执行 2.5 小时）

#### 单例与静态绑定（常驻内存污染专项）
- **PHP-CORE-017 静态绑定**：可继承类静态上下文默认 `static::`（LSB）——单例 `getInstance()` 用 `new self()` → 子类拿到父类实例，正解 `self::$instances[static::class] = new static()`；工厂方法同理用 `new static()`。注意：`static::$prop` 不会自动隔离存储，子类必须**重声明**静态属性才真正隔离；固定父类常量刻意用 `self::` 属设计意图（要求注释说明），勿误报
- **PHP-CORE-018 单例属性覆写**：判定链——单例类（`instance()`/`getInstance()`）→ 方法内 `$this->_xxx = ...` 写入请求级临时数据（非全局配置）→ 🔴。PHP-FPM 下同请求多次调用后写覆盖前写 = Warning；Swoole/常驻内存下跨协程并发覆写 = Critical。正解：方法返回值/局部变量传递，或改 per-request 对象。典型事故：单例 PriceModel 中 `_genPriceId()` 写 `$this->_priceId`，同请求两次询价后者覆盖前者

#### QFramework API 形态（框架项目）
- 参数获取用 `$this->request->getInt('user_id', 0)` 而非裸 `$_GET`/`$_POST`（Critical）
- 响应用 `$this->response->json()` 而非裸 `echo` + `die`；依赖框架自动加载而非手动 `require_once`
- 异常须注册框架异常处理器（Critical）；鉴权/限流走中间件而非入口重复判断

#### 循环变量与引用（团队约定）
- PHP 无块级作用域：循环体值变量与临时变量用 `_` 前缀（`$_item`），嵌套循环层级命名（`$_order`/`$_orderItem`）；`for` 计数器 `$i/$j/$k` 不需要前缀但禁止用业务名。典型事故：`foreach ($coupons as $discount)` 覆盖全局 `$discount`，循环后金额计算类型错乱
- `foreach ($items as &$_item)` 引用遍历结束后必须 `unset($_item)`；`array_walk` 引用回调改用 `array_map` 返回新数组；大数组禁止 `$_record['snapshot'] = $records` 式整体自引用（OOM），用 `array_chunk($records, 1000)` 分批
- PHP 对象默认按 handle 传递、改属性天然影响调用方，这与 `&` 引用是两回事——不要把"对象属性修改"误报为引用违规；不想影响调用方应 `clone`

#### SaaS 专项（SaaS 链路代码）
- **PHP-SEC-010 TLS 双开关**：SaaS HTTPS 忽略非可信证书时，`CURLOPT_SSL_VERIFYPEER` 与 `CURLOPT_SSL_VERIFYHOST` 必须**同时**在 curl 初始化阶段设置且受环境开关约束（`getenv('SAAS_IGNORE_SSL_VERIFY')` 类配置）。只设其一仍会握手失败（历史事故："邀请下单服务无法请求 SaaS 接口"）；反向要求——无开关无条件忽略 SSL 同样违规
- **PHP-SAAS-002 Canary 灰度**：新增入口（方法/路由/回调/分支）必须验证 `application/library/Canary` 的匹配 key 能覆盖、新逻辑未绕过 Canary gate、灰度/非灰度两条路径均符合预期。新增方法没接 Canary 匹配规则 → 非灰度环境意外执行新逻辑

#### 五维度质量门禁（MAI-1341 链沉淀，2026-10-28 起）
> 溯源：open-api Go 分支全量扫描五维度问题的 PHP 泛化；环节与流转（命中→修复建议→fix-loop 派发→零命中才放行）见 multica-squad-protocol `references/04-review-dual-engine.md`，本节只落判定模式。

- **① 调用链精炼**：鉴权/登录/权限守卫在多个 Controller/Action 复制粘贴（应走基类 `initialize()`/中间件统一）= Warning；跨模块/跨仓成对复制同构 Service/业务逻辑（改一漏一）= Warning；单方法 >200 行多步骤流程未拆私有方法 = Warning（建议，非违规）；`catch (Throwable $e)` 后返回成功空结构/默认值（故障伪装业务空态，与「类型与语义」节吞错条款同源）= 🔴 Critical
- **② 接口契约消费（PHP-CORE-020）**：RPC/API 请求字段上层真实传参但 Service→Model 全链路无读取（死参数/契约冗余）；方法被注释掉的过滤/校验逻辑 = 悬案（要求裁决不留注释尸体）= Warning；方法体仅 `// todo` + return 空值且仓内无调用方 = 空桩，建议下线
- **③ 枚举常量统一（PHP-CORE-021）**：业务状态/类型字段内联字面量（`if ($order['status'] == 2)`、`'type' => 'callback'` 比较赋值）且项目已有 class const/常量定义未引用，或该枚举域无常量定义 = Warning；查询哨兵值（`$status = -1` 表示不过滤）必须具名常量
- **④ 缓存读路径（PHP-CACHE-001）**：写路径 `delKey`/失效但读路径每次直查 DB 不走缓存（只删不填，失效代码全无效）= Warning；新增高频读（每请求链路）必须声明缓存策略，TTL 按安全语义分层（账号类 ≤120s、凭证/token 类 ≤300s、静态字典 1h、**资金/对账域禁缓存**）；缓存键直接拼接外部输入（未 hash/限长）= 键膨胀攻击面
- **⑤ 重复逻辑抽取**：同构工具（手机号/证件脱敏、校验位、金额分转元、分页计算）≥2 份实现 = Warning；**口径不一致的同构实现**（掩码边界不同、bcmath scale 不同、舍入策略不同）= 🔴 Critical（缺陷级，非风格）；递归组装树/无限级分类无深度上限与已访问集 = Warning（脏数据环 → 死循环/内存耗尽）

#### 类型与语义（通用要点，确认可达后报告）
- 松散比较 `==` 使安全/业务敏感的不同值相等（`0 == "abc"`）；`isset()` 无法区分键存在但值为 null（需 `array_key_exists`）；`empty()` 把 `0`/`"0"` 与空混同
- 数组键读取未处理可达的缺键路径（请求数据/JSON 解码/数据库行/可选配置）；数组 union `+` 与 `array_merge` 的覆盖与重排序语义误用
- `Throwable` 被捕获后静默丢弃/转为成功/替换为误导性默认值；宽泛 catch 包住无关操作无法区分预期失败与程序缺陷；`@` 抑制符把有意义的失败变成非法状态
- 事务：多步写缺原子边界、早退/异常路径遗留未提交事务；cURL/流操作缺超时（可停顿远程端点）；长生命周期进程（队列消费者/定时任务）资源未释放、内存增量 > 50MB 记 warning

#### 逻辑漏洞模式（跨语言团队专项，模拟攻击者视角）
- 水平越权（只验登录不验资源归属）/垂直越权（普通用户可达管理操作）；金额篡改（以客户端提交为准，未服务端重算）；负数金额（`amount <= 0` 缺校验，注意退款场景取负是合法的）；幂等缺失（支付可重复提交）；状态机绕过（逆向跳转）；时序竞争（先查库存再改，两请求同时通过判断 → 超卖，应用原子 UPDATE 或锁）
- 金额计算禁用 float（`0.1+0.2` 精度问题），整数「分」为单位；除零未判 `total == 0`；优惠券叠加后 `finalAmount < 0` 未截断；批量操作无数量上限（应 ≤100）

#### 安全边界（报告前确认攻击者控制与输出/执行上下文）
- SQL 拼接未参数绑定（列名/排序方向需白名单）；模板输出未按上下文转义（HTML/属性/URL/JS/CSS）；CSRF：cookie 认证下状态变更请求缺 token（token 认证 API 不报）；文件上传信客户端文件名/扩展名/MIME
- `eval`/动态 include/变量函数/反射/shell 拼接可达不可信输入无严格白名单；`unserialize()` 不可信数据（`allowed_classes` 不等于可信）；外发 URL 未限 scheme/host/私网（SSRF）
- 弱随机与密码：token 用 `random_bytes`、密码用 `password_hash`/`password_verify`/`hash_equals`；敏感信息（token/密码/手机号/身份证）入日志、入错误响应、明文展示 = 违规（手机号 `138****1234` 掩码）

#### 性能（报告前确认数据规模或热路径证据）
- N+1：循环内逐条查库/逐个远程调用 → 批量接口 + 组装（团队基线：100 次循环调用 = Critical）；循环内重复计算不变量移出循环；循环内字符串 `html .=` 拼接 O(n²)；O(n²) 双层循环查重可用 map/set 降 O(n)
- 响应时间分级：>1s 立即修（N+1/循环远程调用/泄漏），200ms~1s 近期修（索引/串行改并发），<200ms 排期

#### 明确不报（团队反向口径，防止通用规则引入误报）
- `throw new Exception` 未传 code 参数——不强制（例外：对外 API 业务错误码/catch 按 code 分流/映射 HTTP 状态码三种场景 code 有意义）
- Model 层是否开事务、事务落点层级（团队豁免口径）
- 对象 handle 传递导致的属性修改（非 `&` 引用违规）；框架/DI 容器持有关闭责任的资源；普通请求级文件流（PHP 请求结束自动释放）
- PHPStan/Psalm/PHPCS/格式化工具已覆盖的风格问题
