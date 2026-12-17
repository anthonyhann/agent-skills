# Vue Router 规范

本文档定义 Vue Router 的使用规范，包括路由命名、参数传递、路由守卫、权限控制等。

**规则数量**: 7 条
**严重级别分布**: 🔴 Critical 2 条, 🟡 Suggestion 4 条, 🟢 Nice to Have 1 条

---

## 目录

1. [VUE-ROUTER-001: 路由命名规范](#vue-router-001-路由命名规范)
2. [VUE-ROUTER-002: 路由参数传递规范](#vue-router-002-路由参数传递规范)
3. [VUE-ROUTER-003: 路由守卫使用规范](#vue-router-003-路由守卫使用规范)
4. [VUE-ROUTER-004: 权限控制规范](#vue-router-004-权限控制规范)
5. [VUE-ROUTER-005: 懒加载路由组件](#vue-router-005-懒加载路由组件)
6. [VUE-ROUTER-006: 路由元信息规范](#vue-router-006-路由元信息规范)
7. [VUE-ROUTER-007: 404 和错误页面处理](#vue-router-007-404-和错误页面处理)

---

## 规则详情

### 🟡 VUE-ROUTER-001: 路由命名规范

**规则描述**:
路由的 `name` 和 `path` 应该清晰表达页面功能，使用 kebab-case 命名。

**检查要点**:
- [ ] 路由 `name` 是否使用 PascalCase
- [ ] 路由 `path` 是否使用 kebab-case
- [ ] 路由名称是否清晰表达页面功能
- [ ] 是否避免使用缩写

**正例**:
```javascript
// router/index.js
const routes = [
  {
    path: '/user',
    name: 'User',
    component: () => import('@/views/User.vue'),
    children: [
      {
        // ✅ 路由名称使用 PascalCase
        name: 'UserProfile',
        // ✅ 路由路径使用 kebab-case
        path: 'profile',
        component: () => import('@/views/user/Profile.vue')
      },
      {
        name: 'UserSettings',
        path: 'settings',
        component: () => import('@/views/user/Settings.vue')
      }
    ]
  },
  {
    path: '/order',
    name: 'Order',
    component: () => import('@/views/Order.vue'),
    children: [
      {
        name: 'OrderList',
        path: 'list',
        component: () => import('@/views/order/List.vue')
      },
      {
        name: 'OrderDetail',
        path: 'detail/:id',
        component: () => import('@/views/order/Detail.vue')
      }
    ]
  }
]
```

**反例**:
```javascript
const routes = [
  {
    // ❌ 路径使用驼峰命名
    path: '/userProfile',
    // ❌ 名称使用 kebab-case
    name: 'user-profile',
    component: () => import('@/views/UserProfile.vue')
  },
  {
    // ❌ 使用缩写
    path: '/usr',
    name: 'usr',
    component: () => import('@/views/User.vue')
  },
  {
    // ❌ 路径不清晰
    path: '/p',
    name: 'P',
    component: () => import('@/views/Product.vue')
  }
]
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 路由可读性差
- 团队协作困难
- 维护成本高

**修复建议**:
1. 路由名称使用 PascalCase：`UserProfile`、`OrderList`

2. 路由路径使用 kebab-case：`/user-profile`、`/order-list`

3. 使用完整的单词，避免缩写

---

### 🟡 VUE-ROUTER-002: 路由参数传递规范

**规则描述**:
路由参数应该通过 `params` 或 `query` 传递，避免在 URL 中暴露敏感信息。

**检查要点**:
- [ ] 是否正确使用 `params` 和 `query`
- [ ] 是否避免在 URL 中暴露敏感信息
- [ ] 是否使用 `props` 解耦路由参数

**正例（使用 params）**:
```javascript
// router/index.js
const routes = [
  {
    path: '/user/:id',
    name: 'UserDetail',
    component: () => import('@/views/user/Detail.vue'),
    // ✅ 使用 props 解耦路由参数
    props: true
  }
]

// 组件中
export default {
  name: 'UserDetail',
  // ✅ 通过 props 接收参数
  props: {
    id: {
      type: String,
      required: true
    }
  },

  created() {
    console.log('User ID:', this.id)
  }
}

// 跳转
this.$router.push({ name: 'UserDetail', params: { id: '123' } })
```

**正例（使用 query）**:
```javascript
// router/index.js
const routes = [
  {
    path: '/search',
    name: 'Search',
    component: () => import('@/views/Search.vue'),
    // ✅ query 参数也可以通过 props 传递
    props: route => ({
      keyword: route.query.keyword,
      category: route.query.category
    })
  }
]

// 跳转
this.$router.push({
  name: 'Search',
  query: {
    keyword: 'vue',
    category: 'frontend'
  }
})
```

**反例**:
```javascript
// ❌ 在 URL 中暴露敏感信息
this.$router.push({
  path: '/user',
  query: {
    password: '***',  // ❌ 示例占位，敏感信息不应出现在 URL
    token: '<your-token>'  // ❌ Token 不应该在 URL 中
  }
})

// ❌ 直接从 $route 读取参数，耦合度高
export default {
  created() {
    // ❌ 组件与路由耦合
    const id = this.$route.params.id
  }
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 敏感信息泄露
- 组件与路由耦合
- 组件复用性差

**修复建议**:
1. 使用 `props: true` 解耦路由参数

2. 敏感信息通过 POST 请求或 Vuex 传递

3. 区分使用场景：
   - `params`: 必需参数，如 `/user/:id`
   - `query`: 可选参数，如 `/search?keyword=vue`

---

### 🔴 VUE-ROUTER-003: 路由守卫使用规范

**规则描述**:
正确使用路由守卫（beforeEach、beforeResolve、afterEach），避免在守卫中执行耗时操作。

**检查要点**:
- [ ] 是否正确使用 `next()` 方法
- [ ] 是否避免在守卫中执行耗时操作
- [ ] 是否处理守卫中的错误

**正例**:
```javascript
// router/index.js
import router from './router'
import store from './store'

// ✅ 全局前置守卫
router.beforeEach(async (to, from, next) => {
  // 设置页面标题
  document.title = to.meta.title || 'My App'

  // 检查是否需要登录
  if (to.meta.requiresAuth) {
    // ✅ 快速检查本地状态
    if (store.getters.isLoggedIn) {
      next()
    } else {
      // 跳转到登录页
      next({
        name: 'Login',
        query: { redirect: to.fullPath }
      })
    }
  } else {
    next()
  }
})

// ✅ 全局后置钩子
router.afterEach((to, from) => {
  // 页面跳转后的操作（如埋点）
  console.log('Navigate to:', to.path)
})
```

**组件内守卫正例**:
```vue
<script>
export default {
  name: 'UserEdit',

  // ✅ 组件内前置守卫
  beforeRouteEnter(to, from, next) {
    // 在渲染该组件的对应路由被确认前调用
    // 不能访问组件实例 this
    next(vm => {
      // 通过 vm 访问组件实例
      vm.fetchUserData(to.params.id)
    })
  },

  // ✅ 组件内更新守卫
  beforeRouteUpdate(to, from, next) {
    // 在当前路由改变，但该组件被复用时调用
    // 可以访问组件实例 this
    this.fetchUserData(to.params.id)
    next()
  },

  // ✅ 组件内离开守卫
  beforeRouteLeave(to, from, next) {
    // 导航离开该组件的对应路由时调用
    // 可以访问组件实例 this
    if (this.hasUnsavedChanges) {
      const answer = window.confirm('有未保存的更改，确定离开吗？')
      if (answer) {
        next()
      } else {
        next(false)
      }
    } else {
      next()
    }
  }
}
</script>
```

**反例**:
```javascript
// ❌ 未调用 next()
router.beforeEach((to, from, next) => {
  if (to.meta.requiresAuth) {
    // ❌ 忘记调用 next()，导航会被阻塞
  }
})

// ❌ 在守卫中执行耗时操作
router.beforeEach(async (to, from, next) => {
  // ❌ 每次导航都请求用户信息（耗时）
  const user = await fetchUserInfo()
  if (user) {
    next()
  } else {
    next('/login')
  }
})

// ❌ 多次调用 next()
router.beforeEach((to, from, next) => {
  if (to.meta.requiresAuth) {
    next('/login')
  }
  next()  // ❌ 重复调用
})
```

**严重级别**: 🔴 Critical

**影响范围**:
- **导航阻塞**: 未调用 `next()` 导致页面无法跳转
- **性能问题**: 守卫中执行耗时操作导致页面卡顿
- **逻辑错误**: 多次调用 `next()` 导致意外行为

**修复建议**:
1. 确保每个分支都调用 `next()`

2. 避免在守卫中执行耗时操作（如 API 请求）

3. 使用 Vuex 缓存用户状态，避免重复请求

4. 处理守卫中的错误：
   ```javascript
   router.beforeEach(async (to, from, next) => {
     try {
       // 守卫逻辑
       next()
     } catch (error) {
       console.error('Navigation error:', error)
       next(false)
     }
   })
   ```

---

### 🔴 VUE-ROUTER-004: 权限控制规范

**规则描述**:
使用路由元信息（meta）和路由守卫实现权限控制，避免在组件中重复权限判断。

**检查要点**:
- [ ] 是否使用 `meta` 定义权限
- [ ] 是否在路由守卫中统一判断权限
- [ ] 是否避免在组件中重复权限判断

**正例**:
```javascript
// router/index.js
const routes = [
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('@/views/Dashboard.vue'),
    meta: {
      // ✅ 定义权限要求
      requiresAuth: true,
      roles: ['admin', 'user']
    }
  },
  {
    path: '/admin',
    name: 'Admin',
    component: () => import('@/views/Admin.vue'),
    meta: {
      // ✅ 仅管理员可访问
      requiresAuth: true,
      roles: ['admin']
    }
  }
]

// ✅ 统一权限判断
router.beforeEach((to, from, next) => {
  const requiresAuth = to.meta.requiresAuth
  const requiredRoles = to.meta.roles
  const userRole = store.getters.userRole

  if (requiresAuth) {
    if (!store.getters.isLoggedIn) {
      // 未登录，跳转登录页
      next({ name: 'Login', query: { redirect: to.fullPath } })
      return
    }

    if (requiredRoles && !requiredRoles.includes(userRole)) {
      // 权限不足，跳转 403 页面
      next({ name: 'Forbidden' })
      return
    }
  }

  next()
})
```

**使用指令控制按钮权限**:
```vue
<template>
  <div>
    <!-- ✅ 使用自定义指令控制按钮显示 -->
    <button v-permission="['admin']">删除用户</button>
    <button v-permission="['admin', 'editor']">编辑内容</button>
  </div>
</template>

<script>
// directives/permission.js
export default {
  inserted(el, binding, vnode) {
    const { value } = binding
    const userRole = vnode.context.$store.getters.userRole

    if (value && value.length > 0) {
      const hasPermission = value.includes(userRole)
      if (!hasPermission) {
        el.parentNode && el.parentNode.removeChild(el)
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
  created() {
    // ❌ 在每个组件中重复权限判断
    if (!this.$store.getters.isLoggedIn) {
      this.$router.push('/login')
      return
    }

    if (this.$store.getters.userRole !== 'admin') {
      this.$router.push('/403')
      return
    }
  }
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- **安全漏洞**: 权限判断不统一，容易遗漏
- **代码重复**: 每个组件都要重复权限判断
- **维护困难**: 权限逻辑分散，难以维护

**修复建议**:
1. 在路由 `meta` 中定义权限要求

2. 在路由守卫中统一判断权限

3. 使用自定义指令控制按钮权限

---

### 🟡 VUE-ROUTER-005: 懒加载路由组件

**规则描述**:
使用懒加载（动态 import）加载路由组件，减少首屏加载时间。

**检查要点**:
- [ ] 是否使用懒加载加载路由组件
- [ ] 是否使用 webpack 的 magic comments 分组
- [ ] 是否避免在路由配置中直接 import 组件

**正例**:
```javascript
// router/index.js
const routes = [
  {
    path: '/user',
    name: 'User',
    // ✅ 使用懒加载
    component: () => import('@/views/User.vue')
  },
  {
    path: '/order',
    name: 'Order',
    // ✅ 使用 webpack magic comments 分组
    component: () => import(/* webpackChunkName: "order" */ '@/views/Order.vue')
  },
  {
    path: '/product',
    name: 'Product',
    // ✅ 同一组的组件会打包在一起
    component: () => import(/* webpackChunkName: "product" */ '@/views/Product.vue')
  }
]
```

**反例**:
```javascript
// ❌ 直接 import 组件
import User from '@/views/User.vue'
import Order from '@/views/Order.vue'

const routes = [
  {
    path: '/user',
    name: 'User',
    component: User  // ❌ 所有组件都会打包到主 bundle
  },
  {
    path: '/order',
    name: 'Order',
    component: Order  // ❌ 首屏加载时间增加
  }
]
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 首屏加载时间长
- 用户体验差
- 资源浪费

**修复建议**:
1. 使用懒加载加载所有路由组件

2. 使用 webpack magic comments 分组相关组件

3. 配置 webpack 的 `chunkFilename`：
   ```javascript
   // vue.config.js
   module.exports = {
     configureWebpack: {
       output: {
         chunkFilename: 'js/[name].[chunkhash:8].js'
       }
     }
   }
   ```

---

### 🟡 VUE-ROUTER-006: 路由元信息规范

**规则描述**:
合理使用路由元信息（meta），存储页面标题、权限、缓存等配置。

**检查要点**:
- [ ] 是否使用 `meta` 存储页面配置
- [ ] `meta` 字段是否清晰明了
- [ ] 是否避免在 `meta` 中存储大量数据

**正例**:
```javascript
// router/index.js
const routes = [
  {
    path: '/user/profile',
    name: 'UserProfile',
    component: () => import('@/views/user/Profile.vue'),
    meta: {
      // ✅ 页面标题
      title: '个人资料',
      // ✅ 是否需要登录
      requiresAuth: true,
      // ✅ 权限角色
      roles: ['user', 'admin'],
      // ✅ 是否缓存组件
      keepAlive: true,
      // ✅ 面包屑导航
      breadcrumb: [
        { name: '首页', path: '/' },
        { name: '用户中心', path: '/user' },
        { name: '个人资料', path: '/user/profile' }
      ],
      // ✅ 页面图标
      icon: 'user'
    }
  }
]

// ✅ 在路由守卫中使用 meta
router.beforeEach((to, from, next) => {
  // 设置页面标题
  if (to.meta.title) {
    document.title = to.meta.title
  }

  // 权限判断
  if (to.meta.requiresAuth) {
    // 权限逻辑
  }

  next()
})
```

**在组件中使用 meta**:
```vue
<template>
  <div>
    <!-- ✅ 使用 meta 渲染面包屑 -->
    <Breadcrumb :items="$route.meta.breadcrumb" />
  </div>
</template>

<script>
export default {
  computed: {
    keepAlive() {
      // ✅ 根据 meta 决定是否缓存
      return this.$route.meta.keepAlive
    }
  }
}
</script>
```

**反例**:
```javascript
const routes = [
  {
    path: '/user',
    name: 'User',
    component: () => import('@/views/User.vue'),
    meta: {
      // ❌ 在 meta 中存储大量数据
      userData: {
        id: 1,
        name: 'John',
        email: 'john@example.com',
        // ... 大量数据
      }
    }
  }
]
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 路由配置混乱
- 难以维护
- 性能问题（meta 数据过大）

**修复建议**:
1. 在 `meta` 中只存储配置信息

2. 大量数据使用 Vuex 或组件内获取

3. 统一 `meta` 字段命名

---

### 🟢 VUE-ROUTER-007: 404 和错误页面处理

**规则描述**:
配置 404 页面和错误页面，提升用户体验。

**检查要点**:
- [ ] 是否配置 404 页面
- [ ] 404 路由是否放在最后
- [ ] 是否提供返回首页的链接

**正例**:
```javascript
// router/index.js
const routes = [
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/Home.vue')
  },
  {
    path: '/user',
    name: 'User',
    component: () => import('@/views/User.vue')
  },
  // ✅ 403 Forbidden 页面
  {
    path: '/403',
    name: 'Forbidden',
    component: () => import('@/views/error/403.vue'),
    meta: {
      title: '403 - 无权限访问'
    }
  },
  // ✅ 500 Server Error 页面
  {
    path: '/500',
    name: 'ServerError',
    component: () => import('@/views/error/500.vue'),
    meta: {
      title: '500 - 服务器错误'
    }
  },
  // ✅ 404 页面必须放在最后
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/error/404.vue'),
    meta: {
      title: '404 - 页面不存在'
    }
  }
]
```

**404 页面示例**:
```vue
<template>
  <div class="error-page">
    <h1>404</h1>
    <p>抱歉，您访问的页面不存在</p>
    <router-link to="/">返回首页</router-link>
  </div>
</template>

<style scoped>
.error-page {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100vh;
}

.error-page h1 {
  font-size: 72px;
  color: #666;
}

.error-page p {
  font-size: 18px;
  color: #999;
  margin: 20px 0;
}

.error-page a {
  padding: 10px 20px;
  background-color: #007bff;
  color: white;
  text-decoration: none;
  border-radius: 4px;
}
</style>
```

**反例**:
```javascript
const routes = [
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/Home.vue')
  },
  // ❌ 404 路由放在前面，会匹配所有路由
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/404.vue')
  },
  {
    path: '/user',
    name: 'User',
    component: () => import('@/views/User.vue')  // ❌ 永远不会匹配
  }
]
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 用户体验差
- 无法提示用户页面不存在

**修复建议**:
1. 配置 404 页面，路由必须放在最后

2. 提供返回首页的链接

3. 配置 403、500 等错误页面

---

## 总结

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| VUE-ROUTER-001 | 路由命名规范 | 🟡 Suggestion |
| VUE-ROUTER-002 | 路由参数传递规范 | 🟡 Suggestion |
| VUE-ROUTER-003 | 路由守卫使用规范 | 🔴 Critical |
| VUE-ROUTER-004 | 权限控制规范 | 🔴 Critical |
| VUE-ROUTER-005 | 懒加载路由组件 | 🟡 Suggestion |
| VUE-ROUTER-006 | 路由元信息规范 | 🟡 Suggestion |
| VUE-ROUTER-007 | 404 和错误页面处理 | 🟢 Nice to Have |

**严重级别统计**:
- 🔴 Critical: 2 条
- 🟡 Suggestion: 4 条
- 🟢 Nice to Have: 1 条

**参考文档**:
- Vue Router 官方文档: https://router.vuejs.org/zh/
- 公司内部 Vue 开发规范: https://kb.example.com/page/2747146127
