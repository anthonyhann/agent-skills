# Vue 核心规范

> 基于 Vue 官方风格指南（https://cn.vuejs.org/v2/style-guide/）A 级规范和公司内部开发规范

本文件定义 Vue.js 开发的核心规范，包括组件命名、文件结构、标签顺序、注释规范等基础规则。

---

## 规则索引

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| VUE-CORE-001 | 组件名必须为多个单词 | 🟡 |
| VUE-CORE-002 | 组件文件名使用 PascalCase | 🟡 |
| VUE-CORE-003 | 模板中组件使用规范 | 🟢 |
| VUE-CORE-004 | 单文件组件标签顺序 | 🟡 |
| VUE-CORE-005 | 组件 name 属性必须定义 | 🟡 |
| VUE-CORE-006 | 避免手动操作 DOM | 🟡 |
| VUE-CORE-007 | 删除无用代码 | 🟡 |
| VUE-CORE-008 | 删除调试代码 | 🟡 |
| VUE-CORE-009 | 组件必须加注释 | 🟡 |
| VUE-CORE-010 | 模板必须加注释 | 🟡 |
| VUE-CORE-011 | methods 必须加注释 | 🟡 |
| VUE-CORE-012 | data 非常见单词要加注释 | 🟢 |
| VUE-CORE-013 | 组件单一职责原则 | 🟡 |
| VUE-CORE-014 | 组件粒度控制 | 🟡 |
| VUE-CORE-015 | 使用 Vue-cli 脚手架 | 🟢 |

---

## 规则详情

### 🟡 VUE-CORE-001: 组件名必须为多个单词

**规则描述**:
组件名应该始终是多个单词组成（大于等于 2），避免与 HTML 元素冲突，提高代码可读性。

**检查要点**:
- [ ] 组件文件名是否为多个单词
- [ ] 组件 `name` 属性是否为多个单词
- [ ] 组件名是否使用 PascalCase 或 kebab-case

**正例**:
```vue
<!-- TodoItem.vue -->
<script>
export default {
  name: 'TodoItem'
}
</script>
```

```vue
<!-- UserProfile.vue -->
<script>
export default {
  name: 'UserProfile'
}
</script>
```

**反例**:
```vue
<!-- todo.vue -->
<script>
export default {
  name: 'todo'  // ❌ 单个单词，可能与 HTML 元素冲突
}
</script>
```

```vue
<!-- user.vue -->
<script>
export default {
  name: 'user'  // ❌ 单个单词
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 可能与原生 HTML 元素冲突
- 影响代码可读性和可维护性
- 不符合 Vue 官方风格指南 A 级规范

**修复建议**:
1. 文件名改为多个单词：`todo.vue` → `TodoItem.vue`
2. 组件名改为多个单词：`name: 'todo'` → `name: 'TodoItem'`
3. 使用 PascalCase 命名：`UserProfile`, `TodoList`, `DataTable`

---

### 🟡 VUE-CORE-002: 组件文件名使用 PascalCase

**规则描述**:
组件文件名应该使用 PascalCase（大驼峰）命名，与组件 name 属性保持一致。

**检查要点**:
- [ ] 组件文件名是否为 PascalCase
- [ ] 文件名与组件 name 是否一致
- [ ] 是否避免使用 kebab-case 作为文件名

**正例**:
```
components/
├── UserProfile.vue
├── TodoList.vue
├── DataTable.vue
└── SearchInput.vue
```

**反例**:
```
components/
├── user-profile.vue  // ❌ kebab-case
├── todolist.vue      // ❌ 全小写
├── data_table.vue    // ❌ 下划线分隔
└── searchInput.vue   // ❌ camelCase
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响代码一致性
- 不符合 Vue 项目最佳实践
- 影响团队协作效率

**修复建议**:
1. 统一使用 PascalCase：`user-profile.vue` → `UserProfile.vue`
2. 确保文件名与组件 name 一致
3. 配置 ESLint 规则自动检查

---

### 🟢 VUE-CORE-003: 模板中组件使用规范

**规则描述**:
在 Template 模板中使用组件时，推荐使用 PascalCase 格式，并使用自闭合标签（无内容时）。

**检查要点**:
- [ ] 组件标签是否使用 PascalCase（Vue 3 推荐）
- [ ] 无内容的组件是否使用自闭合标签
- [ ] 是否保持项目内命名风格一致

**正例**:
```vue
<template>
  <!-- Vue 3 推荐：PascalCase + 自闭合 -->
  <UserProfile />
  <TodoList />

  <!-- 有内容时使用完整标签 -->
  <DataTable>
    <template #header>
      <h1>标题</h1>
    </template>
  </DataTable>
</template>
```

**反例**:
```vue
<template>
  <!-- ❌ 不推荐：kebab-case -->
  <user-profile></user-profile>

  <!-- ❌ 不推荐：无内容但不使用自闭合 -->
  <TodoList></TodoList>
</template>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 影响代码风格一致性
- 轻微影响可读性

**修复建议**:
1. Vue 3 项目统一使用 PascalCase
2. Vue 2 项目可使用 kebab-case（保持一致即可）
3. 无内容组件使用自闭合：`<Component />`

---

### 🟡 VUE-CORE-004: 单文件组件标签顺序

**规则描述**:
单文件组件（.vue）应该总是让标签顺序保持为 `<template>`、`<script>`、`<style>`，提高代码可读性。

**检查要点**:
- [ ] 标签顺序是否为 template → script → style
- [ ] 是否所有组件保持一致的顺序
- [ ] style 标签是否在最后

**正例**:
```vue
<!-- ✅ 正确的标签顺序 -->
<template>
  <div class="user-profile">
    <!-- 模板内容 -->
  </div>
</template>

<script>
export default {
  name: 'UserProfile',
  // 脚本内容
}
</script>

<style scoped>
.user-profile {
  /* 样式内容 */
}
</style>
```

**反例**:
```vue
<!-- ❌ 错误的标签顺序 -->
<script>
export default {
  name: 'UserProfile'
}
</script>

<template>
  <div>...</div>
</template>

<style scoped>
.user-profile { }
</style>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响代码可读性
- 不符合 Vue 官方推荐顺序
- 影响团队协作效率

**修复建议**:
1. 统一调整为 template → script → style 顺序
2. 配置编辑器自动格式化规则
3. 使用 ESLint 插件 `vue/component-tags-order` 自动检查

---

### 🟡 VUE-CORE-005: 组件 name 属性必须定义

**规则描述**:
每个 Vue 组件必须显式定义 `name` 属性，便于调试、keep-alive 缓存和组件递归。

**检查要点**:
- [ ] 组件是否定义了 name 属性
- [ ] name 是否与文件名一致
- [ ] name 是否使用 PascalCase

**正例**:
```vue
<!-- UserProfile.vue -->
<script>
export default {
  name: 'UserProfile',  // ✅ 必须定义，与文件名一致
  props: {
    userId: {
      type: Number,
      required: true
    }
  }
}
</script>
```

```vue
<!-- Vue 3 Composition API -->
<script setup>
// Vue 3.2.34+ 会自动推断 name，但显式定义更清晰
defineOptions({
  name: 'UserProfile'
})
</script>
```

**反例**:
```vue
<!-- UserProfile.vue -->
<script>
export default {
  // ❌ 缺少 name 属性
  props: {
    userId: Number
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响 Vue DevTools 调试体验
- keep-alive 缓存可能失效
- 组件递归调用无法实现

**修复建议**:
1. 为每个组件添加 name 属性
2. name 与文件名保持一致
3. 使用 PascalCase 命名

---

### 🟡 VUE-CORE-006: 避免手动操作 DOM

**规则描述**:
使用 Vue 框架时，应该尽量使用 Vue 的数据驱动更新 DOM，避免手动操作 DOM（增删改元素、修改样式、添加事件等）。

**检查要点**:
- [ ] 是否使用 `document.querySelector` 等原生 API
- [ ] 是否使用 `$refs` 直接操作 DOM
- [ ] 是否可以用 Vue 的响应式数据替代

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 使用 v-if 控制显示隐藏 -->
    <div v-if="isVisible" class="message">
      {{ message }}
    </div>

    <!-- ✅ 使用 :class 动态绑定样式 -->
    <button :class="{ active: isActive }" @click="toggle">
      切换
    </button>
  </div>
</template>

<script>
export default {
  data() {
    return {
      isVisible: false,
      isActive: false,
      message: 'Hello'
    }
  },
  methods: {
    toggle() {
      this.isActive = !this.isActive  // ✅ 修改数据，Vue 自动更新 DOM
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
    toggle() {
      // ❌ 手动操作 DOM
      const el = document.querySelector('.message')
      el.style.display = 'block'
      el.classList.add('active')
    },

    addItem() {
      // ❌ 手动创建 DOM 元素
      const div = document.createElement('div')
      div.textContent = 'New Item'
      this.$refs.container.appendChild(div)
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 破坏 Vue 的响应式系统
- 可能导致数据与视图不同步
- 难以维护和测试

**修复建议**:
1. 使用 `v-if`、`v-show` 控制显示隐藏
2. 使用 `:class`、`:style` 动态绑定样式
3. 使用 `v-for` 渲染列表
4. 特殊情况（如第三方库集成）才使用 `$refs`

---

### 🟡 VUE-CORE-007: 删除无用代码

**规则描述**:
使用 git/svn 等代码版本工具后，对于无用代码必须及时删除，包括：注释掉的代码、未使用的变量、弃用的功能等。

**检查要点**:
- [ ] 是否有大段注释掉的代码
- [ ] 是否有未使用的 import
- [ ] 是否有未使用的变量和函数
- [ ] 是否有弃用的功能代码

**正例**:
```vue
<script>
import { ref, computed } from 'vue'

export default {
  setup() {
    const count = ref(0)
    const doubleCount = computed(() => count.value * 2)

    // ✅ 只保留使用中的代码
    return {
      count,
      doubleCount
    }
  }
}
</script>
```

**反例**:
```vue
<script>
import { ref, computed, watch } from 'vue'  // ❌ watch 未使用
// import axios from 'axios'  // ❌ 注释掉的 import

export default {
  setup() {
    const count = ref(0)
    const doubleCount = computed(() => count.value * 2)
    const unusedVar = ref('test')  // ❌ 未使用的变量

    // ❌ 注释掉的代码块
    // function oldFunction() {
    //   console.log('old logic')
    //   return count.value * 3
    // }

    return {
      count,
      doubleCount
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 增加代码体积
- 影响代码可读性
- 可能引起混淆

**修复建议**:
1. 删除所有注释掉的代码（git 可以找回历史代码）
2. 删除未使用的 import
3. 删除未使用的变量和函数
4. 配置 ESLint 规则 `no-unused-vars` 自动检查

---

### 🟡 VUE-CORE-008: 删除调试代码

**规则描述**:
生产代码中必须删除所有调试代码，包括 `console.log`、`debugger`、`alert` 等。

**检查要点**:
- [ ] 是否有 console.log 语句
- [ ] 是否有 debugger 语句
- [ ] 是否有 alert/confirm 调试弹窗
- [ ] 是否有测试用的临时代码

**正例**:
```vue
<script>
export default {
  methods: {
    async fetchData() {
      try {
        const response = await api.getData()
        this.data = response.data
        // ✅ 生产环境使用日志系统
        if (process.env.NODE_ENV === 'development') {
          console.log('Data fetched:', response)
        }
      } catch (error) {
        // ✅ 使用错误监控系统
        this.$errorTracker.log(error)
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
    async fetchData() {
      console.log('开始请求数据')  // ❌ 调试代码
      debugger  // ❌ 断点

      const response = await api.getData()
      console.log('response:', response)  // ❌ 调试输出
      alert('数据加载完成')  // ❌ 调试弹窗

      this.data = response.data
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 暴露调试信息
- 影响性能（大量 console.log）
- 影响用户体验（alert 弹窗）

**修复建议**:
1. 删除所有 `console.log`、`debugger`、`alert`
2. 使用环境变量控制日志输出
3. 使用专业的日志系统（如 Sentry）
4. 配置 ESLint 规则 `no-console`、`no-debugger` 自动检查

---

### 🟡 VUE-CORE-009: 组件必须加注释

**规则描述**:
公共组件必须添加使用说明注释，包括组件功能、Props 说明、事件说明、插槽说明、使用示例。

**检查要点**:
- [ ] 组件是否有功能说明注释
- [ ] Props 是否有详细注释
- [ ] 事件是否有注释说明
- [ ] 是否有使用示例

**正例**:
```vue
<template>
  <div class="user-card">
    <img :src="avatar" :alt="name" />
    <h3>{{ name }}</h3>
    <p>{{ description }}</p>
    <button @click="handleClick">查看详情</button>
  </div>
</template>

<script>
/**
 * UserCard 用户卡片组件
 *
 * @description 展示用户基本信息的卡片组件，支持头像、姓名、描述和点击事件
 *
 * @props {String} avatar - 用户头像 URL，必填
 * @props {String} name - 用户姓名，必填
 * @props {String} description - 用户描述，选填
 *
 * @events {click} - 点击"查看详情"按钮时触发，返回用户信息
 *
 * @example
 * <UserCard
 *   avatar="https://example.com/avatar.jpg"
 *   name="张三"
 *   description="前端工程师"
 *   @click="handleUserClick"
 * />
 */
export default {
  name: 'UserCard',
  props: {
    // 用户头像 URL
    avatar: {
      type: String,
      required: true
    },
    // 用户姓名
    name: {
      type: String,
      required: true
    },
    // 用户描述
    description: {
      type: String,
      default: ''
    }
  },
  methods: {
    handleClick() {
      this.$emit('click', {
        name: this.name,
        avatar: this.avatar
      })
    }
  }
}
</script>
```

**反例**:
```vue
<script>
// ❌ 缺少组件说明注释
export default {
  name: 'UserCard',
  props: {
    avatar: String,  // ❌ Props 没有详细注释
    name: String,
    description: String
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响组件可维护性
- 影响团队协作效率
- 新人难以理解组件用法

**修复建议**:
1. 为每个公共组件添加 JSDoc 格式的注释
2. 包含功能说明、Props、Events、使用示例
3. 使用工具自动生成组件文档（如 Storybook）

---

### 🟡 VUE-CORE-010: 模板必须加注释

**规则描述**:
Vue 文件的 template 必须加注释，若文件较大（>200行）需添加 start/end 注释标记。

**检查要点**:
- [ ] 模板是否有功能说明注释
- [ ] 复杂逻辑是否有注释
- [ ] 大文件是否有 start/end 标记

**正例**:
```vue
<template>
  <div class="user-profile">
    <!-- 用户基本信息区域 start -->
    <div class="user-info">
      <img :src="avatar" alt="头像" />
      <h2>{{ username }}</h2>
    </div>
    <!-- 用户基本信息区域 end -->

    <!-- 用户统计数据区域 start -->
    <div class="user-stats">
      <!-- 粉丝数 -->
      <div class="stat-item">
        <span class="label">粉丝</span>
        <span class="value">{{ followersCount }}</span>
      </div>

      <!-- 关注数 -->
      <div class="stat-item">
        <span class="label">关注</span>
        <span class="value">{{ followingCount }}</span>
      </div>
    </div>
    <!-- 用户统计数据区域 end -->
  </div>
</template>
```

**反例**:
```vue
<template>
  <!-- ❌ 缺少注释，难以理解结构 -->
  <div class="user-profile">
    <div class="user-info">
      <img :src="avatar" />
      <h2>{{ username }}</h2>
    </div>

    <div class="user-stats">
      <div class="stat-item">
        <span>{{ followersCount }}</span>
      </div>
      <div class="stat-item">
        <span>{{ followingCount }}</span>
      </div>
    </div>
  </div>
</template>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响代码可读性
- 大文件难以定位问题
- 影响团队协作效率

**修复建议**:
1. 为模板的主要区块添加注释
2. 大文件（>200行）使用 start/end 标记
3. 复杂逻辑添加解释性注释

---

### 🟡 VUE-CORE-011: methods 必须加注释

**规则描述**:
Vue 文件的 methods 中，每个 method 必须添加注释，说明方法功能、参数、返回值。

**检查要点**:
- [ ] 每个方法是否有注释
- [ ] 是否说明了参数和返回值
- [ ] 是否说明了方法的副作用

**正例**:
```vue
<script>
export default {
  methods: {
    /**
     * 获取用户信息
     * @param {Number} userId - 用户 ID
     * @returns {Promise<Object>} 用户信息对象
     * @throws {Error} 当用户不存在时抛出错误
     */
    async fetchUserInfo(userId) {
      try {
        const response = await api.getUser(userId)
        return response.data
      } catch (error) {
        throw new Error(`获取用户信息失败: ${error.message}`)
      }
    },

    /**
     * 处理用户点击事件
     * @param {Event} event - 点击事件对象
     * @emits {user-click} 触发 user-click 事件，传递用户 ID
     */
    handleUserClick(event) {
      this.$emit('user-click', this.userId)
    },

    /**
     * 验证表单数据
     * @returns {Boolean} 验证是否通过
     */
    validateForm() {
      return this.username && this.email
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
    // ❌ 缺少注释
    async fetchUserInfo(userId) {
      const response = await api.getUser(userId)
      return response.data
    },

    // ❌ 注释不完整
    handleUserClick(event) {
      this.$emit('user-click', this.userId)
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响代码可维护性
- 难以理解方法用途
- 影响团队协作效率

**修复建议**:
1. 为每个方法添加 JSDoc 格式的注释
2. 说明参数类型、返回值、可能抛出的错误
3. 异步方法说明返回 Promise
4. 事件处理方法说明触发的事件

---

### 🟢 VUE-CORE-012: data 非常见单词要加注释

**规则描述**:
Vue 文件的 data 中，对于非常见单词或业务相关的变量，必须添加注释说明其含义和用途。

**检查要点**:
- [ ] 业务相关变量是否有注释
- [ ] 非常见单词是否有注释
- [ ] 复杂数据结构是否有注释

**正例**:
```vue
<script>
export default {
  data() {
    return {
      // 用户列表
      userList: [],

      // 当前页码
      currentPage: 1,

      // SKU（Stock Keeping Unit）库存量单位
      skuCode: '',

      // SPU（Standard Product Unit）标准产品单位
      spuId: null,

      // GMV（Gross Merchandise Volume）商品交易总额
      gmvTotal: 0,

      // 用户权限配置
      // { canEdit: Boolean, canDelete: Boolean, canExport: Boolean }
      permissions: {
        canEdit: false,
        canDelete: false,
        canExport: false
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
  data() {
    return {
      // ❌ 业务术语缺少注释
      skuCode: '',
      spuId: null,
      gmvTotal: 0,

      // ❌ 复杂数据结构缺少注释
      permissions: {
        canEdit: false,
        canDelete: false,
        canExport: false
      }
    }
  }
}
</script>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 轻微影响代码可读性
- 新人理解业务术语困难

**修复建议**:
1. 为业务相关变量添加注释
2. 为非常见单词添加解释
3. 为复杂数据结构添加结构说明
4. 使用 TypeScript 可以减少注释需求

---

### 🟡 VUE-CORE-013: 组件单一职责原则

**规则描述**:
每个组件应该只负责一个功能，遵循单一职责原则（SOLID 中的 S），提高组件的可复用性和可维护性。

**检查要点**:
- [ ] 组件是否只做一件事
- [ ] 组件职责是否清晰
- [ ] 是否可以拆分为更小的组件

**正例**:
```vue
<!-- ✅ UserAvatar.vue - 只负责显示头像 -->
<template>
  <img
    :src="avatar"
    :alt="name"
    class="user-avatar"
  />
</template>

<!-- ✅ UserInfo.vue - 只负责显示用户信息 -->
<template>
  <div class="user-info">
    <h3>{{ name }}</h3>
    <p>{{ email }}</p>
  </div>
</template>

<!-- ✅ UserCard.vue - 组合使用 -->
<template>
  <div class="user-card">
    <UserAvatar :avatar="user.avatar" :name="user.name" />
    <UserInfo :name="user.name" :email="user.email" />
  </div>
</template>
```

**反例**:
```vue
<!-- ❌ UserCard.vue - 职责过多 -->
<template>
  <div class="user-card">
    <!-- 头像显示 -->
    <img :src="avatar" />

    <!-- 用户信息 -->
    <div>
      <h3>{{ name }}</h3>
      <p>{{ email }}</p>
    </div>

    <!-- 用户统计 -->
    <div>
      <span>粉丝: {{ followers }}</span>
      <span>关注: {{ following }}</span>
    </div>

    <!-- 操作按钮 -->
    <div>
      <button @click="follow">关注</button>
      <button @click="message">私信</button>
      <button @click="share">分享</button>
    </div>
  </div>
</template>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响组件可复用性
- 难以维护和测试
- 违反 SOLID 原则

**修复建议**:
1. 将大组件拆分为多个小组件
2. 每个组件只负责一个功能
3. 使用组合模式组织组件

---

### 🟡 VUE-CORE-014: 组件粒度控制

**规则描述**:
组件代码不宜过大，建议单个组件不超过 300 行（包括 template、script、style），超过则应考虑拆分。

**检查要点**:
- [ ] 组件行数是否超过 300 行
- [ ] 是否可以拆分为更小的组件
- [ ] 是否可以抽取公共逻辑

**正例**:
```vue
<!-- ✅ UserProfile.vue - 控制在 300 行以内 -->
<template>
  <div class="user-profile">
    <UserHeader :user="user" />
    <UserStats :stats="stats" />
    <UserPosts :posts="posts" />
  </div>
</template>

<script>
import UserHeader from './UserHeader.vue'
import UserStats from './UserStats.vue'
import UserPosts from './UserPosts.vue'

export default {
  name: 'UserProfile',
  components: {
    UserHeader,
    UserStats,
    UserPosts
  },
  // ... 其他代码
}
</script>
```

**反例**:
```vue
<!-- ❌ UserProfile.vue - 超过 500 行，难以维护 -->
<template>
  <div class="user-profile">
    <!-- 大量模板代码 -->
    <!-- ... 200+ 行 -->
  </div>
</template>

<script>
export default {
  name: 'UserProfile',
  // 大量逻辑代码
  // ... 200+ 行
}
</script>

<style scoped>
/* 大量样式代码 */
/* ... 100+ 行 */
</style>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响代码可维护性
- 难以理解和修改
- 影响性能（组件过大）

**修复建议**:
1. 将大组件拆分为多个子组件
2. 抽取公共逻辑为 Composables（Vue 3）或 Mixins（Vue 2）
3. 将样式拆分到单独的文件
4. 目标：单个组件不超过 300 行

---

### 🟢 VUE-CORE-015: 使用 Vue-cli 脚手架

**规则描述**:
新项目推荐使用 Vue CLI 3+ 或 Vite 来初始化项目，确保项目结构规范、配置合理。

**检查要点**:
- [ ] 是否使用官方脚手架工具
- [ ] 项目结构是否规范
- [ ] 配置文件是否完整

**正例**:
```bash
# ✅ 使用 Vue CLI
vue create my-project

# ✅ 使用 Vite（推荐，更快）
npm create vite@latest my-project -- --template vue
```

**反例**:
```bash
# ❌ 手动创建项目结构
mkdir my-project
cd my-project
npm init -y
npm install vue
# 手动配置 webpack...
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 影响项目规范性
- 可能缺少最佳实践配置
- 影响开发效率

**修复建议**:
1. 新项目使用 Vue CLI 或 Vite
2. 遵循官方推荐的项目结构
3. 使用官方提供的配置模板

---

## 参考资料

- Vue 官方风格指南: https://cn.vuejs.org/v2/style-guide/
- Vue 3 官方文档: https://cn.vuejs.org/
- 公司内部 Vue 开发规范: https://kb.example.com/page/2747146127
