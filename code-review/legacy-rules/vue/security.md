# Vue 安全规范

> 基于 OWASP 安全标准和公司内部安全开发规范

本文件定义 Vue.js 开发的安全规范，包括 XSS 防护、CSRF 防护、数据安全、依赖安全等核心安全规则。

---

## 规则索引

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| VUE-SEC-001 | 禁止直接使用 v-html 渲染用户输入 | 🔴 |
| VUE-SEC-002 | 使用 DOMPurify 清理 HTML 内容 | 🔴 |
| VUE-SEC-003 | CSRF Token 防护 | 🔴 |
| VUE-SEC-004 | 敏感数据不存储在 localStorage | 🔴 |
| VUE-SEC-005 | 输入验证（客户端+服务端） | 🟡 |
| VUE-SEC-006 | 路由权限控制 | 🔴 |
| VUE-SEC-007 | 依赖安全（npm audit） | 🟡 |
| VUE-SEC-008 | 环境变量安全使用 | 🟡 |
| VUE-SEC-009 | Content Security Policy | 🟡 |
| VUE-SEC-010 | 避免 eval 和 Function 构造函数 | 🔴 |

---

## 规则详情

### 🔴 VUE-SEC-001: 禁止直接使用 v-html 渲染用户输入

**规则描述**:
禁止使用 `v-html` 直接渲染用户输入的内容，这会导致 XSS（跨站脚本攻击）漏洞，攻击者可以注入恶意脚本。

**检查要点**:
- [ ] 是否使用了 v-html
- [ ] v-html 的内容是否来自用户输入
- [ ] 是否对内容进行了清理
- [ ] 是否可以使用其他方式替代

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 使用文本插值，自动转义 HTML -->
    <p>{{ userComment }}</p>

    <!-- ✅ 使用组件渲染富文本 -->
    <RichTextViewer :content="articleContent" />

    <!-- ✅ 如果必须使用 v-html，使用 DOMPurify 清理 -->
    <div v-html="sanitizedHtml"></div>
  </div>
</template>

<script>
import DOMPurify from 'dompurify'

export default {
  data() {
    return {
      userComment: '用户评论内容',
      articleContent: '<p>文章内容</p>',
      rawHtml: '<p>富文本内容</p>'
    }
  },
  computed: {
    // ✅ 使用 DOMPurify 清理 HTML
    sanitizedHtml() {
      return DOMPurify.sanitize(this.rawHtml, {
        ALLOWED_TAGS: ['p', 'br', 'strong', 'em', 'a'],
        ALLOWED_ATTR: ['href', 'title']
      })
    }
  }
}
</script>
```

**反例**:
```vue
<template>
  <div>
    <!-- ❌ 直接使用 v-html 渲染用户输入 -->
    <div v-html="userComment"></div>

    <!-- ❌ 渲染来自 API 的 HTML 内容 -->
    <div v-html="apiResponse.content"></div>

    <!-- ❌ 渲染 URL 参数中的 HTML -->
    <div v-html="$route.query.content"></div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      // 用户输入的内容，可能包含恶意脚本
      userComment: '<script>alert("XSS攻击")</script>',
      apiResponse: {
        content: '<img src=x onerror="alert(\'XSS\')">'
      }
    }
  }
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- 严重的 XSS 安全漏洞
- 攻击者可以窃取用户 Cookie
- 攻击者可以劫持用户会话
- 攻击者可以篡改页面内容
- 攻击者可以重定向用户到恶意网站

**修复建议**:
1. 优先使用 `{{ }}` 文本插值，Vue 会自动转义
2. 如果必须渲染 HTML，使用 DOMPurify 清理
3. 限制允许的 HTML 标签和属性
4. 对用户输入进行严格过滤
5. 使用 CSP（Content Security Policy）增强防护

---

### 🔴 VUE-SEC-002: 使用 DOMPurify 清理 HTML 内容

**规则描述**:
如果必须渲染 HTML 内容，必须使用 DOMPurify 等专业的 HTML 清理库进行过滤，防止 XSS 攻击。

**检查要点**:
- [ ] 是否安装了 DOMPurify
- [ ] 是否配置了白名单
- [ ] 是否清理了所有用户输入的 HTML
- [ ] 是否定期更新 DOMPurify 版本

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 使用清理后的 HTML -->
    <div v-html="sanitizedContent"></div>

    <!-- ✅ 富文本编辑器内容清理 -->
    <div class="article-content" v-html="sanitizedArticle"></div>
  </div>
</template>

<script>
import DOMPurify from 'dompurify'

export default {
  data() {
    return {
      rawContent: '',
      rawArticle: ''
    }
  },
  computed: {
    // ✅ 使用 DOMPurify 清理，配置白名单
    sanitizedContent() {
      return DOMPurify.sanitize(this.rawContent, {
        ALLOWED_TAGS: ['p', 'br', 'strong', 'em', 'u', 'a', 'ul', 'ol', 'li'],
        ALLOWED_ATTR: ['href', 'title', 'target'],
        ALLOW_DATA_ATTR: false,
        FORBID_TAGS: ['script', 'iframe', 'object', 'embed']
      })
    },

    sanitizedArticle() {
      // ✅ 针对不同场景配置不同的清理规则
      return DOMPurify.sanitize(this.rawArticle, {
        ALLOWED_TAGS: ['p', 'h1', 'h2', 'h3', 'br', 'strong', 'em', 'a', 'img', 'ul', 'ol', 'li', 'blockquote', 'code', 'pre'],
        ALLOWED_ATTR: ['href', 'title', 'target', 'src', 'alt', 'class'],
        ALLOW_DATA_ATTR: false
      })
    }
  },
  methods: {
    // ✅ 提交前也要清理
    async submitContent() {
      const cleanContent = DOMPurify.sanitize(this.rawContent)
      await api.submit({ content: cleanContent })
    }
  }
}
</script>
```

**反例**:
```vue
<template>
  <div>
    <!-- ❌ 直接渲染未清理的 HTML -->
    <div v-html="rawContent"></div>

    <!-- ❌ 使用不安全的自定义清理函数 -->
    <div v-html="customSanitize(rawContent)"></div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      rawContent: '<p>内容</p>'
    }
  },
  methods: {
    // ❌ 不安全的自定义清理函数
    customSanitize(html) {
      // 简单的替换无法防御所有 XSS 攻击
      return html.replace(/<script>/g, '').replace(/<\/script>/g, '')
    }
  }
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- 防止 XSS 攻击
- 保护用户数据安全
- 防止恶意脚本注入
- 符合安全开发规范

**修复建议**:
1. 安装 DOMPurify：`npm install dompurify`
2. 为不同场景配置不同的白名单
3. 禁止危险标签：script, iframe, object, embed
4. 禁止危险属性：onerror, onclick 等事件处理器
5. 定期更新 DOMPurify 到最新版本

---

### 🔴 VUE-SEC-003: CSRF Token 防护

**规则描述**:
所有修改数据的请求（POST、PUT、DELETE）必须携带 CSRF Token，防止跨站请求伪造攻击。

**检查要点**:
- [ ] POST/PUT/DELETE 请求是否携带 CSRF Token
- [ ] Token 是否在服务端验证
- [ ] Token 是否随机生成且唯一
- [ ] Token 是否有过期时间

**正例**:
```vue
<template>
  <form @submit.prevent="handleSubmit">
    <input v-model="formData.username" type="text" />
    <input v-model="formData.password" type="password" />
    <button type="submit">登录</button>
  </form>
</template>

<script>
import axios from 'axios'

// ✅ 配置 axios 全局拦截器，自动添加 CSRF Token
axios.interceptors.request.use(config => {
  // 从 cookie 或 meta 标签获取 CSRF Token
  const token = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') ||
                getCookie('csrftoken')

  if (token && ['post', 'put', 'delete', 'patch'].includes(config.method?.toLowerCase())) {
    // ✅ 添加 CSRF Token 到请求头
    config.headers['X-CSRF-Token'] = token
  }

  return config
})

export default {
  data() {
    return {
      formData: {
        username: '',
        password: ''
      }
    }
  },
  methods: {
    async handleSubmit() {
      try {
        // ✅ POST 请求会自动携带 CSRF Token
        const response = await axios.post('/api/login', this.formData)
        console.log('登录成功', response.data)
      } catch (error) {
        console.error('登录失败', error)
      }
    }
  }
}

// 获取 Cookie 的辅助函数
function getCookie(name) {
  const value = `; ${document.cookie}`
  const parts = value.split(`; ${name}=`)
  if (parts.length === 2) return parts.pop().split(';').shift()
}
</script>
```

```vue
<!-- ✅ 在 index.html 中设置 CSRF Token -->
<!DOCTYPE html>
<html>
  <head>
    <meta name="csrf-token" content="<%= csrfToken %>">
  </head>
  <body>
    <div id="app"></div>
  </body>
</html>
```

**反例**:
```vue
<script>
import axios from 'axios'

export default {
  methods: {
    async handleSubmit() {
      // ❌ POST 请求没有携带 CSRF Token
      await axios.post('/api/delete-account', {
        userId: this.userId
      })
    },

    async deleteItem() {
      // ❌ DELETE 请求没有 CSRF 防护
      await fetch('/api/items/' + this.itemId, {
        method: 'DELETE'
      })
    }
  }
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- 防止 CSRF 攻击
- 防止用户账户被劫持
- 防止未授权的数据修改
- 保护敏感操作

**修复建议**:
1. 在服务端生成 CSRF Token
2. 将 Token 存储在 Cookie 或 meta 标签中
3. 前端请求时自动添加 Token
4. 服务端验证 Token 的有效性
5. Token 应该随机生成且有过期时间

---

### 🔴 VUE-SEC-004: 敏感数据不存储在 localStorage

**规则描述**:
禁止在 localStorage 或 sessionStorage 中存储敏感信息（如 Token、密码、个人隐私数据），应该使用 httpOnly Cookie。

**检查要点**:
- [ ] localStorage 是否存储了敏感数据
- [ ] Token 是否存储在 localStorage
- [ ] 密码是否存储在本地
- [ ] 是否使用 httpOnly Cookie

**正例**:
```vue
<script>
import axios from 'axios'

// ✅ 使用 httpOnly Cookie 存储 Token（服务端设置）
// Set-Cookie: token=xxx; HttpOnly; Secure; SameSite=Strict

export default {
  data() {
    return {
      // ✅ 非敏感数据可以存储在 localStorage
      theme: localStorage.getItem('theme') || 'light',
      language: localStorage.getItem('language') || 'zh-CN'
    }
  },
  methods: {
    async login(username, password) {
      try {
        // ✅ 登录后，Token 由服务端通过 httpOnly Cookie 返回
        const response = await axios.post('/api/login', {
          username,
          password
        }, {
          withCredentials: true  // ✅ 允许携带 Cookie
        })

        // ✅ 不存储敏感信息，只存储用户名等非敏感数据
        localStorage.setItem('username', response.data.username)
        localStorage.setItem('userId', response.data.userId)

        this.$router.push('/dashboard')
      } catch (error) {
        console.error('登录失败', error)
      }
    },

    logout() {
      // ✅ 清除非敏感数据
      localStorage.removeItem('username')
      localStorage.removeItem('userId')

      // Token 由服务端清除（清除 Cookie）
      axios.post('/api/logout', {}, { withCredentials: true })
    },

    // ✅ 可以存储用户偏好设置
    savePreferences() {
      localStorage.setItem('theme', this.theme)
      localStorage.setItem('language', this.language)
    }
  }
}
</script>
```

**反例**:
```vue
<script>
export default {
  methods: {
    async login(username, password) {
      const response = await axios.post('/api/login', { username, password })

      // ❌ 存储 Token 在 localStorage，容易被 XSS 攻击窃取
      localStorage.setItem('token', response.data.token)

      // ❌ 存储敏感信息
      localStorage.setItem('userPassword', password)
      localStorage.setItem('userPhone', response.data.phone)
      localStorage.setItem('userIdCard', response.data.idCard)
      localStorage.setItem('bankAccount', response.data.bankAccount)
    },

    makeRequest() {
      // ❌ 从 localStorage 读取 Token
      const token = localStorage.getItem('token')
      axios.get('/api/data', {
        headers: { Authorization: `Bearer ${token}` }
      })
    }
  }
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- Token 被 XSS 攻击窃取
- 用户隐私数据泄露
- 账户被劫持
- 违反数据安全法规

**修复建议**:
1. Token 使用 httpOnly Cookie 存储（服务端设置）
2. 禁止在 localStorage 存储敏感数据
3. 可以存储非敏感的用户偏好设置
4. 使用 Secure 和 SameSite 属性增强 Cookie 安全
5. 定期清理本地存储的数据

---

### 🟡 VUE-SEC-005: 输入验证（客户端+服务端）

**规则描述**:
所有用户输入必须进行验证，客户端验证提升用户体验，服务端验证保证安全性，两者缺一不可。

**检查要点**:
- [ ] 是否有客户端表单验证
- [ ] 是否有服务端验证
- [ ] 验证规则是否完整
- [ ] 错误提示是否友好

**正例**:
```vue
<template>
  <form @submit.prevent="handleSubmit">
    <!-- ✅ 客户端验证 -->
    <div>
      <label>用户名（4-20位字母数字）</label>
      <input
        v-model="form.username"
        @blur="validateUsername"
        :class="{ 'error': errors.username }"
      />
      <span class="error-message">{{ errors.username }}</span>
    </div>

    <div>
      <label>邮箱</label>
      <input
        v-model="form.email"
        type="email"
        @blur="validateEmail"
        :class="{ 'error': errors.email }"
      />
      <span class="error-message">{{ errors.email }}</span>
    </div>

    <div>
      <label>年龄（1-150）</label>
      <input
        v-model.number="form.age"
        type="number"
        @blur="validateAge"
        :class="{ 'error': errors.age }"
      />
      <span class="error-message">{{ errors.age }}</span>
    </div>

    <button type="submit" :disabled="hasErrors">提交</button>
  </form>
</template>

<script>
import axios from 'axios'

export default {
  data() {
    return {
      form: {
        username: '',
        email: '',
        age: null
      },
      errors: {
        username: '',
        email: '',
        age: ''
      }
    }
  },
  computed: {
    hasErrors() {
      return Object.values(this.errors).some(error => error !== '')
    }
  },
  methods: {
    // ✅ 客户端验证
    validateUsername() {
      const username = this.form.username
      if (!username) {
        this.errors.username = '用户名不能为空'
      } else if (!/^[a-zA-Z0-9]{4,20}$/.test(username)) {
        this.errors.username = '用户名必须是4-20位字母或数字'
      } else {
        this.errors.username = ''
      }
    },

    validateEmail() {
      const email = this.form.email
      if (!email) {
        this.errors.email = '邮箱不能为空'
      } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        this.errors.email = '邮箱格式不正确'
      } else {
        this.errors.email = ''
      }
    },

    validateAge() {
      const age = this.form.age
      if (age === null || age === '') {
        this.errors.age = '年龄不能为空'
      } else if (age < 1 || age > 150) {
        this.errors.age = '年龄必须在1-150之间'
      } else {
        this.errors.age = ''
      }
    },

    async handleSubmit() {
      // ✅ 提交前再次验证
      this.validateUsername()
      this.validateEmail()
      this.validateAge()

      if (this.hasErrors) {
        return
      }

      try {
        // ✅ 服务端也会进行验证
        const response = await axios.post('/api/register', this.form)
        console.log('注册成功', response.data)
      } catch (error) {
        // ✅ 处理服务端验证错误
        if (error.response?.data?.errors) {
          this.errors = { ...this.errors, ...error.response.data.errors }
        }
      }
    }
  }
}
</script>

<style scoped>
.error {
  border-color: red;
}
.error-message {
  color: red;
  font-size: 12px;
}
</style>
```

**反例**:
```vue
<template>
  <form @submit.prevent="handleSubmit">
    <!-- ❌ 没有客户端验证 -->
    <input v-model="form.username" />
    <input v-model="form.email" />
    <input v-model="form.age" type="number" />
    <button type="submit">提交</button>
  </form>
</template>

<script>
export default {
  data() {
    return {
      form: {
        username: '',
        email: '',
        age: null
      }
    }
  },
  methods: {
    async handleSubmit() {
      // ❌ 没有客户端验证，直接提交
      await axios.post('/api/register', this.form)
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响用户体验
- 服务端压力增大
- 可能提交无效数据
- 安全风险

**修复建议**:
1. 客户端验证：提升用户体验，及时反馈错误
2. 服务端验证：保证数据安全，不信任客户端
3. 验证规则应该一致
4. 使用验证库（如 VeeValidate, Vuelidate）
5. 错误提示友好且具体

---

### 🔴 VUE-SEC-006: 路由权限控制

**规则描述**:
必须实现路由级别的权限控制，防止未授权用户访问敏感页面，权限验证应该在前端和后端同时进行。

**检查要点**:
- [ ] 是否有路由守卫
- [ ] 是否验证用户权限
- [ ] 是否有角色控制
- [ ] 后端是否也有权限验证

**正例**:
```vue
<!-- router/index.js -->
<script>
import { createRouter, createWebHistory } from 'vue-router'
import store from '@/store'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/Home.vue'),
    meta: { requiresAuth: false }  // ✅ 公开页面
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('@/views/Dashboard.vue'),
    meta: { requiresAuth: true }  // ✅ 需要登录
  },
  {
    path: '/admin',
    name: 'Admin',
    component: () => import('@/views/Admin.vue'),
    meta: {
      requiresAuth: true,
      roles: ['admin']  // ✅ 需要管理员权限
    }
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('@/views/Settings.vue'),
    meta: {
      requiresAuth: true,
      roles: ['admin', 'editor']  // ✅ 需要特定角色
    }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// ✅ 全局路由守卫
router.beforeEach(async (to, from, next) => {
  const requiresAuth = to.matched.some(record => record.meta.requiresAuth)
  const requiredRoles = to.meta.roles

  // 检查是否需要登录
  if (requiresAuth) {
    const isLoggedIn = store.getters.isLoggedIn

    if (!isLoggedIn) {
      // ✅ 未登录，重定向到登录页
      next({
        name: 'Login',
        query: { redirect: to.fullPath }
      })
      return
    }

    // 检查角色权限
    if (requiredRoles) {
      const userRole = store.getters.userRole

      if (!requiredRoles.includes(userRole)) {
        // ✅ 权限不足，重定向到无权限页面
        next({ name: 'Forbidden' })
        return
      }
    }
  }

  next()
})

export default router
</script>

<!-- views/Admin.vue -->
<script>
export default {
  name: 'Admin',
  async created() {
    try {
      // ✅ 后端也要验证权限
      const response = await axios.get('/api/admin/data')
      this.data = response.data
    } catch (error) {
      if (error.response?.status === 403) {
        // 权限不足
        this.$router.push({ name: 'Forbidden' })
      }
    }
  }
}
</script>
```

**反例**:
```vue
<!-- router/index.js -->
<script>
const routes = [
  {
    path: '/admin',
    name: 'Admin',
    component: () => import('@/views/Admin.vue')
    // ❌ 没有权限控制
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// ❌ 没有路由守卫

export default router
</script>

<!-- views/Admin.vue -->
<script>
export default {
  async created() {
    // ❌ 直接请求敏感数据，没有权限检查
    const response = await axios.get('/api/admin/data')
    this.data = response.data
  }
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- 未授权用户访问敏感页面
- 数据泄露风险
- 权限绕过漏洞
- 违反安全规范

**修复建议**:
1. 使用路由守卫验证用户登录状态
2. 在路由 meta 中定义所需权限
3. 实现基于角色的访问控制（RBAC）
4. 后端必须同时验证权限
5. 权限不足时友好提示并重定向

---

### 🟡 VUE-SEC-007: 依赖安全（npm audit）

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

# ✅ 查看详细的漏洞信息
npm audit --json

# ✅ 更新有漏洞的依赖
npm update

# ✅ 检查过时的包
npm outdated
```

```json
// ✅ package.json 中使用固定版本或安全范围
{
  "dependencies": {
    "vue": "^3.3.0",
    "axios": "^1.4.0",
    "vue-router": "^4.2.0"
  },
  "devDependencies": {
    "@vue/cli-service": "^5.0.0"
  },
  "scripts": {
    "audit": "npm audit",
    "audit:fix": "npm audit fix",
    "outdated": "npm outdated"
  }
}
```

```yaml
# ✅ 配置 CI/CD 自动检查依赖安全
# .github/workflows/security.yml
name: Security Audit

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]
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
```

**反例**:
```json
// ❌ 使用过时的依赖版本
{
  "dependencies": {
    "vue": "2.5.0",  // ❌ 旧版本，有已知漏洞
    "axios": "0.18.0",  // ❌ 旧版本
    "lodash": "4.17.0"  // ❌ 已知 XSS 漏洞
  }
}
```

```bash
# ❌ 忽略安全警告
npm audit --force

# ❌ 从不更新依赖
# 项目运行多年，依赖版本从未更新
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 依赖包存在安全漏洞
- 可能被攻击者利用
- 数据泄露风险
- 违反安全规范

**修复建议**:
1. 每周运行 `npm audit` 检查漏洞
2. 优先修复高危和严重漏洞
3. 定期更新依赖到最新稳定版
4. 在 CI/CD 中集成安全检查
5. 使用 Snyk 或 Dependabot 自动监控

---

### 🟡 VUE-SEC-008: 环境变量安全使用

**规则描述**:
敏感配置信息（API 密钥、数据库密码等）必须使用环境变量管理，禁止硬编码在代码中或提交到版本控制。

**检查要点**:
- [ ] 敏感信息是否使用环境变量
- [ ] .env 文件是否加入 .gitignore
- [ ] 是否区分开发和生产环境
- [ ] 环境变量是否以 VUE_APP_ 开头

**正例**:
```bash
# ✅ .env 文件（不提交到 Git）
VUE_APP_API_BASE_URL=https://api.example.com
VUE_APP_MAP_KEY=your-map-api-key
VUE_APP_ANALYTICS_ID=your-analytics-id
```

```bash
# ✅ .env.development（开发环境）
VUE_APP_API_BASE_URL=http://localhost:3000
VUE_APP_DEBUG=true
```

```bash
# ✅ .env.production（生产环境）
VUE_APP_API_BASE_URL=https://api.production.com
VUE_APP_DEBUG=false
```

```bash
# ✅ .gitignore
.env
.env.local
.env.*.local
```

```vue
<!-- ✅ 使用环境变量 -->
<script>
import axios from 'axios'

// ✅ 从环境变量读取配置
const API_BASE_URL = process.env.VUE_APP_API_BASE_URL
const MAP_KEY = process.env.VUE_APP_MAP_KEY

axios.defaults.baseURL = API_BASE_URL

export default {
  data() {
    return {
      mapConfig: {
        key: MAP_KEY
      }
    }
  },
  methods: {
    async fetchData() {
      // ✅ API URL 从环境变量读取
      const response = await axios.get('/api/data')
      return response.data
    }
  }
}
</script>
```

**反例**:
```vue
<script>
import axios from 'axios'

// ❌ 硬编码 API 密钥
const API_KEY = '***'
const DATABASE_PASSWORD = '***'

axios.defaults.baseURL = 'https://api.example.com'
axios.defaults.headers.common['Authorization'] = `Bearer ${API_KEY}`

export default {
  data() {
    return {
      // ❌ 硬编码敏感信息
      dbConfig: {
        host: 'db.example.com',
        user: 'admin',
        password: '***'
      }
    }
  }
}
</script>
```

```bash
# ❌ .env 文件提交到 Git
git add .env
git commit -m "Add env file"
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 敏感信息泄露
- API 密钥被滥用
- 数据库被攻击
- 违反安全规范

**修复建议**:
1. 所有敏感配置使用环境变量
2. .env 文件加入 .gitignore
3. 提供 .env.example 作为模板
4. 区分开发、测试、生产环境
5. Vue CLI 环境变量必须以 VUE_APP_ 开头

---

### 🟡 VUE-SEC-009: Content Security Policy

**规则描述**:
配置 Content Security Policy (CSP) 策略，限制资源加载来源，防止 XSS 攻击和数据注入。

**检查要点**:
- [ ] 是否配置了 CSP
- [ ] 是否限制了脚本来源
- [ ] 是否禁用了 inline script
- [ ] 是否配置了 report-uri

**正例**:
```html
<!-- ✅ 在 index.html 中配置 CSP -->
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
               report-uri /csp-report">
    <title>My App</title>
  </head>
  <body>
    <div id="app"></div>
  </body>
</html>
```

```javascript
// ✅ 服务端配置 CSP（Express）
app.use((req, res, next) => {
  res.setHeader(
    'Content-Security-Policy',
    "default-src 'self'; " +
    "script-src 'self' https://cdn.example.com; " +
    "style-src 'self' 'unsafe-inline'; " +
    "img-src 'self' data: https:; " +
    "font-src 'self' https://cdn.example.com; " +
    "connect-src 'self' https://api.example.com; " +
    "frame-src 'none'; " +
    "object-src 'none'"
  )
  next()
})
```

```vue
<!-- ✅ 避免使用 inline script 和 inline style -->
<template>
  <div :class="containerClass">
    <!-- ✅ 使用 class 而不是 inline style -->
    <p class="text-primary">{{ message }}</p>
  </div>
</template>

<script>
// ✅ 使用外部脚本
export default {
  data() {
    return {
      message: 'Hello'
    }
  }
}
</script>

<style scoped>
/* ✅ 使用外部样式 */
.container {
  padding: 20px;
}
.text-primary {
  color: #007bff;
}
</style>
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
    <div id="app"></div>
    <!-- ❌ inline script -->
    <script>
      console.log('Inline script')
    </script>
  </body>
</html>
```

```vue
<template>
  <!-- ❌ inline style -->
  <div style="padding: 20px; color: red;">
    {{ message }}
  </div>
</template>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 增强 XSS 防护
- 防止恶意脚本注入
- 限制资源加载来源
- 提高整体安全性

**修复建议**:
1. 配置严格的 CSP 策略
2. 禁用 unsafe-inline（inline script 和 inline style）
3. 限制资源加载来源
4. 配置 report-uri 监控违规行为
5. 逐步迁移，先使用 report-only 模式

---

### 🔴 VUE-SEC-010: 避免 eval 和 Function 构造函数

**规则描述**:
禁止使用 `eval()`、`new Function()`、`setTimeout(string)` 等动态执行代码的方式，这会导致代码注入漏洞。

**检查要点**:
- [ ] 是否使用了 eval
- [ ] 是否使用了 new Function
- [ ] setTimeout/setInterval 是否传入字符串
- [ ] 是否有其他动态执行代码的方式

**正例**:
```vue
<script>
export default {
  data() {
    return {
      userInput: '',
      result: 0
    }
  },
  methods: {
    // ✅ 使用安全的方式处理用户输入
    calculate() {
      const allowedOperations = {
        'add': (a, b) => a + b,
        'subtract': (a, b) => a - b,
        'multiply': (a, b) => a * b,
        'divide': (a, b) => a / b
      }

      const operation = this.userInput.operation
      const a = Number(this.userInput.a)
      const b = Number(this.userInput.b)

      if (allowedOperations[operation]) {
        this.result = allowedOperations[operation](a, b)
      }
    },

    // ✅ 使用函数引用而不是字符串
    delayedAction() {
      setTimeout(() => {
        console.log('Delayed action')
      }, 1000)
    },

    // ✅ 使用 JSON.parse 解析 JSON
    parseData(jsonString) {
      try {
        return JSON.parse(jsonString)
      } catch (error) {
        console.error('Invalid JSON', error)
        return null
      }
    }
  }
}
</script>
```

**反例**:
```vue
<script>
export default {
  methods: {
    // ❌ 使用 eval 执行用户输入
    calculate() {
      const expression = this.userInput  // 用户输入: "alert('XSS')"
      this.result = eval(expression)  // ❌ 危险！
    },

    // ❌ 使用 new Function
    executeCode() {
      const code = this.userInput
      const fn = new Function('return ' + code)  // ❌ 危险！
      fn()
    },

    // ❌ setTimeout 传入字符串
    delayedAction() {
      const code = this.userInput
      setTimeout(code, 1000)  // ❌ 危险！
    },

    // ❌ 动态执行代码
    runUserCode() {
      const script = document.createElement('script')
      script.textContent = this.userInput  // ❌ 危险！
      document.body.appendChild(script)
    }
  }
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- 代码注入漏洞
- XSS 攻击
- 任意代码执行
- 数据泄露
- 系统被完全控制

**修复建议**:
1. 绝对禁止使用 eval()
2. 绝对禁止使用 new Function()
3. setTimeout/setInterval 使用函数引用
4. 使用白名单验证用户输入
5. 使用安全的替代方案（如 JSON.parse）
6. 配置 ESLint 规则 `no-eval` 自动检查

---

## 参考资料

- OWASP Top 10: https://owasp.org/www-project-top-ten/
- Vue 安全最佳实践: https://cn.vuejs.org/guide/best-practices/security.html
- DOMPurify: https://github.com/cure53/DOMPurify
- 公司内部安全开发规范: https://kb.example.com/page/2747146127
