#### 团队 Web 前端审查规则（JS/TS/HTML/CSS）

> 精准优先于召回：只报告你确信是真缺陷的问题，上下文不清晰时保持沉默。正确性与安全为阻塞级，风格建议为非阻塞。ESLint/Prettier/Stylelint 已覆盖的风格问题一律不报，聚焦 lint 无法覆盖的语义级缺陷。

#### XSS 与 DOM 注入
- `innerHTML`/`document.write` 插入用户输入 = XSS，优先 `textContent`/`insertAdjacentText`；富文本必须 DOMPurify 白名单净化，**禁止**自写 `replace(/<script>/g,'')` 式净化（可被大小写/编码绕过）
- 从 URL query/`location.hash`/`postMessage`/`referrer` 读取的数据直接写入 DOM 或 eval 类执行 = 违规

#### 安全响应头与配置（部署配置文件场景）
- CORS 白名单：`Access-Control-Allow-Origin: *`、直接回显 `req.headers.origin`、`*` 与 credentials 同用 = 违规
- 点击劫持：未配置 `X-Frame-Options: DENY/SAMEORIGIN` 或 CSP `frame-ancestors`（`ALLOWALL` 是非法值；客户端 frame-busting 可被禁 JS 绕过）
- 安全随机数：Token/验证码用 `Math.random()`/`Date.now()` 生成 = 违规，应 `crypto.getRandomValues()` 且长度 ≥32 字节（非安全用途的随机样式不报）

#### 敏感数据
- 敏感数据禁入 localStorage/URL query/`console.log`/注释；`?token=xxx` 传参 = 违规
- 敏感信息展示脱敏（手机号 `138****1234`、身份证/银行卡掩码）

#### 逻辑漏洞模式（跨语言团队专项，模拟攻击者视角）
- 水平越权：接口只验登录不验资源归属（前端改 ID 即可访问他人数据，判定要看后端是否补验）
- 金额篡改：金额以客户端提交为准未服务端重算；金额计算禁用 float（`0.1+0.2`），用整数「分」；前端展示层四舍五入可容忍，落库/支付不可
- 幂等缺失：提交可重复触发（防抖只是 UX，后端必须幂等）
- 除零：`success/total` 未判 `total == 0` 返回 NaN/Infinity 直接渲染

#### 性能（报告前确认规模或热路径证据）
- 循环内串行请求 `for { await api.getUser(id) }` = N+1，批量接口或 `Promise.all`
- 无依赖的多个请求顺序 await → 并发执行（响应时间从累加变取最大值）；循环内并发 fetch 无上限应分批
- 循环内字符串 `html +=` 拼接 O(n²) → 数组 + `join`
- 响应时间分级：>1s 立即修，200ms~1s 近期修，<200ms 排期

#### 明确不报
- ESLint/Prettier/Stylelint 已覆盖：camelcase、no-var、prefer-const、curly、语义化标签、alt/label、内联样式、类名规范、属性顺序等
- 通用 Web 性能最佳实践（首屏/压缩/CDN/懒加载），除非 diff 引入了可量化的具体退化
