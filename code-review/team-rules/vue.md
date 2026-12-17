#### 团队 Vue 审查规则

> 精准优先于召回：只报告你确信是真缺陷的问题，上下文不清晰时保持沉默。正确性与安全为阻塞级，风格建议为非阻塞。eslint-plugin-vue / stylelint / prettier 已覆盖的风格问题一律不报，聚焦 lint 无法覆盖的语义级缺陷。

#### XSS 与安全边界
- `v-html` 渲染用户输入（`userComment`/`$route.query.content`/接口返回内容）= XSS，必须 DOMPurify 白名单净化（ALLOWED_TAGS，FORBID script/iframe）。服务端可信富文本不豁免；**禁止**自写 `replace(/<script>/g,'')` 式净化（可被大小写/编码绕过）
- 写操作（POST/PUT/DELETE）必须带 CSRF Token：走统一 axios 拦截器注入 `X-CSRF-Token`。全局拦截器已配置的项目，散用 `fetch` 绕过拦截器才是漏洞点
- 敏感数据禁入 localStorage（`token`/`password`/`idCard`/`bankAccount`）、禁入 URL query（`?token=xxx`）、禁 `console.log(password)`、禁留在注释。Token 应 httpOnly Cookie；主题/语言等非敏感偏好可存
- 双重验证：前端表单校验只是体验，重点查「服务端是否也验」；文件上传只查扩展名不查 MIME/大小 = 违规
- 敏感信息展示脱敏：手机号 `138****1234`、身份证/银行卡掩码

#### 路由与权限
- 路由权限三要素：`meta.requiresAuth/roles` 定义 + 统一守卫 + 后端复验。前端守卫只是 UX，**后端必须独立验权**，只有前端校验无后端 403 处理 = 违规
- 守卫 `next()` 逻辑错误（静态工具查不出的运行时 bug）：某分支忘调 `next()` → 导航永久挂起；同一守卫多次调用 `next()`
- 404 通配路由 `/:pathMatch(.*)*` 必须放路由表最后，放在前面导致后续路由永不匹配
- `router.push({ query: { token, password } })` URL 携带敏感信息 = 违规（redirect 参数可接受）

#### 副作用与生命周期（内存泄漏）
- `mounted` 注册的副作用必须清理：`setInterval`/`addEventListener`/`$bus.$on` 在 `beforeDestroy` 无对应清除 → 泄漏。清理函数与注册一一对应；keep-alive 场景用 `deactivated`
- watch 三个坑：① 监听对象未加 `deep`（内层变化不触发）② 回写被监听数据 → 死循环（有条件回写带 if 终止不算）③ 误用 `immediate` 导致 created 重复调用
- computed 必须纯函数：内部 await 请求/修改数据/`new Date()`/`Math.random()` = 违规
- 绕过单向数据流：子组件直接改 prop、`this.$parent.xxx()`、`this.$store.state.user = x` 绕过 mutation、`$children[0]` 脆弱索引

#### 逻辑漏洞模式（BFF/Node 层重点，模拟攻击者视角）
- BFF/Node 中间层接口只透传不鉴权：水平越权（只验登录不验资源归属 `order.UserID == userID`）；垂直越权（普通用户可达管理接口）
- 金额以客户端提交为准未服务端重算；金额计算禁用 float，用整数「分」；前端展示层四舍五入可容忍，落库/支付不可
- 幂等缺失：提交按钮防抖只是 UX，后端必须幂等

#### 性能（报告前确认规模或热路径证据）
- 循环内串行请求 `for { await api.getUser(id) }` = 前端 N+1，收集 ID 批量接口或 `Promise.all`；无依赖的多个请求顺序 await → 并发（响应时间从累加变取最大值）
- 循环内并发 fetch 无上限（应分批）；未清理的定时器/事件监听泄漏
- 响应时间分级：>1s 立即修，200ms~1s 近期修，<200ms 排期

#### 明确不报
- eslint-plugin-vue / stylelint 已覆盖：组件命名、标签顺序、v-for key、v-if+v-for、指令缩写、scoped/BEM/嵌套深度、prop 命名 casing、no-console/no-debugger 等
- 模板 <200 行不要求分块注释标记；路由命名/懒加载等通用最佳实践（除非引发实际 bug）
