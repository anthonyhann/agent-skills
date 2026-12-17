# Vue Script 规范

本文档定义 Vue 组件 `<script>` 部分的开发规范，包括结构顺序、生命周期、computed/watch/methods 等。

**规则数量**: 9 条
**严重级别分布**: 🔴 Critical 2 条, 🟡 Suggestion 5 条, 🟢 Nice to Have 2 条

---

## 目录

1. [VUE-SCRIPT-001: Script 结构顺序规范](#vue-script-001-script-结构顺序规范)
2. [VUE-SCRIPT-002: 生命周期钩子使用规范](#vue-script-002-生命周期钩子使用规范)
3. [VUE-SCRIPT-003: computed 使用规范](#vue-script-003-computed-使用规范)
4. [VUE-SCRIPT-004: watch 使用规范](#vue-script-004-watch-使用规范)
5. [VUE-SCRIPT-005: methods 命名规范](#vue-script-005-methods-命名规范)
6. [VUE-SCRIPT-006: data 必须是函数](#vue-script-006-data-必须是函数)
7. [VUE-SCRIPT-007: 避免在 created/mounted 中直接操作 DOM](#vue-script-007-避免在-createdmounted-中直接操作-dom)
8. [VUE-SCRIPT-008: 使用 $emit 传递事件](#vue-script-008-使用-emit-传递事件)
9. [VUE-SCRIPT-009: 避免在模板中使用复杂表达式](#vue-script-009-避免在模板中使用复杂表达式)

---

## 规则详情

### 🟡 VUE-SCRIPT-001: Script 结构顺序规范

**规则描述**:
Vue 组件的 `<script>` 部分应该按照固定的顺序组织，提高代码可读性和可维护性。

**推荐顺序**:
1. `name` - 组件名称
2. `components` - 局部注册的组件
3. `directives` - 自定义指令
4. `mixins` - 混入
5. `props` - 接收的属性
6. `data` - 组件数据
7. `computed` - 计算属性
8. `watch` - 监听器
9. `生命周期钩子` - 按执行顺序排列
10. `methods` - 方法

**检查要点**:
- [ ] Script 部分是否按推荐顺序组织
- [ ] 相同类型的选项是否集中放置
- [ ] 是否有不必要的空行或混乱的顺序

**正例**:
```vue
<script>
export default {
  name: 'UserProfile',

  components: {
    UserAvatar
  },

  props: {
    userId: {
      type: Number,
      required: true
    }
  },

  data() {
    return {
      user: null,
      loading: false
    }
  },

  computed: {
    fullName() {
      return `${this.user.firstName} ${this.user.lastName}`
    }
  },

  watch: {
    userId: {
      immediate: true,
      handler(newVal) {
        this.fetchUser(newVal)
      }
    }
  },

  created() {
    // 初始化逻辑
  },

  mounted() {
    // DOM 就绪后的逻辑
  },

  methods: {
    async fetchUser(id) {
      // 获取用户数据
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
    fetchUser() {}
  },

  name: 'UserProfile',  // ❌ name 应该放在最前面

  data() {
    return { user: null }
  },

  computed: {
    fullName() {}
  },

  props: {  // ❌ props 应该放在 data 之前
    userId: Number
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响代码可读性
- 团队协作时增加理解成本
- 不影响功能

**修复建议**:
1. 按照推荐顺序重新组织 Script 部分
2. 使用 ESLint 插件 `eslint-plugin-vue` 自动检查顺序
3. 配置 `.eslintrc.js`:
   ```javascript
   rules: {
     'vue/order-in-components': ['error', {
       order: [
         'name',
         'components',
         'directives',
         'mixins',
         'props',
         'data',
         'computed',
         'watch',
         'LIFECYCLE_HOOKS',
         'methods'
       ]
     }]
   }
   ```

---

### 🔴 VUE-SCRIPT-002: 生命周期钩子使用规范

**规则描述**:
正确使用 Vue 生命周期钩子，避免在错误的时机执行操作，特别是避免内存泄漏。

**检查要点**:
- [ ] 是否在正确的生命周期钩子中执行操作
- [ ] 是否在 `beforeDestroy`/`beforeUnmount` 中清理资源
- [ ] 是否避免在 `created` 中操作 DOM
- [ ] 是否在 `mounted` 后才访问 `$refs`

**正例**:
```vue
<script>
export default {
  data() {
    return {
      timer: null,
      eventBus: null
    }
  },

  created() {
    // ✅ 适合在 created 中执行的操作：
    // - 初始化数据
    // - 调用 API 获取数据
    this.fetchData()
  },

  mounted() {
    // ✅ 适合在 mounted 中执行的操作：
    // - 操作 DOM
    // - 初始化第三方库
    // - 添加事件监听
    this.timer = setInterval(() => {
      this.updateTime()
    }, 1000)

    this.eventBus = this.$bus.$on('refresh', this.handleRefresh)

    // 访问 $refs
    this.$refs.input.focus()
  },

  beforeDestroy() {
    // ✅ 清理定时器
    if (this.timer) {
      clearInterval(this.timer)
      this.timer = null
    }

    // ✅ 移除事件监听
    if (this.eventBus) {
      this.$bus.$off('refresh', this.handleRefresh)
      this.eventBus = null
    }
  }
}
</script>
```

**Composition API 正例**:
```vue
<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'

const timer = ref(null)

onMounted(() => {
  // 添加定时器
  timer.value = setInterval(() => {
    console.log('tick')
  }, 1000)
})

onBeforeUnmount(() => {
  // ✅ 清理定时器
  if (timer.value) {
    clearInterval(timer.value)
    timer.value = null
  }
})
</script>
```

**反例**:
```vue
<script>
export default {
  created() {
    // ❌ 在 created 中操作 DOM（此时 DOM 还未挂载）
    this.$refs.input.focus()
  },

  mounted() {
    // ❌ 添加定时器但未清理
    setInterval(() => {
      this.updateTime()
    }, 1000)

    // ❌ 添加事件监听但未移除
    window.addEventListener('resize', this.handleResize)
  }

  // ❌ 缺少 beforeDestroy 清理逻辑
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- **内存泄漏**: 未清理的定时器、事件监听导致内存泄漏
- **性能问题**: 组件销毁后仍执行不必要的操作
- **错误**: 在错误的生命周期操作 DOM 导致报错

**修复建议**:
1. 在 `mounted` 中添加的定时器、事件监听，必须在 `beforeDestroy`/`beforeUnmount` 中清理
2. 使用 Composition API 时，使用 `onBeforeUnmount` 清理副作用
3. 避免在 `created` 中操作 DOM 或访问 `$refs`
4. 使用 `this.$once('hook:beforeDestroy', ...)` 简化清理逻辑：
   ```javascript
   mounted() {
     const timer = setInterval(() => {}, 1000)
     this.$once('hook:beforeDestroy', () => {
       clearInterval(timer)
     })
   }
   ```

---

### 🟡 VUE-SCRIPT-003: computed 使用规范

**规则描述**:
计算属性应该是纯函数，只依赖响应式数据，不应该有副作用。

**检查要点**:
- [ ] computed 是否为纯函数（无副作用）
- [ ] computed 是否只依赖响应式数据
- [ ] computed 是否避免异步操作
- [ ] 复杂计算是否拆分为多个 computed

**正例**:
```vue
<script>
export default {
  data() {
    return {
      firstName: 'John',
      lastName: 'Doe',
      items: [1, 2, 3, 4, 5]
    }
  },

  computed: {
    // ✅ 简单的计算属性
    fullName() {
      return `${this.firstName} ${this.lastName}`
    },

    // ✅ 依赖其他 computed
    greeting() {
      return `Hello, ${this.fullName}!`
    },

    // ✅ 数组过滤
    evenItems() {
      return this.items.filter(item => item % 2 === 0)
    },

    // ✅ 带 getter 和 setter 的 computed
    fullNameEditable: {
      get() {
        return `${this.firstName} ${this.lastName}`
      },
      set(newValue) {
        const parts = newValue.split(' ')
        this.firstName = parts[0]
        this.lastName = parts[1]
      }
    }
  }
}
</script>
```

**Composition API 正例**:
```vue
<script setup>
import { ref, computed } from 'vue'

const firstName = ref('John')
const lastName = ref('Doe')

// ✅ 简单的计算属性
const fullName = computed(() => `${firstName.value} ${lastName.value}`)

// ✅ 可写的计算属性
const fullNameEditable = computed({
  get: () => `${firstName.value} ${lastName.value}`,
  set: (newValue) => {
    const parts = newValue.split(' ')
    firstName.value = parts[0]
    lastName.value = parts[1]
  }
})
</script>
```

**反例**:
```vue
<script>
export default {
  data() {
    return {
      user: null
    }
  },

  computed: {
    // ❌ 在 computed 中执行异步操作
    async userData() {
      const response = await fetch('/api/user')
      return response.json()
    },

    // ❌ 在 computed 中修改数据（副作用）
    incrementCounter() {
      this.counter++  // ❌ 不应该在 computed 中修改数据
      return this.counter
    },

    // ❌ 依赖非响应式数据
    currentTime() {
      return new Date()  // ❌ Date 不是响应式的
    },

    // ❌ 在 computed 中使用 Math.random()
    randomValue() {
      return Math.random()  // ❌ 每次访问都会返回不同值
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 违反 Vue 的响应式原则
- 导致难以追踪的 bug
- 性能问题（异步操作会阻塞渲染）

**修复建议**:
1. **异步操作**: 使用 `watch` 或 `methods` 代替 computed
   ```javascript
   watch: {
     userId: {
       immediate: true,
       async handler(newVal) {
         this.user = await fetchUser(newVal)
       }
     }
   }
   ```

2. **副作用**: 将修改数据的逻辑移到 `methods` 中

3. **非响应式数据**: 使用 `data` 或 `watch` 定时更新
   ```javascript
   data() {
     return { currentTime: new Date() }
   },
   mounted() {
     setInterval(() => {
       this.currentTime = new Date()
     }, 1000)
   }
   ```

---

### 🟡 VUE-SCRIPT-004: watch 使用规范

**规则描述**:
合理使用 `watch`，避免过度监听和循环依赖。

**检查要点**:
- [ ] 是否使用 `immediate` 选项避免重复代码
- [ ] 是否使用 `deep` 选项监听对象/数组
- [ ] 是否避免在 watch 中修改被监听的数据（循环依赖）
- [ ] 是否使用 `handler` 函数代替简单函数

**正例**:
```vue
<script>
export default {
  data() {
    return {
      userId: null,
      user: null,
      searchQuery: '',
      filters: {
        category: '',
        status: ''
      }
    }
  },

  watch: {
    // ✅ 使用 immediate 立即执行
    userId: {
      immediate: true,
      handler(newVal) {
        if (newVal) {
          this.fetchUser(newVal)
        }
      }
    },

    // ✅ 深度监听对象
    filters: {
      deep: true,
      handler(newVal) {
        this.applyFilters(newVal)
      }
    },

    // ✅ 监听对象的特定属性
    'filters.category'(newVal) {
      console.log('Category changed:', newVal)
    },

    // ✅ 使用防抖优化搜索
    searchQuery: {
      handler(newVal) {
        this.debouncedSearch(newVal)
      }
    }
  },

  methods: {
    debouncedSearch: _.debounce(function(query) {
      this.performSearch(query)
    }, 300)
  }
}
</script>
```

**Composition API 正例**:
```vue
<script setup>
import { ref, watch, watchEffect } from 'vue'

const userId = ref(null)
const user = ref(null)

// ✅ watch 立即执行
watch(userId, async (newVal) => {
  if (newVal) {
    user.value = await fetchUser(newVal)
  }
}, { immediate: true })

// ✅ watchEffect 自动追踪依赖
watchEffect(() => {
  console.log('User ID:', userId.value)
  console.log('User:', user.value)
})

// ✅ 深度监听
const filters = ref({ category: '', status: '' })
watch(filters, (newVal) => {
  applyFilters(newVal)
}, { deep: true })
</script>
```

**反例**:
```vue
<script>
export default {
  data() {
    return {
      count: 0
    }
  },

  watch: {
    // ❌ 在 watch 中修改被监听的数据（循环依赖）
    count(newVal) {
      if (newVal > 10) {
        this.count = 0  // ❌ 会触发无限循环
      }
    },

    // ❌ 监听对象但未使用 deep
    filters(newVal) {
      // ❌ 对象内部属性变化不会触发
      this.applyFilters(newVal)
    },

    // ❌ 未使用 immediate，created 中重复代码
    userId(newVal) {
      this.fetchUser(newVal)
    }
  },

  created() {
    // ❌ 重复代码，应该使用 immediate: true
    this.fetchUser(this.userId)
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 循环依赖导致性能问题或浏览器崩溃
- 代码重复，维护成本高
- 对象/数组变化未被监听

**修复建议**:
1. **避免循环依赖**: 使用不同的数据属性或 `nextTick`
   ```javascript
   watch: {
     count(newVal) {
       if (newVal > 10) {
         this.$nextTick(() => {
           this.count = 0
         })
       }
     }
   }
   ```

2. **使用 immediate**: 避免 `created` 中重复代码

3. **使用 deep**: 监听对象/数组内部变化

4. **性能优化**: 使用防抖/节流优化频繁触发的 watch

---

### 🟡 VUE-SCRIPT-005: methods 命名规范

**规则描述**:
方法名应该清晰表达其功能，使用动词开头，遵循 camelCase 命名规范。

**检查要点**:
- [ ] 方法名是否使用动词开头
- [ ] 方法名是否清晰表达功能
- [ ] 事件处理方法是否使用 `handle` 或 `on` 前缀
- [ ] 私有方法是否使用 `_` 前缀

**正例**:
```vue
<script>
export default {
  methods: {
    // ✅ 动词开头，清晰表达功能
    fetchUserData() {
      // 获取用户数据
    },

    updateProfile() {
      // 更新个人资料
    },

    deleteItem(id) {
      // 删除项目
    },

    // ✅ 事件处理方法使用 handle 前缀
    handleClick() {
      // 处理点击事件
    },

    handleSubmit() {
      // 处理表单提交
    },

    handleInputChange(value) {
      // 处理输入变化
    },

    // ✅ 私有方法使用 _ 前缀
    _validateForm() {
      // 内部验证逻辑
    },

    _formatDate(date) {
      // 内部格式化逻辑
    },

    // ✅ 布尔值判断方法使用 is/has/can 前缀
    isFormValid() {
      return this._validateForm()
    },

    hasPermission(action) {
      return this.permissions.includes(action)
    },

    canEdit() {
      return this.isOwner && this.hasPermission('edit')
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
    // ❌ 使用名词，不清晰
    user() {
      // 应该是 fetchUser 或 getUser
    },

    // ❌ 缩写不清晰
    upd() {
      // 应该是 update
    },

    // ❌ 事件处理方法命名不规范
    click() {
      // 应该是 handleClick
    },

    // ❌ 布尔值判断方法未使用 is/has/can 前缀
    valid() {
      // 应该是 isValid
    },

    // ❌ 方法名过于简单，不清晰
    do() {
      // 应该明确说明做什么，如 doSubmit
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响代码可读性
- 团队协作时增加理解成本

**修复建议**:
1. **动词开头**: fetch/get/update/delete/create/save/load/handle/on
2. **事件处理**: `handleClick`, `handleSubmit`, `onInputChange`
3. **布尔判断**: `isValid`, `hasPermission`, `canEdit`
4. **私有方法**: `_validateForm`, `_formatDate`

---

### 🔴 VUE-SCRIPT-006: data 必须是函数

**规则描述**:
组件的 `data` 选项必须是一个函数，返回一个对象，避免组件实例共享数据。

**检查要点**:
- [ ] data 是否是函数
- [ ] data 是否返回一个新对象
- [ ] 是否避免在 data 中返回外部对象的引用

**正例**:
```vue
<script>
export default {
  // ✅ data 是函数，返回新对象
  data() {
    return {
      count: 0,
      user: null,
      items: []
    }
  }
}
</script>
```

**Composition API 正例**:
```vue
<script setup>
import { ref, reactive } from 'vue'

// ✅ 使用 ref 或 reactive
const count = ref(0)
const user = reactive({
  name: '',
  email: ''
})
</script>
```

**反例**:
```vue
<script>
// ❌ data 是对象（仅在根实例中允许）
export default {
  data: {
    count: 0  // ❌ 所有组件实例会共享这个 count
  }
}

// ❌ 返回外部对象的引用
const sharedData = { count: 0 }

export default {
  data() {
    return sharedData  // ❌ 所有实例共享同一个对象
  }
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- **数据污染**: 多个组件实例共享同一个数据对象
- **难以调试**: 一个实例的修改会影响其他实例
- **逻辑错误**: 导致难以追踪的 bug

**修复建议**:
1. 将 `data` 改为函数：
   ```javascript
   data() {
     return {
       count: 0
     }
   }
   ```

2. 如果需要共享数据，使用 Vuex 或 provide/inject

---

### 🟢 VUE-SCRIPT-007: 避免在 created/mounted 中直接操作 DOM

**规则描述**:
尽量避免在生命周期钩子中直接操作 DOM，使用 Vue 的响应式系统和指令。

**检查要点**:
- [ ] 是否避免使用 `document.querySelector`
- [ ] 是否避免使用 `document.getElementById`
- [ ] 是否优先使用 `$refs` 访问 DOM
- [ ] 是否优先使用 Vue 指令代替 DOM 操作

**正例**:
```vue
<template>
  <div>
    <input ref="inputRef" type="text" />
    <button @click="focusInput">Focus Input</button>
  </div>
</template>

<script>
export default {
  mounted() {
    // ✅ 使用 $refs 访问 DOM
    this.$refs.inputRef.focus()
  },

  methods: {
    focusInput() {
      // ✅ 通过 $refs 操作 DOM
      this.$refs.inputRef.focus()
    }
  }
}
</script>
```

**Composition API 正例**:
```vue
<template>
  <div>
    <input ref="inputRef" type="text" />
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const inputRef = ref(null)

onMounted(() => {
  // ✅ 使用 ref 访问 DOM
  inputRef.value.focus()
})
</script>
```

**反例**:
```vue
<script>
export default {
  mounted() {
    // ❌ 直接使用 document.querySelector
    const input = document.querySelector('input')
    input.focus()

    // ❌ 直接使用 document.getElementById
    const button = document.getElementById('submit-btn')
    button.addEventListener('click', this.handleClick)
  }
}
</script>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 违反 Vue 的设计理念
- 代码可维护性差
- 可能与 Vue 的响应式系统冲突

**修复建议**:
1. 使用 `$refs` 代替 `document.querySelector`
2. 使用 `@click` 等指令代替 `addEventListener`
3. 使用 `v-if`/`v-show` 代替 `display` 样式操作

---

### 🟡 VUE-SCRIPT-008: 使用 $emit 传递事件

**规则描述**:
子组件向父组件通信应该使用 `$emit` 传递事件，而不是直接修改 props 或调用父组件方法。

**检查要点**:
- [ ] 是否使用 `$emit` 传递事件
- [ ] 事件名是否使用 kebab-case
- [ ] 是否在 `emits` 选项中声明事件
- [ ] 是否避免直接修改 props

**正例**:
```vue
<!-- 子组件 -->
<template>
  <button @click="handleClick">Click Me</button>
</template>

<script>
export default {
  name: 'ChildComponent',

  // ✅ 声明 emits
  emits: ['update', 'delete'],

  methods: {
    handleClick() {
      // ✅ 使用 $emit 传递事件
      this.$emit('update', { id: 1, name: 'New Name' })
    },

    handleDelete() {
      // ✅ 事件名使用 kebab-case
      this.$emit('delete', this.itemId)
    }
  }
}
</script>

<!-- 父组件 -->
<template>
  <ChildComponent
    @update="handleUpdate"
    @delete="handleDelete"
  />
</template>
```

**Composition API 正例**:
```vue
<!-- 子组件 -->
<script setup>
import { defineEmits } from 'vue'

// ✅ 声明 emits
const emit = defineEmits(['update', 'delete'])

const handleClick = () => {
  // ✅ 使用 emit 传递事件
  emit('update', { id: 1, name: 'New Name' })
}
</script>
```

**反例**:
```vue
<script>
export default {
  props: {
    count: Number
  },

  methods: {
    increment() {
      // ❌ 直接修改 props
      this.count++
    },

    handleClick() {
      // ❌ 直接调用父组件方法
      this.$parent.updateData()
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 违反单向数据流原则
- 组件耦合度高
- 难以追踪数据变化

**修复建议**:
1. 使用 `$emit` 代替直接修改 props
2. 在 `emits` 选项中声明所有事件
3. 使用 `.sync` 修饰符（Vue 2）或 `v-model`（Vue 3）简化双向绑定

---

### 🟢 VUE-SCRIPT-009: 避免在模板中使用复杂表达式

**规则描述**:
模板中的表达式应该简洁，复杂逻辑应该放在 computed 或 methods 中。

**检查要点**:
- [ ] 模板表达式是否简洁（< 3 个操作符）
- [ ] 复杂逻辑是否提取到 computed
- [ ] 是否避免在模板中使用三元运算符嵌套

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 简单表达式 -->
    <p>{{ fullName }}</p>

    <!-- ✅ 使用 computed -->
    <p>{{ formattedPrice }}</p>

    <!-- ✅ 简单的三元运算符 -->
    <p>{{ isActive ? 'Active' : 'Inactive' }}</p>
  </div>
</template>

<script>
export default {
  data() {
    return {
      firstName: 'John',
      lastName: 'Doe',
      price: 1234.56,
      isActive: true
    }
  },

  computed: {
    // ✅ 复杂逻辑放在 computed 中
    fullName() {
      return `${this.firstName} ${this.lastName}`
    },

    formattedPrice() {
      return `$${this.price.toFixed(2)}`
    }
  }
}
</script>
```

**反例**:
```vue
<template>
  <div>
    <!-- ❌ 复杂表达式 -->
    <p>{{ firstName + ' ' + lastName.toUpperCase() }}</p>

    <!-- ❌ 嵌套的三元运算符 -->
    <p>{{
      status === 'active' ? 'Active' :
      status === 'pending' ? 'Pending' :
      'Inactive'
    }}</p>

    <!-- ❌ 复杂计算 -->
    <p>{{ (price * quantity * (1 - discount / 100)).toFixed(2) }}</p>
  </div>
</template>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 影响模板可读性
- 逻辑难以复用
- 难以测试

**修复建议**:
1. 将复杂表达式提取到 computed：
   ```javascript
   computed: {
     statusText() {
       const statusMap = {
         active: 'Active',
         pending: 'Pending',
         inactive: 'Inactive'
       }
       return statusMap[this.status] || 'Unknown'
     }
   }
   ```

2. 使用 methods 处理复杂逻辑

---

## 总结

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| VUE-SCRIPT-001 | Script 结构顺序规范 | 🟡 Suggestion |
| VUE-SCRIPT-002 | 生命周期钩子使用规范 | 🔴 Critical |
| VUE-SCRIPT-003 | computed 使用规范 | 🟡 Suggestion |
| VUE-SCRIPT-004 | watch 使用规范 | 🟡 Suggestion |
| VUE-SCRIPT-005 | methods 命名规范 | 🟡 Suggestion |
| VUE-SCRIPT-006 | data 必须是函数 | 🔴 Critical |
| VUE-SCRIPT-007 | 避免在 created/mounted 中直接操作 DOM | 🟢 Nice to Have |
| VUE-SCRIPT-008 | 使用 $emit 传递事件 | 🟡 Suggestion |
| VUE-SCRIPT-009 | 避免在模板中使用复杂表达式 | 🟢 Nice to Have |

**严重级别统计**:
- 🔴 Critical: 2 条
- 🟡 Suggestion: 5 条
- 🟢 Nice to Have: 2 条

**参考文档**:
- Vue 官方风格指南: https://cn.vuejs.org/v2/style-guide/
- 公司内部 Vue 开发规范: https://kb.example.com/page/2747146127
