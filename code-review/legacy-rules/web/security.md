# Web 安全规范

> 基于 OWASP 安全标准和公司内部安全开发规范

本文件定义 Web 前端开发的安全规范，包括 XSS 防护、CSP 配置、HTTPS 使用、依赖安全等核心安全规则。

---

## 规则索引

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| WEB-SEC-001 | XSS 防护（避免 innerHTML） | 🔴 |
| WEB-SEC-002 | CSP 设置 | 🟡 |
| WEB-SEC-003 | 输入验证和清理 | 🔴 |
| WEB-SEC-004 | HTTPS 强制使用 | 🟡 |
| WEB-SEC-005 | 敏感信息不暴露在客户端 | 🔴 |
| WEB-SEC-006 | 依赖安全检查 | 🟡 |
| WEB-SEC-007 | 环境变量安全 | 🟡 |
| WEB-SEC-008 | 避免使用 eval | 🔴 |
| WEB-SEC-009 | 防止点击劫持（X-Frame-Options） | 🟡 |
| WEB-SEC-010 | CORS 配置安全 | 🟡 |
| WEB-SEC-011 | 安全的随机数生成 | 🟡 |

---

## 规则详情

### 🔴 WEB-SEC-001: XSS 防护（避免 innerHTML）

**规则描述**:
禁止使用 `innerHTML`、`outerHTML`、`document.write()` 直接插入用户输入的内容，防止 XSS（跨站脚本攻击）。

**检查要点**:
- [ ] 是否使用了 innerHTML
- [ ] innerHTML 的内容是否来自用户输入
- [ ] 是否对内容进行了清理
- [ ] 是否可以使用其他安全方式

**正例**:
```javascript
// ✅ 使用 textContent（自动转义）
const userInput = '<script>alert("XSS")</script>'
element.textContent = userInput  // 显示为文本，不执行脚本

// ✅ 使用 createElement 创建元素
const div = document.createElement('div')
div.textContent = userInput
document.body.appendChild(div)

// ✅ 使用 DOMPurify 清理 HTML
import DOMPurify from 'dompurify'

const dirtyHTML = '<p>内容<script>alert("XSS")</script></p>'
const cleanHTML = DOMPurify.sanitize(dirtyHTML, {
  ALLOWED_TAGS: ['p', 'br', 'strong', 'em', 'a'],
  ALLOWED_ATTR: ['href', 'title']
})
element.innerHTML = cleanHTML

// ✅ 使用模板引擎（自动转义）
// Vue, React 等框架默认会转义插值
// Vue: {{ userInput }}
// React: {userInput}

// ✅ 使用 insertAdjacentText（安全）
element.insertAdjacentText('beforeend', userInput)

// ✅ 安全的 HTML 渲染（框架）
// Vue
<template>
  <div>{{ userComment }}</div>  <!-- 自动转义 -->
</template>

// React
function Comment({ text }) {
  return <div>{text}</div>  {/* 自动转义 */}
}
```

**反例**:
```javascript
// ❌ 直接使用 innerHTML 插入用户输入
const userInput = '<img src=x onerror="alert(\'XSS\')">'
element.innerHTML = userInput  // ❌ XSS 漏洞

// ❌ 使用 outerHTML
element.outerHTML = userInput  // ❌ XSS 漏洞

// ❌ 使用 document.write
document.write(userInput)  // ❌ XSS 漏洞

// ❌ 从 URL 参数读取并插入
const params = new URLSearchParams(window.location.search)
const content = params.get('content')
element.innerHTML = content  // ❌ XSS 漏洞

// ❌ 从 API 返回的 HTML 直接插入
fetch('/api/content').then(response => response.json()).then(data => {
  element.innerHTML = data.html  // ❌ 如果 API 被攻击，会导致 XSS
})

// ❌ 不安全的模板字符串
element.innerHTML = `<div>${userInput}</div>`  // ❌ XSS 漏洞
```

**严重级别**: 🔴 Critical

**影响范围**:
- 严重的 XSS 安全漏洞
- 攻击者可以窃取用户 Cookie
- 攻击者可以劫持用户会话
- 攻击者可以篡改页面内容
- 攻击者可以重定向到恶意网站
- 攻击者可以窃取敏感信息

**修复建议**:
1. 优先使用 `textContent` 代替 `innerHTML`
2. 使用 `createElement` 和 DOM API 创建元素
3. 必须渲染 HTML 时，使用 DOMPurify 清理
4. 使用现代框架（Vue, React）的自动转义功能
5. 配置 CSP 增强防护
6. 对用户输入进行严格验证和过滤

---

### 🟡 WEB-SEC-002: CSP 设置

**规则描述**:
配置 Content Security Policy (CSP) 策略，限制资源加载来源，防止 XSS 攻击、数据注入和其他代码注入攻击。

**检查要点**:
- [ ] 是否配置了 CSP
- [ ] 是否限制了脚本来源
- [ ] 是否禁用了 inline script
- [ ] 是否配置了 report-uri

**正例**:
```html
<!-- ✅ 在 HTML 中配置 CSP -->
<!DOCTYPE html>
<html>
  <head>
    <meta charset="utf-8">
    <meta http-equiv="Content-Security-Policy"
      content="default-src 'self';
               script-src 'self' https://cdn.example.com;
               style-src 'self' 'unsafe-inline' https://cdn.example.com;
               img-src 'self' data: https:;
               font-src 'self' https://cdn.example.com;
               connect-src 'self' https://api.example.com;
               frame-src 'none';
               object-src 'none';
               base-uri 'self';
               form-action 'self';
               upgrade-insecure-requests;
               report-uri /csp-report">
    <title>My App</title>
  </head>
  <body>
    <div id="app"></div>
    <!-- ✅ 使用外部脚本文件 -->
    <script src="/app.js"></script>
  </body>
</html>
```

```javascript
// ✅ 服务端配置 CSP（Node.js + Express）
const express = require('express')
const helmet = require('helmet')

const app = express()

// 使用 helmet 配置 CSP
app.use(
  helmet.contentSecurityPolicy({
    directives: {
      defaultSrc: ["'self'"],
      scriptSrc: ["'self'", 'https://cdn.example.com'],
      styleSrc: ["'self'", "'unsafe-inline'", 'https://cdn.example.com'],
      imgSrc: ["'self'", 'data:', 'https:'],
      fontSrc: ["'self'", 'https://cdn.example.com'],
      connectSrc: ["'self'", 'https://api.example.com'],
      frameSrc: ["'none'"],
      objectSrc: ["'none'"],
      baseUri: ["'self'"],
      formAction: ["'self'"],
      upgradeInsecureRequests: []
    }
  })
)
```

```javascript
// ✅ Nginx 配置 CSP
/*
add_header Content-Security-Policy "
  default-src 'self';
  script-src 'self' https://cdn.example.com;
  style-src 'self' 'unsafe-inline';
  img-src 'self' data: https:;
  font-src 'self' https://cdn.example.com;
  connect-src 'self' https://api.example.com;
  frame-src 'none';
  object-src 'none';
  base-uri 'self';
  form-action 'self';
  upgrade-insecure-requests;
" always;
*/
```

```javascript
// ✅ 避免使用 inline script
// ❌ 不要这样做
// <script>console.log('inline script')</script>

// ✅ 使用外部脚本
// <script src="/app.js"></script>

// ✅ 使用事件监听器代替 inline 事件处理器
// ❌ <button onclick="handleClick()">
// ✅ <button id="btn">

document.getElementById('btn').addEventListener('click', handleClick)
```

**反例**:
```html
<!-- ❌ 没有配置 CSP -->
<!DOCTYPE html>
<html>
  <head>
    <title>My App</title>
  </head>
  <body>
    <!-- ❌ inline script -->
    <script>
      console.log('Inline script')
    </script>

    <!-- ❌ inline 事件处理器 -->
    <button onclick="alert('XSS')">点击</button>

    <!-- ❌ inline style -->
    <div style="color: red;">内容</div>
  </body>
</html>
```

```javascript
// ❌ CSP 配置过于宽松
app.use(
  helmet.contentSecurityPolicy({
    directives: {
      defaultSrc: ["*"],  // ❌ 允许所有来源
      scriptSrc: ["*", "'unsafe-inline'", "'unsafe-eval'"]  // ❌ 允许 inline 和 eval
    }
  })
)
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 增强 XSS 防护
- 防止恶意脚本注入
- 限制资源加载来源
- 提高整体安全性
- 防止数据泄露

**修复建议**:
1. 配置严格的 CSP 策略
2. 禁用 `unsafe-inline` 和 `unsafe-eval`
3. 限制资源加载来源（白名单）
4. 配置 `report-uri` 监控违规行为
5. 使用 `upgrade-insecure-requests` 强制 HTTPS
6. 先使用 `Content-Security-Policy-Report-Only` 测试
7. 逐步收紧策略

---

### 🔴 WEB-SEC-003: 输入验证和清理

**规则描述**:
所有用户输入必须进行严格的验证和清理，防止注入攻击（XSS、SQL 注入、命令注入等）。

**检查要点**:
- [ ] 是否验证了输入格式
- [ ] 是否清理了特殊字符
- [ ] 是否使用了白名单验证
- [ ] 是否验证了输入长度

**正例**:
```javascript
// ✅ 输入验证
function validateEmail(email) {
  // 使用正则表达式验证邮箱格式
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  return emailRegex.test(email)
}

function validateUsername(username) {
  // 白名单验证：只允许字母、数字、下划线
  const usernameRegex = /^[a-zA-Z0-9_]{4,20}$/
  return usernameRegex.test(username)
}

function validateAge(age) {
  // 数值范围验证
  const numAge = Number(age)
  return !isNaN(numAge) && numAge >= 1 && numAge <= 150
}

// ✅ 输入清理
function sanitizeInput(input) {
  // 移除 HTML 标签
  return input.replace(/<[^>]*>/g, '')
}

function escapeHtml(unsafe) {
  // 转义 HTML 特殊字符
  return unsafe
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;')
}

// ✅ 完整的表单验证
class FormValidator {
  static validateRegistration(data) {
    const errors = []

    // 验证用户名
    if (!data.username || !/^[a-zA-Z0-9_]{4,20}$/.test(data.username)) {
      errors.push('用户名必须是4-20位字母、数字或下划线')
    }

    // 验证邮箱
    if (!data.email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.email)) {
      errors.push('邮箱格式不正确')
    }

    // 验证密码强度
    if (!data.password || data.password.length < 8) {
      errors.push('密码长度至少8位')
    }

    if (!/(?=.*[a-z])(?=.*[A-Z])(?=.*\d)/.test(data.password)) {
      errors.push('密码必须包含大小写字母和数字')
    }

    // 验证年龄
    const age = Number(data.age)
    if (isNaN(age) || age < 1 || age > 150) {
      errors.push('年龄必须在1-150之间')
    }

    return {
      isValid: errors.length === 0,
      errors
    }
  }
}

// ✅ 使用验证
const formData = {
  username: 'john_doe',
  email: 'john@example.com',
  password: '***',
  age: 25
}

const validation = FormValidator.validateRegistration(formData)
if (!validation.isValid) {
  console.error('验证失败：', validation.errors)
}

// ✅ URL 参数验证
const params = new URLSearchParams(window.location.search)
const userId = params.get('userId')

if (userId && /^\d+$/.test(userId)) {
  // 只有是纯数字才处理
  fetchUser(userId)
} else {
  console.error('无效的用户ID')
}

// ✅ 文件上传验证
function validateFile(file) {
  // 验证文件类型
  const allowedTypes = ['image/jpeg', 'image/png', 'image/gif']
  if (!allowedTypes.includes(file.type)) {
    throw new Error('只允许上传 JPG、PNG、GIF 格式的图片')
  }

  // 验证文件大小（5MB）
  const maxSize = 5 * 1024 * 1024
  if (file.size > maxSize) {
    throw new Error('文件大小不能超过 5MB')
  }

  // 验证文件名
  const safeFileName = file.name.replace(/[^a-zA-Z0-9._-]/g, '')
  return safeFileName
}
```

**反例**:
```javascript
// ❌ 没有输入验证
function processInput(input) {
  // 直接使用用户输入，没有验证
  element.innerHTML = input  // XSS 漏洞
  database.query(`SELECT * FROM users WHERE name = '${input}'`)  // SQL 注入
}

// ❌ 不完整的验证
function validateEmail(email) {
  // 只检查是否包含 @，不够严格
  return email.includes('@')
}

// ❌ 客户端验证后直接信任
async function register(data) {
  // 只在客户端验证，服务端不验证
  if (data.email.includes('@')) {
    await api.register(data)  // ❌ 服务端必须也要验证
  }
}

// ❌ 不验证文件类型
function handleUpload(file) {
  // 只检查扩展名，不检查 MIME 类型
  if (file.name.endsWith('.jpg')) {
    upload(file)  // ❌ 攻击者可以上传 .jpg.exe
  }
}
```

**严重级别**: 🔴 Critical

**影响范围**:
- XSS 攻击风险
- SQL 注入风险（如果发送到后端）
- 命令注入风险
- 文件上传漏洞
- 数据完整性问题

**修复建议**:
1. 使用白名单验证（允许的字符、格式）
2. 验证输入格式、长度、范围
3. 清理和转义特殊字符
4. 客户端和服务端都要验证
5. 使用专业的验证库（如 validator.js）
6. 文件上传验证类型、大小、内容

---

### 🟡 WEB-SEC-004: HTTPS 强制使用

**规则描述**:
生产环境必须使用 HTTPS，防止中间人攻击和数据窃听，并配置 HSTS 强制浏览器使用 HTTPS。

**检查要点**:
- [ ] 生产环境是否使用 HTTPS
- [ ] 是否配置了 HSTS
- [ ] 是否重定向 HTTP 到 HTTPS
- [ ] 是否配置了安全的 Cookie

**正例**:
```javascript
// ✅ 检查并强制使用 HTTPS
if (window.location.protocol === 'http:' && location.hostname !== 'localhost') {
  window.location.href = window.location.href.replace('http:', 'https:')
}

// ✅ 设置安全的 Cookie
document.cookie = 'token=xxx; Secure; HttpOnly; SameSite=Strict'

// ✅ 配置 HSTS（服务端）
// Node.js + Express
app.use((req, res, next) => {
  res.setHeader(
    'Strict-Transport-Security',
    'max-age=31536000; includeSubDomains; preload'
  )
  next()
})

// ✅ Nginx 配置
/*
# 重定向 HTTP 到 HTTPS
server {
  listen 80;
  server_name example.com;
  return 301 https://$server_name$request_uri;
}

# HTTPS 配置
server {
  listen 443 ssl http2;
  server_name example.com;

  ssl_certificate /path/to/cert.pem;
  ssl_certificate_key /path/to/key.pem;
  ssl_protocols TLSv1.2 TLSv1.3;
  ssl_ciphers HIGH:!aNULL:!MD5;

  # HSTS
  add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;

  # 其他安全头
  add_header X-Frame-Options "SAMEORIGIN" always;
  add_header X-Content-Type-Options "nosniff" always;
  add_header X-XSS-Protection "1; mode=block" always;
}
*/
```

```javascript
// ✅ 使用 helmet 配置安全头（Node.js）
const helmet = require('helmet')

app.use(helmet({
  hsts: {
    maxAge: 31536000,
    includeSubDomains: true,
    preload: true
  },
  frameguard: {
    action: 'sameorigin'
  },
  contentSecurityPolicy: {
    directives: {
      defaultSrc: ["'self'"],
      upgradeInsecureRequests: []
    }
  }
}))

// ✅ 强制所有请求使用 HTTPS
app.use((req, res, next) => {
  if (!req.secure && req.get('x-forwarded-proto') !== 'https' && process.env.NODE_ENV === 'production') {
    return res.redirect(301, 'https://' + req.headers.host + req.url)
  }
  next()
})
```

**反例**:
```javascript
// ❌ 生产环境使用 HTTP
const API_URL = 'http://api.example.com'  // ❌ 不安全

// ❌ 混合内容（HTTPS 页面加载 HTTP 资源）
<script src="http://cdn.example.com/script.js"></script>  // ❌ 混合内容警告

// ❌ Cookie 没有 Secure 标志
document.cookie = 'token=xxx'  // ❌ HTTP 也会发送

// ❌ 没有配置 HSTS
// 用户可能被中间人攻击降级到 HTTP
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 中间人攻击风险
- 数据窃听风险
- Cookie 被窃取
- 用户隐私泄露
- 违反安全规范

**修复建议**:
1. 生产环境强制使用 HTTPS
2. 配置 HSTS 头
3. 重定向 HTTP 到 HTTPS
4. Cookie 设置 Secure 标志
5. 使用 Let's Encrypt 免费 SSL 证书
6. 检查并修复混合内容

---

### 🔴 WEB-SEC-005: 敏感信息不暴露在客户端

**规则描述**:
禁止在客户端代码、HTML、JavaScript、URL 中暴露敏感信息，包括 API 密钥、密码、Token、个人隐私数据等。

**检查要点**:
- [ ] API 密钥是否暴露在代码中
- [ ] 密码是否存储在客户端
- [ ] 敏感数据是否在 URL 中
- [ ] 控制台是否输出敏感信息

**正例**:
```javascript
// ✅ API 密钥存储在服务端，通过环境变量管理
// 客户端不存储 API 密钥
// .env（服务端）
// API_KEY=your-secret-key

// ✅ 客户端通过服务端代理访问 API
async function fetchData() {
  // 请求自己的服务端，服务端使用 API 密钥
  const response = await fetch('/api/proxy/data')
  return response.json()
}

// ✅ 使用 httpOnly Cookie 存储 Token
// 服务端设置
// Set-Cookie: token=xxx; HttpOnly; Secure; SameSite=Strict

// ✅ 敏感数据使用 POST 而不是 GET
async function updatePassword(oldPassword, newPassword) {
  // ✅ 使用 POST，密码在请求体中
  await fetch('/api/update-password', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      oldPassword,
      newPassword
    })
  })
}

// ✅ 不在控制台输出敏感信息
if (process.env.NODE_ENV === 'development') {
  console.log('用户ID：', user.id)  // ✅ 只输出非敏感信息
  // console.log('Token：', token)  // ❌ 不输出 Token
}

// ✅ 前端只存储必要的非敏感数据
localStorage.setItem('userId', user.id)
localStorage.setItem('username', user.name)
// ❌ 不存储 Token、密码等敏感信息

// ✅ 敏感操作使用验证码或二次确认
async function deleteAccount() {
  const confirmed = confirm('确认删除账户吗？此操作不可恢复！')
  if (!confirmed) return

  // 服务端会验证用户身份（通过 Cookie 中的 Token）
  await fetch('/api/delete-account', {
    method: 'DELETE',
    credentials: 'include'
  })
}
```

**反例**:
```javascript
// ❌ API 密钥暴露在客户端代码中
const API_KEY = '***'  // ❌ 示例占位，禁止硬编码
const DATABASE_PASSWORD = '***'  // ❌ 示例占位，禁止硬编码

fetch('https://api.example.com/data', {
  headers: {
    'Authorization': `Bearer ${API_KEY}`  // ❌ 暴露 API 密钥
  }
})

// ❌ 敏感数据存储在 localStorage
localStorage.setItem('token', authToken)  // ❌ XSS 可以窃取
localStorage.setItem('password', password)  // ❌ 严重泄露
localStorage.setItem('creditCard', cardNumber)  // ❌ 严重泄露

// ❌ 敏感数据在 URL 中
window.location.href = `/profile?token=${authToken}`  // ❌ URL 会被记录
fetch(`/api/data?password=${password}`)  // ❌ 密码在 URL 中

// ❌ 在控制台输出敏感信息
console.log('用户 Token：', token)  // ❌ 泄露
console.log('密码：', password)  // ❌ 严重泄露
console.log('用户数据：', userData)  // ❌ 可能包含敏感信息

// ❌ 在 HTML 中暴露敏感信息
<input type="hidden" name="api_key" value="sk-1234567890abcdef">  // ❌ 泄露

// ❌ 在注释中留下敏感信息
// API Key: sk-1234567890abcdef  // ❌ 泄露
// 数据库密码: admin123  // ❌ 泄露
```

**严重级别**: 🔴 Critical

**影响范围**:
- API 密钥泄露，被滥用
- 用户密码泄露
- 用户隐私数据泄露
- 违反数据保护法规（GDPR、个人信息保护法）
- 账户被劫持
- 财务损失

**修复建议**:
1. API 密钥只存储在服务端
2. 使用 httpOnly Cookie 存储 Token
3. 禁止在 localStorage 存储敏感数据
4. 敏感数据使用 POST 而不是 GET
5. 不在控制台输出敏感信息
6. 不在代码注释中留下敏感信息
7. 代码审查时检查敏感信息泄露

---

### 🟡 WEB-SEC-006: 依赖安全检查

**规则描述**:
定期检查项目依赖的安全漏洞，及时更新有漏洞的依赖包，使用 `npm audit` 或 `yarn audit` 进行安全审计。

**检查要点**:
- [ ] 是否定期运行 npm audit
- [ ] 是否修复了高危漏洞
- [ ] 是否及时更新依赖
- [ ] 是否使用了过时的包

**正例**:
```bash
# ✅ 定期运行安全审计
npm audit

# ✅ 自动修复可修复的漏洞
npm audit fix

# ✅ 强制修复（可能包含破坏性更新）
npm audit fix --force

# ✅ 查看详细的漏洞信息
npm audit --json

# ✅ 检查过时的包
npm outdated

# ✅ 更新依赖
npm update

# ✅ 更新到最新版本
npm update --latest
```

```json
// ✅ package.json 中使用合理的版本范围
{
  "dependencies": {
    "vue": "^3.3.0",  // ✅ 允许补丁和小版本更新
    "axios": "^1.4.0",
    "lodash": "^4.17.21"
  },
  "devDependencies": {
    "eslint": "^8.0.0"
  },
  "scripts": {
    "audit": "npm audit",
    "audit:fix": "npm audit fix",
    "outdated": "npm outdated",
    "security-check": "npm audit && npm outdated"
  }
}
```

```yaml
# ✅ CI/CD 中自动检查依赖安全
# .github/workflows/security.yml
name: Security Audit

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main, develop ]
  schedule:
    - cron: '0 0 * * 0'  # 每周日运行

jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
        with:
          node-version: '18'
      - run: npm ci
      - run: npm audit --audit-level=high
      - run: npm outdated
```

```javascript
// ✅ 使用 Snyk 或 Dependabot 自动监控
// .github/dependabot.yml
/*
version: 2
updates:
  - package-ecosystem: "npm"
    directory: "/"
    schedule:
      interval: "weekly"
    open-pull-requests-limit: 10
*/
```

**反例**:
```json
// ❌ 使用过时的依赖版本
{
  "dependencies": {
    "vue": "2.5.0",  // ❌ 旧版本，有已知漏洞
    "axios": "0.18.0",  // ❌ 旧版本
    "lodash": "4.17.0",  // ❌ 已知 XSS 漏洞
    "jquery": "1.12.0"  // ❌ 非常旧，有多个安全漏洞
  }
}
```

```bash
# ❌ 忽略安全警告
npm audit --force  # ❌ 不检查就强制安装

# ❌ 从不更新依赖
# 项目运行多年，依赖版本从未更新
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 依赖包存在安全漏洞
- 可能被攻击者利用
- XSS、RCE 等攻击风险
- 数据泄露风险
- 违反安全规范

**修复建议**:
1. 每周运行 `npm audit` 检查漏洞
2. 优先修复高危和严重漏洞
3. 定期更新依赖到最新稳定版
4. 在 CI/CD 中集成安全检查
5. 使用 Snyk、Dependabot 等工具自动监控
6. 订阅安全公告邮件

---

### 🟡 WEB-SEC-007: 环境变量安全

**规则描述**:
敏感配置信息（API 密钥、数据库密码等）必须使用环境变量管理，禁止硬编码在代码中或提交到版本控制。

**检查要点**:
- [ ] 敏感信息是否使用环境变量
- [ ] .env 文件是否加入 .gitignore
- [ ] 是否区分开发和生产环境
- [ ] 是否提供了 .env.example

**正例**:
```bash
# ✅ .env 文件（不提交到 Git）
API_BASE_URL=https://api.example.com
API_KEY=your-secret-key
DATABASE_URL=postgresql://user:password@localhost/db
```

```bash
# ✅ .env.example（提交到 Git，作为模板）
API_BASE_URL=https://api.example.com
API_KEY=your-api-key-here
DATABASE_URL=postgresql://user:password@host/database
```

```bash
# ✅ .gitignore
.env
.env.local
.env.*.local
.env.production
```

```javascript
// ✅ 使用环境变量
const API_BASE_URL = process.env.VUE_APP_API_BASE_URL || 'http://localhost:3000'
const API_KEY = process.env.VUE_APP_API_KEY

// ✅ 检查环境变量是否存在
if (!API_KEY) {
  throw new Error('API_KEY 环境变量未设置')
}

// ✅ 使用 dotenv 加载环境变量（Node.js）
require('dotenv').config()

const config = {
  apiKey: process.env.API_KEY,
  databaseUrl: process.env.DATABASE_URL,
  port: process.env.PORT || 3000
}
```

```javascript
// ✅ 区分环境
// .env.development
// NODE_ENV=development
// API_BASE_URL=http://localhost:3000
// DEBUG=true

// .env.production
// NODE_ENV=production
// API_BASE_URL=https://api.production.com
// DEBUG=false

const isDev = process.env.NODE_ENV === 'development'
const apiUrl = process.env.API_BASE_URL

if (isDev) {
  console.log('开发环境')
}
```

**反例**:
```javascript
// ❌ 硬编码敏感信息
const API_KEY = '***'  // ❌ 示例占位，禁止硬编码
const DATABASE_PASSWORD = '***'  // ❌ 示例占位，禁止硬编码
const SECRET_KEY = 'my-secret-key'  // ❌ 泄露

// ❌ 敏感信息提交到 Git
// .env 文件提交到版本控制
git add .env  // ❌ 泄露所有环境变量
git commit -m "Add env file"
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 敏感信息泄露
- API 密钥被滥用
- 数据库被攻击
- 违反安全规范
- 代码泄露导致系统被入侵

**修复建议**:
1. 所有敏感配置使用环境变量
2. .env 文件加入 .gitignore
3. 提供 .env.example 作为模板
4. 区分开发、测试、生产环境
5. 使用 dotenv 管理环境变量
6. 检查代码是否有硬编码的敏感信息

---

### 🔴 WEB-SEC-008: 避免使用 eval

**规则描述**:
禁止使用 `eval()`、`new Function()`、`setTimeout(string)` 等动态执行代码的方式，这会导致代码注入漏洞。

**检查要点**:
- [ ] 是否使用了 eval
- [ ] 是否使用了 new Function
- [ ] setTimeout/setInterval 是否传入字符串
- [ ] 是否有其他动态执行代码的方式

**正例**:
```javascript
// ✅ 使用 JSON.parse 解析 JSON
const jsonString = '{"name": "张三", "age": 18}'
const data = JSON.parse(jsonString)

// ✅ 使用函数引用
setTimeout(() => {
  console.log('延迟执行')
}, 1000)

// ✅ 使用策略模式替代动态执行
const operations = {
  add: (a, b) => a + b,
  subtract: (a, b) => a - b,
  multiply: (a, b) => a * b,
  divide: (a, b) => a / b
}

function calculate(operation, a, b) {
  if (operations[operation]) {
    return operations[operation](a, b)
  }
  throw new Error('未知的运算符')
}

// ✅ 使用 switch 或 if-else
function processCommand(command) {
  switch (command) {
    case 'start':
      startProcess()
      break
    case 'stop':
      stopProcess()
      break
    default:
      throw new Error('未知的命令')
  }
}

// ✅ 使用安全的模板引擎
import Handlebars from 'handlebars'

const template = Handlebars.compile('<p>{{name}}</p>')
const html = template({ name: '张三' })  // 自动转义
```

**反例**:
```javascript
// ❌ 使用 eval 执行用户输入
const userInput = '2 + 2'
const result = eval(userInput)  // ❌ 代码注入漏洞

// 如果用户输入：'alert("XSS")'
// eval('alert("XSS")')  // ❌ 执行恶意代码

// ❌ 使用 new Function
const code = userInput
const fn = new Function('return ' + code)  // ❌ 代码注入
fn()

// ❌ setTimeout/setInterval 传入字符串
const code = userInput
setTimeout(code, 1000)  // ❌ 代码注入
setInterval(code, 1000)  // ❌ 代码注入

// ❌ 动态创建 script 标签
const script = document.createElement('script')
script.textContent = userInput  // ❌ 代码注入
document.body.appendChild(script)
```

**严重级别**: 🔴 Critical

**影响范围**:
- 代码注入漏洞
- 任意代码执行
- XSS 攻击
- 系统被完全控制
- 数据泄露

**修复建议**:
1. 绝对禁止使用 eval()
2. 绝对禁止使用 new Function()
3. setTimeout/setInterval 使用函数引用
4. 使用白名单验证用户输入
5. 使用安全的替代方案（JSON.parse, 策略模式）
6. 配置 ESLint 规则 `no-eval` 自动检查

---

### 🟡 WEB-SEC-009: 防止点击劫持（X-Frame-Options）

**规则描述**:
配置 `X-Frame-Options` 或 `Content-Security-Policy` 的 `frame-ancestors` 指令，防止页面被嵌入到 iframe 中进行点击劫持攻击。

**检查要点**:
- [ ] 是否配置了 X-Frame-Options
- [ ] 是否配置了 CSP frame-ancestors
- [ ] 是否允许可信域名嵌入
- [ ] 是否有防御措施

**正例**:
```javascript
// ✅ 服务端配置 X-Frame-Options（Node.js + Express）
app.use((req, res, next) => {
  // DENY: 禁止任何页面嵌入
  res.setHeader('X-Frame-Options', 'DENY')

  // SAMEORIGIN: 只允许同源嵌入
  // res.setHeader('X-Frame-Options', 'SAMEORIGIN')

  // ALLOW-FROM: 允许指定域名嵌入（已废弃，推荐使用 CSP）
  // res.setHeader('X-Frame-Options', 'ALLOW-FROM https://trusted.com')

  next()
})

// ✅ 使用 CSP frame-ancestors（推荐）
app.use((req, res, next) => {
  res.setHeader(
    'Content-Security-Policy',
    "frame-ancestors 'none'"  // 禁止嵌入
    // "frame-ancestors 'self'"  // 只允许同源
    // "frame-ancestors 'self' https://trusted.com"  // 允许指定域名
  )
  next()
})

// ✅ 使用 helmet
const helmet = require('helmet')

app.use(helmet({
  frameguard: {
    action: 'deny'  // 或 'sameorigin'
  },
  contentSecurityPolicy: {
    directives: {
      frameAncestors: ["'none'"]  // 或 ["'self'"] 或 ["'self'", "https://trusted.com"]
    }
  }
}))
```

```javascript
// ✅ Nginx 配置
/*
add_header X-Frame-Options "SAMEORIGIN" always;
add_header Content-Security-Policy "frame-ancestors 'self'" always;
*/
```

```javascript
// ✅ 客户端检测（额外防护）
if (window.top !== window.self) {
  // 检测到被嵌入 iframe
  // 跳出 iframe
  window.top.location = window.self.location
}

// ✅ 使用 frame-busting 技术
(function() {
  if (window.top !== window.self) {
    window.top.location = window.self.location
  }
})()
```

**反例**:
```javascript
// ❌ 没有配置任何防护
// 页面可以被任意网站嵌入 iframe

// ❌ 配置错误
app.use((req, res, next) => {
  res.setHeader('X-Frame-Options', 'ALLOWALL')  // ❌ 不存在此值
  next()
})

// ❌ 客户端防护可以被绕过
if (window.top !== window.self) {
  // ❌ 攻击者可以禁用 JavaScript 绕过此检测
  alert('检测到点击劫持')
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 点击劫持攻击
- 用户被诱导执行恶意操作
- 账户被劫持
- 钓鱼攻击

**修复建议**:
1. 配置 `X-Frame-Options: DENY` 或 `SAMEORIGIN`
2. 使用 CSP `frame-ancestors` 指令（推荐）
3. 根据业务需求选择合适的策略
4. 额外添加客户端检测（辅助防护）
5. 定期检查配置是否生效

---

### 🟡 WEB-SEC-010: CORS 配置安全

**规则描述**:
跨域资源共享（CORS）配置必须严格限制允许的源，不能使用 `*` 通配符，避免 CSRF 攻击和数据泄露。

**检查要点**:
- [ ] CORS 是否配置了具体的源
- [ ] 是否避免使用 * 通配符
- [ ] 是否配置了 credentials
- [ ] 是否限制了 HTTP 方法

**正例**:
```javascript
// ✅ 服务端配置 CORS（Node.js + Express）
const cors = require('cors')

// 白名单配置
const whitelist = [
  'https://example.com',
  'https://app.example.com',
  'http://localhost:3000'  // 开发环境
]

const corsOptions = {
  origin: function(origin, callback) {
    // 检查来源是否在白名单中
    if (!origin || whitelist.indexOf(origin) !== -1) {
      callback(null, true)
    } else {
      callback(new Error('不允许的 CORS 来源'))
    }
  },
  credentials: true,  // 允许携带 Cookie
  methods: ['GET', 'POST', 'PUT', 'DELETE'],  // 限制允许的 HTTP 方法
  allowedHeaders: ['Content-Type', 'Authorization'],  // 限制允许的请求头
  maxAge: 86400  // 预检请求缓存时间（秒）
}

app.use(cors(corsOptions))

// ✅ 手动配置 CORS
app.use((req, res, next) => {
  const origin = req.headers.origin

  if (whitelist.includes(origin)) {
    res.setHeader('Access-Control-Allow-Origin', origin)
    res.setHeader('Access-Control-Allow-Credentials', 'true')
    res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE')
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization')
  }

  // 处理预检请求
  if (req.method === 'OPTIONS') {
    return res.sendStatus(204)
  }

  next()
})
```

```javascript
// ✅ 环境变量管理 CORS 配置
const allowedOrigins = process.env.ALLOWED_ORIGINS
  ? process.env.ALLOWED_ORIGINS.split(',')
  : ['http://localhost:3000']

const corsOptions = {
  origin: allowedOrigins,
  credentials: true
}

app.use(cors(corsOptions))
```

**反例**:
```javascript
// ❌ 使用 * 通配符（不安全）
app.use((req, res, next) => {
  res.setHeader('Access-Control-Allow-Origin', '*')  // ❌ 允许所有来源
  res.setHeader('Access-Control-Allow-Methods', '*')  // ❌ 允许所有方法
  next()
})

// ❌ credentials 与 * 同时使用（浏览器会报错）
res.setHeader('Access-Control-Allow-Origin', '*')
res.setHeader('Access-Control-Allow-Credentials', 'true')  // ❌ 浏览器会阻止

// ❌ 直接使用请求头中的 origin
app.use((req, res, next) => {
  // ❌ 不验证，直接允许所有来源
  res.setHeader('Access-Control-Allow-Origin', req.headers.origin)
  next()
})
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- CSRF 攻击风险
- 数据泄露风险
- 未授权访问
- API 被滥用

**修复建议**:
1. 使用白名单配置允许的源
2. 避免使用 `*` 通配符
3. 限制允许的 HTTP 方法
4. 限制允许的请求头
5. 使用环境变量管理 CORS 配置
6. 开发环境和生产环境分别配置

---

### 🟡 WEB-SEC-011: 安全的随机数生成

**规则描述**:
生成随机数用于安全目的（Token、密钥、验证码等）时，必须使用密码学安全的随机数生成器，不能使用 `Math.random()`。

**检查要点**:
- [ ] 是否使用了密码学安全的随机数
- [ ] 是否避免使用 Math.random
- [ ] 随机数长度是否足够
- [ ] 是否用于安全目的

**正例**:
```javascript
// ✅ 浏览器环境：使用 crypto.getRandomValues()
function generateSecureToken(length = 32) {
  const array = new Uint8Array(length)
  crypto.getRandomValues(array)
  return Array.from(array, byte => byte.toString(16).padStart(2, '0')).join('')
}

const token = generateSecureToken(32)  // 64位十六进制字符串

// ✅ 生成随机 UUID
function generateUUID() {
  return crypto.randomUUID()
}

const uuid = generateUUID()  // e.g., '9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d'

// ✅ Node.js 环境：使用 crypto 模块
const crypto = require('crypto')

function generateSecureToken(length = 32) {
  return crypto.randomBytes(length).toString('hex')
}

const token = generateSecureToken(32)  // 64位十六进制字符串

// ✅ 生成随机字符串
function generateRandomString(length = 16) {
  const upper = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
  const lower = 'abcdefghijklmnopqrstuvwxyz'
  const digits = '0123456789'
  const charset = upper + lower + digits
  const array = new Uint8Array(length)
  crypto.getRandomValues(array)

  return Array.from(array, byte => charset[byte % charset.length]).join('')
}

const randomStr = generateRandomString(16)

// ✅ 生成验证码
function generateVerificationCode(length = 6) {
  const array = new Uint8Array(length)
  crypto.getRandomValues(array)

  return Array.from(array, byte => (byte % 10).toString()).join('')
}

const code = generateVerificationCode(6)  // e.g., '742519'
```

**反例**:
```javascript
// ❌ 使用 Math.random() 生成 Token（不安全）
function generateToken() {
  return Math.random().toString(36).substring(2)  // ❌ 可预测
}

// ❌ 使用时间戳（不安全）
function generateToken() {
  return Date.now().toString()  // ❌ 可预测
}

// ❌ 使用简单的随机数（不安全）
function generateVerificationCode() {
  return Math.floor(Math.random() * 1000000).toString().padStart(6, '0')  // ❌ 不够随机
}

// ❌ 随机数长度不足
function generateToken() {
  const array = new Uint8Array(4)  // ❌ 长度太短，容易被暴力破解
  crypto.getRandomValues(array)
  return Array.from(array, byte => byte.toString(16)).join('')
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- Token 可被预测和伪造
- 验证码可被猜测
- 会话劫持风险
- 密码重置漏洞

**修复建议**:
1. 使用 `crypto.getRandomValues()` （浏览器）
2. 使用 `crypto.randomBytes()` （Node.js）
3. 避免使用 `Math.random()`
4. Token 长度至少 32 字节（256 位）
5. 验证码使用密码学随机数
6. 理解 Math.random() 的局限性

---

## 参考资料

- OWASP Top 10: https://owasp.org/www-project-top-ten/
- MDN Web Security: https://developer.mozilla.org/en-US/docs/Web/Security
- OWASP Cheat Sheet: https://cheatsheetseries.owasp.org/
- 公司内部安全开发规范: https://kb.example.com/page/2747146127
