# Vue 组件规范

> 基于 Vue 官方风格指南和公司内部开发规范

本文件定义 Vue.js 组件开发的核心规范，包括 Prop 定义、样式作用域、组件职责、组件通信等规则。

---

## 规则索引

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| VUE-COMP-001 | Prop 定义必须详细 | 🔴 |
| VUE-COMP-002 | Prop 命名使用 camelCase | 🟡 |
| VUE-COMP-003 | 禁止直接修改 Prop | 🔴 |
| VUE-COMP-004 | 组件样式必须使用 scoped | 🟡 |
| VUE-COMP-005 | 组件必须有明确的 Props 验证 | 🟡 |
| VUE-COMP-006 | 组件事件命名使用 kebab-case | 🟡 |
| VUE-COMP-007 | 避免使用 $parent 和 $children | 🟡 |
| VUE-COMP-008 | 组件通信使用规范方式 | 🟡 |
| VUE-COMP-009 | 公共组件必须有使用文档 | 🟡 |
| VUE-COMP-010 | 组件 Props 数量控制 | 🟢 |
| VUE-COMP-011 | 组件必须可测试 | 🟡 |
| VUE-COMP-012 | 组件应该是受控的 | 🟡 |

---

## 规则详情

### 🔴 VUE-COMP-001: Prop 定义必须详细

**规则描述**:
Prop 定义应该尽量详细，必须包含类型、注释、required 或 default，以及必要的 validator 验证。

**检查要点**:
- [ ] Prop 是否定义了类型（type）
- [ ] Prop 是否有注释说明
- [ ] Prop 是否指定了 required 或 default
- [ ] 复杂 Prop 是否有 validator 验证

**正例**:
```vue
<script>
export default {
  name: 'UserCard',
  props: {
    // 用户状态，用于控制卡片颜色
    status: {
      type: String,
      required: true,
      validator: function (value) {
        return ['success', 'warning', 'error'].indexOf(value) !== -1
      }
    },

    // 用户级别，用于显示等级标识
    userLevel: {
      type: Number,
      required: true,
      validator: function (value) {
        return value >= 1 && value <= 10
      }
    },

    // 用户头像 URL
    avatar: {
      type: String,
      default: 'https://example.com/default-avatar.png'
    },

    // 是否显示详细信息
    showDetails: {
      type: Boolean,
      default: false
    }
  }
}
</script>
```

```vue
<!-- Vue 3 Composition API -->
<script setup>
defineProps({
  // 用户状态
  status: {
    type: String,
    required: true,
    validator: (value) => ['success', 'warning', 'error'].includes(value)
  },

  // 用户数据对象
  userData: {
    type: Object,
    required: true,
    validator: (value) => {
      return value.id && value.name && value.email
    }
  }
})
</script>
```

**反例**:
```vue
<script>
export default {
  props: {
    // ❌ 只定义类型，缺少注释、required/default
    status: String,

    // ❌ 缺少 validator 验证
    userLevel: {
      type: Number
    },

    // ❌ 缺少类型定义
    avatar: {
      default: 'default.png'
    },

    // ❌ 完全没有定义
    showDetails: {}
  }
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- Prop 类型错误导致运行时错误
- 缺少验证导致传入无效数据
- 缺少注释影响组件使用
- 难以发现和调试问题

**修复建议**:
1. 为每个 Prop 添加完整定义：type + 注释 + required/default
2. 对于枚举值，必须添加 validator 验证
3. 对于对象类型，验证必需字段
4. 使用 TypeScript 可以提供更好的类型检查

---

### 🟡 VUE-COMP-002: Prop 命名使用 camelCase

**规则描述**:
Prop 命名必须使用 camelCase（小驼峰）格式，在模板中使用时自动转换为 kebab-case。

**检查要点**:
- [ ] Prop 定义是否使用 camelCase
- [ ] 是否避免使用 kebab-case 或 snake_case
- [ ] 模板中使用是否正确

**正例**:
```vue
<script>
export default {
  props: {
    // ✅ 使用 camelCase
    userName: String,
    userId: Number,
    isActive: Boolean,
    maxCount: Number
  }
}
</script>

<template>
  <!-- 在模板中使用 kebab-case -->
  <UserCard
    :user-name="name"
    :user-id="id"
    :is-active="active"
    :max-count="100"
  />
</template>
```

**反例**:
```vue
<script>
export default {
  props: {
    // ❌ 使用 kebab-case
    'user-name': String,

    // ❌ 使用 snake_case
    user_id: Number,

    // ❌ 使用 PascalCase
    IsActive: Boolean
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 不符合 Vue 官方规范
- 影响代码一致性
- 可能导致 Prop 传递错误

**修复建议**:
1. Prop 定义统一使用 camelCase
2. 模板中使用时自动转换为 kebab-case
3. 配置 ESLint 规则 `vue/prop-name-casing` 自动检查

---

### 🔴 VUE-COMP-003: 禁止直接修改 Prop

**规则描述**:
禁止在组件内部直接修改 Prop 的值，应该通过事件通知父组件修改，或者使用本地 data/computed 处理。

**检查要点**:
- [ ] 是否直接修改 Prop 值
- [ ] 是否通过 $emit 通知父组件
- [ ] 是否使用本地变量处理

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 使用本地变量 -->
    <input v-model="localValue" @input="handleInput" />
  </div>
</template>

<script>
export default {
  props: {
    value: {
      type: String,
      required: true
    }
  },
  data() {
    return {
      // ✅ 使用本地变量存储 Prop 的副本
      localValue: this.value
    }
  },
  watch: {
    // ✅ 监听 Prop 变化，同步到本地变量
    value(newVal) {
      this.localValue = newVal
    }
  },
  methods: {
    handleInput() {
      // ✅ 通过事件通知父组件
      this.$emit('input', this.localValue)
    }
  }
}
</script>
```

```vue
<!-- Vue 3 Composition API -->
<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  modelValue: {
    type: String,
    required: true
  }
})

const emit = defineEmits(['update:modelValue'])

// ✅ 使用本地 ref
const localValue = ref(props.modelValue)

// ✅ 监听 Prop 变化
watch(() => props.modelValue, (newVal) => {
  localValue.value = newVal
})

// ✅ 通过事件通知父组件
const handleInput = () => {
  emit('update:modelValue', localValue.value)
}
</script>
```

**反例**:
```vue
<script>
export default {
  props: {
    value: String
  },
  methods: {
    handleInput(event) {
      // ❌ 直接修改 Prop
      this.value = event.target.value
    },

    reset() {
      // ❌ 直接修改 Prop
      this.value = ''
    }
  }
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- 违反 Vue 单向数据流原则
- 导致数据流混乱，难以追踪
- 父组件数据可能被意外修改
- 可能导致难以调试的 bug

**修复建议**:
1. 使用本地 data/ref 存储 Prop 的副本
2. 通过 $emit 或 defineEmits 通知父组件修改
3. 使用 v-model 实现双向绑定（Vue 3 推荐）
4. 使用 computed 计算属性处理 Prop

---

### 🟡 VUE-COMP-004: 组件样式必须使用 scoped

**规则描述**:
组件的 `<style>` 标签必须使用 `scoped` 属性，避免样式污染全局。

**检查要点**:
- [ ] style 标签是否使用 scoped
- [ ] 是否避免全局样式污染
- [ ] 特殊情况是否有明确说明

**正例**:
```vue
<template>
  <div class="user-card">
    <h3 class="title">{{ name }}</h3>
    <p class="description">{{ bio }}</p>
  </div>
</template>

<style scoped>
/* ✅ 使用 scoped，样式只作用于当前组件 */
.user-card {
  padding: 20px;
  border: 1px solid #e0e0e0;
}

.title {
  font-size: 18px;
  color: #333;
}

.description {
  font-size: 14px;
  color: #666;
}
</style>
```

```vue
<!-- 需要全局样式时，单独声明 -->
<style scoped>
/* 组件样式 */
.user-card {
  padding: 20px;
}
</style>

<style>
/* ✅ 明确需要全局样式时，单独声明（需要注释说明原因） */
/* 全局覆盖第三方组件样式 */
.el-button {
  border-radius: 4px;
}
</style>
```

**反例**:
```vue
<template>
  <div class="user-card">
    <h3 class="title">{{ name }}</h3>
  </div>
</template>

<style>
/* ❌ 没有使用 scoped，会污染全局样式 */
.user-card {
  padding: 20px;
}

/* ❌ 可能与其他组件的 .title 冲突 */
.title {
  font-size: 18px;
}
</style>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 样式污染全局，影响其他组件
- 样式冲突难以调试
- 组件不可复用

**修复建议**:
1. 所有组件样式默认使用 scoped
2. 需要全局样式时，单独声明并注释说明原因
3. 使用 CSS Modules 或 CSS-in-JS 方案
4. 配置 ESLint 规则 `vue/require-scoped-styles` 自动检查

---

### 🟡 VUE-COMP-005: 组件必须有明确的 Props 验证

**规则描述**:
组件的 Props 必须有明确的类型验证和业务逻辑验证，确保传入数据的正确性。

**检查要点**:
- [ ] Props 是否有类型验证
- [ ] 枚举值是否有 validator
- [ ] 对象类型是否验证必需字段
- [ ] 数值范围是否有验证

**正例**:
```vue
<script>
export default {
  props: {
    // ✅ 枚举值验证
    size: {
      type: String,
      default: 'medium',
      validator: (value) => {
        return ['small', 'medium', 'large'].includes(value)
      }
    },

    // ✅ 数值范围验证
    age: {
      type: Number,
      required: true,
      validator: (value) => {
        return value >= 0 && value <= 150
      }
    },

    // ✅ 对象结构验证
    user: {
      type: Object,
      required: true,
      validator: (value) => {
        // 验证必需字段
        return value.id && value.name && value.email
      }
    },

    // ✅ 数组内容验证
    tags: {
      type: Array,
      default: () => [],
      validator: (value) => {
        // 验证数组元素都是字符串
        return value.every(item => typeof item === 'string')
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
  props: {
    // ❌ 枚举值没有验证
    size: {
      type: String,
      default: 'medium'
    },

    // ❌ 数值没有范围验证
    age: {
      type: Number
    },

    // ❌ 对象没有结构验证
    user: {
      type: Object,
      required: true
    },

    // ❌ 数组没有内容验证
    tags: {
      type: Array,
      default: () => []
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 传入无效数据导致运行时错误
- 难以发现和调试问题
- 组件健壮性差

**修复建议**:
1. 为枚举值添加 validator 验证
2. 为数值添加范围验证
3. 为对象添加结构验证
4. 为数组添加内容验证
5. 使用 TypeScript 提供更强的类型检查

---

### 🟡 VUE-COMP-006: 组件事件命名使用 kebab-case

**规则描述**:
组件自定义事件命名必须使用 kebab-case（短横线分隔）格式，与 HTML 事件保持一致。

**检查要点**:
- [ ] 事件名是否使用 kebab-case
- [ ] 是否避免使用 camelCase
- [ ] 事件名是否语义清晰

**正例**:
```vue
<script>
export default {
  methods: {
    handleClick() {
      // ✅ 使用 kebab-case
      this.$emit('item-click', this.item)
    },

    handleUpdate() {
      // ✅ 使用 kebab-case
      this.$emit('update:model-value', this.value)
    },

    handleDelete() {
      // ✅ 使用 kebab-case
      this.$emit('item-delete', this.item.id)
    }
  }
}
</script>

<template>
  <!-- 在父组件中监听 -->
  <UserCard
    @item-click="handleItemClick"
    @update:model-value="handleUpdate"
    @item-delete="handleDelete"
  />
</template>
```

```vue
<!-- Vue 3 Composition API -->
<script setup>
const emit = defineEmits([
  'item-click',        // ✅ kebab-case
  'update:modelValue', // ✅ v-model 事件
  'item-delete'        // ✅ kebab-case
])

const handleClick = () => {
  emit('item-click', item.value)
}
</script>
```

**反例**:
```vue
<script>
export default {
  methods: {
    handleClick() {
      // ❌ 使用 camelCase
      this.$emit('itemClick', this.item)
    },

    handleUpdate() {
      // ❌ 使用 PascalCase
      this.$emit('UpdateValue', this.value)
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 不符合 Vue 官方规范
- 影响代码一致性
- HTML 中事件名不区分大小写可能导致问题

**修复建议**:
1. 所有自定义事件使用 kebab-case 命名
2. 使用动词开头：`item-click`, `data-update`, `form-submit`
3. 配置 ESLint 规则 `vue/custom-event-name-casing` 自动检查

---

### 🟡 VUE-COMP-007: 避免使用 $parent 和 $children

**规则描述**:
避免使用 `$parent` 和 `$children` 访问父子组件，应该使用 Props 和事件进行通信。

**检查要点**:
- [ ] 是否使用了 $parent
- [ ] 是否使用了 $children
- [ ] 是否可以用 Props/Events 替代

**正例**:
```vue
<!-- 子组件 -->
<script>
export default {
  props: {
    // ✅ 通过 Props 接收父组件数据
    parentData: {
      type: Object,
      required: true
    }
  },
  methods: {
    handleClick() {
      // ✅ 通过事件通知父组件
      this.$emit('child-click', this.data)
    }
  }
}
</script>

<!-- 父组件 -->
<template>
  <ChildComponent
    :parent-data="data"
    @child-click="handleChildClick"
  />
</template>
```

```vue
<!-- 使用 provide/inject（跨级通信） -->
<!-- 祖先组件 -->
<script>
export default {
  provide() {
    return {
      // ✅ 使用 provide 提供数据
      theme: this.theme,
      updateTheme: this.updateTheme
    }
  }
}
</script>

<!-- 后代组件 -->
<script>
export default {
  inject: ['theme', 'updateTheme'],  // ✅ 使用 inject 接收
  methods: {
    changeTheme() {
      this.updateTheme('dark')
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
    getData() {
      // ❌ 使用 $parent 访问父组件
      const parentData = this.$parent.data
      return parentData
    },

    updateChild() {
      // ❌ 使用 $children 访问子组件
      this.$children[0].update()
    },

    callParentMethod() {
      // ❌ 调用父组件方法
      this.$parent.refresh()
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 组件耦合度高，难以复用
- 组件结构变化时容易出错
- 难以测试和维护

**修复建议**:
1. 使用 Props 向下传递数据
2. 使用 Events 向上通知父组件
3. 跨级通信使用 provide/inject
4. 全局状态使用 Vuex/Pinia

---

### 🟡 VUE-COMP-008: 组件通信使用规范方式

**规则描述**:
组件间通信必须使用规范的方式：父子组件用 Props/Events，兄弟组件用事件总线或状态管理，跨级组件用 provide/inject。

**检查要点**:
- [ ] 父子通信是否使用 Props/Events
- [ ] 兄弟通信是否使用事件总线或状态管理
- [ ] 跨级通信是否使用 provide/inject
- [ ] 是否避免使用 $parent/$children

**正例**:
```vue
<!-- 1. 父子通信：Props/Events -->
<!-- 父组件 -->
<template>
  <ChildComponent
    :user-data="userData"
    @update-user="handleUpdateUser"
  />
</template>

<!-- 子组件 -->
<script>
export default {
  props: ['userData'],
  methods: {
    updateUser() {
      this.$emit('update-user', newData)
    }
  }
}
</script>

<!-- 2. 兄弟通信：事件总线（Vue 2） -->
<script>
// event-bus.js
import Vue from 'vue'
export const EventBus = new Vue()

// 组件 A
import { EventBus } from './event-bus'
EventBus.$emit('data-update', data)

// 组件 B
import { EventBus } from './event-bus'
EventBus.$on('data-update', (data) => {
  // 处理数据
})
</script>

<!-- 3. 跨级通信：provide/inject -->
<script>
// 祖先组件
export default {
  provide() {
    return {
      appContext: this.context
    }
  }
}

// 后代组件
export default {
  inject: ['appContext']
}
</script>

<!-- 4. 全局状态：Vuex/Pinia -->
<script>
// store.js
export const useUserStore = defineStore('user', {
  state: () => ({
    userData: {}
  }),
  actions: {
    updateUser(data) {
      this.userData = data
    }
  }
})

// 组件中使用
import { useUserStore } from '@/stores/user'
const userStore = useUserStore()
userStore.updateUser(newData)
</script>
```

**反例**:
```vue
<script>
// ❌ 使用 $parent 访问父组件
this.$parent.updateData()

// ❌ 使用 $children 访问子组件
this.$children[0].refresh()

// ❌ 使用 $root 访问根实例
this.$root.globalData = data

// ❌ 在组件内部直接修改 Vuex state
this.$store.state.user = newUser  // 应该使用 mutation
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 组件耦合度高
- 数据流混乱
- 难以维护和测试

**修复建议**:
1. 父子通信：Props + Events
2. 兄弟通信：事件总线（小项目）或 Vuex/Pinia（大项目）
3. 跨级通信：provide/inject
4. 全局状态：Vuex/Pinia

---

### 🟡 VUE-COMP-009: 公共组件必须有使用文档

**规则描述**:
公共组件必须提供完整的使用文档，包括功能说明、Props、Events、Slots、使用示例。

**检查要点**:
- [ ] 是否有组件功能说明
- [ ] 是否有 Props 文档
- [ ] 是否有 Events 文档
- [ ] 是否有使用示例

**正例**:
```vue
<template>
  <button
    :class="['btn', `btn-${type}`, { 'btn-disabled': disabled }]"
    :disabled="disabled"
    @click="handleClick"
  >
    <slot></slot>
  </button>
</template>

<script>
/**
 * Button 按钮组件
 *
 * @description 通用按钮组件，支持多种类型和状态
 *
 * @props {String} type - 按钮类型：'primary' | 'success' | 'warning' | 'danger'，默认 'primary'
 * @props {Boolean} disabled - 是否禁用，默认 false
 *
 * @events {click} - 点击按钮时触发，参数为 Event 对象
 *
 * @slots {default} - 按钮文本内容
 *
 * @example
 * <Button type="primary" @click="handleClick">
 *   点击我
 * </Button>
 *
 * @example
 * <Button type="danger" :disabled="isLoading">
 *   删除
 * </Button>
 */
export default {
  name: 'Button',
  props: {
    type: {
      type: String,
      default: 'primary',
      validator: (value) => {
        return ['primary', 'success', 'warning', 'danger'].includes(value)
      }
    },
    disabled: {
      type: Boolean,
      default: false
    }
  },
  methods: {
    handleClick(event) {
      if (!this.disabled) {
        this.$emit('click', event)
      }
    }
  }
}
</script>

<style scoped>
.btn {
  padding: 8px 16px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.btn-primary {
  background-color: #409eff;
  color: white;
}

.btn-disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
```

**反例**:
```vue
<!-- ❌ 缺少文档注释 -->
<script>
export default {
  name: 'Button',
  props: {
    type: String,
    disabled: Boolean
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 组件难以使用
- 团队协作效率低
- 新人学习成本高

**修复建议**:
1. 使用 JSDoc 格式编写组件文档
2. 包含完整的 Props、Events、Slots 说明
3. 提供多个使用示例
4. 使用 Storybook 生成可交互的组件文档

---

### 🟢 VUE-COMP-010: 组件 Props 数量控制

**规则描述**:
单个组件的 Props 数量不宜过多，建议不超过 10 个，超过则应考虑拆分组件或使用对象传递。

**检查要点**:
- [ ] Props 数量是否超过 10 个
- [ ] 是否可以合并为对象
- [ ] 是否可以拆分组件

**正例**:
```vue
<!-- ✅ 使用对象传递多个相关属性 -->
<script>
export default {
  props: {
    // 用户配置对象
    userConfig: {
      type: Object,
      required: true,
      validator: (value) => {
        return value.name && value.email && value.avatar
      }
    },

    // 显示配置对象
    displayConfig: {
      type: Object,
      default: () => ({
        showAvatar: true,
        showEmail: true,
        showBio: false
      })
    }
  }
}
</script>

<!-- 使用 -->
<UserCard
  :user-config="{ name: '张三', email: 'zhangsan@example.com', avatar: 'avatar.jpg' }"
  :display-config="{ showAvatar: true, showEmail: true }"
/>
```

**反例**:
```vue
<!-- ❌ Props 过多，难以维护 -->
<script>
export default {
  props: {
    userName: String,
    userEmail: String,
    userAvatar: String,
    userBio: String,
    userAge: Number,
    userGender: String,
    userPhone: String,
    userAddress: String,
    showAvatar: Boolean,
    showEmail: Boolean,
    showBio: Boolean,
    showAge: Boolean  // 12 个 Props，过多
  }
}
</script>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 轻微影响组件可维护性
- 组件使用略显复杂

**修复建议**:
1. 将相关属性合并为对象
2. 拆分为多个子组件
3. 使用配置对象传递可选属性

---

### 🟡 VUE-COMP-011: 组件必须可测试

**规则描述**:
组件设计时应该考虑可测试性，避免使用难以测试的模式（如直接操作 DOM、依赖全局状态等）。

**检查要点**:
- [ ] 组件是否避免直接操作 DOM
- [ ] 组件是否避免依赖全局状态
- [ ] 组件逻辑是否可以独立测试
- [ ] 是否有单元测试

**正例**:
```vue
<script>
export default {
  props: {
    // ✅ 通过 Props 接收数据，易于测试
    items: {
      type: Array,
      required: true
    }
  },
  computed: {
    // ✅ 使用 computed，逻辑独立，易于测试
    filteredItems() {
      return this.items.filter(item => item.active)
    }
  },
  methods: {
    // ✅ 纯函数，易于测试
    handleClick(item) {
      this.$emit('item-click', item)
    }
  }
}
</script>

<!-- 测试代码 -->
<script>
import { mount } from '@vue/test-utils'
import MyComponent from './MyComponent.vue'

describe('MyComponent', () => {
  it('filters active items', () => {
    const wrapper = mount(MyComponent, {
      propsData: {
        items: [
          { id: 1, active: true },
          { id: 2, active: false }
        ]
      }
    })

    expect(wrapper.vm.filteredItems).toHaveLength(1)
  })

  it('emits item-click event', () => {
    const wrapper = mount(MyComponent, {
      propsData: { items: [] }
    })

    const item = { id: 1 }
    wrapper.vm.handleClick(item)

    expect(wrapper.emitted('item-click')[0][0]).toBe(item)
  })
})
</script>
```

**反例**:
```vue
<script>
export default {
  data() {
    return {
      // ❌ 依赖全局状态，难以测试
      items: window.globalData.items
    }
  },
  mounted() {
    // ❌ 直接操作 DOM，难以测试
    document.querySelector('.container').style.color = 'red'

    // ❌ 依赖外部 API，难以测试
    this.fetchData()
  },
  methods: {
    async fetchData() {
      // ❌ 直接调用 API，没有注入依赖
      const response = await fetch('/api/data')
      this.items = await response.json()
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 组件难以测试
- 代码质量无法保证
- 重构困难

**修复建议**:
1. 通过 Props 接收数据，避免依赖全局状态
2. 避免直接操作 DOM
3. API 调用通过依赖注入
4. 编写单元测试覆盖核心逻辑

---

### 🟡 VUE-COMP-012: 组件应该是受控的

**规则描述**:
组件应该遵循"受控组件"模式，数据流单向（Props 向下，Events 向上），避免内部状态与外部状态不同步。

**检查要点**:
- [ ] 组件是否通过 Props 接收数据
- [ ] 组件是否通过 Events 通知变更
- [ ] 是否避免内部状态与外部状态冲突

**正例**:
```vue
<!-- ✅ 受控组件 -->
<template>
  <input
    :value="modelValue"
    @input="handleInput"
  />
</template>

<script>
export default {
  props: {
    // ✅ 通过 Props 接收值
    modelValue: {
      type: String,
      required: true
    }
  },
  methods: {
    handleInput(event) {
      // ✅ 通过 Event 通知父组件
      this.$emit('update:modelValue', event.target.value)
    }
  }
}
</script>

<!-- 父组件使用 -->
<template>
  <MyInput v-model="inputValue" />
</template>
```

```vue
<!-- Vue 3 Composition API -->
<script setup>
defineProps({
  modelValue: {
    type: String,
    required: true
  }
})

const emit = defineEmits(['update:modelValue'])

const handleInput = (event) => {
  emit('update:modelValue', event.target.value)
}
</script>
```

**反例**:
```vue
<!-- ❌ 非受控组件，内部状态独立 -->
<template>
  <input v-model="internalValue" />
</template>

<script>
export default {
  props: {
    value: String
  },
  data() {
    return {
      // ❌ 内部状态，与外部 Props 可能不同步
      internalValue: this.value
    }
  }
  // ❌ 没有通知父组件数据变化
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 数据流混乱
- 父组件无法控制子组件状态
- 难以追踪数据变化

**修复建议**:
1. 使用 v-model 实现双向绑定
2. Props 向下传递数据
3. Events 向上通知变更
4. 避免内部维护独立状态

---

## 参考资料

- Vue 官方风格指南: https://cn.vuejs.org/v2/style-guide/
- Vue 3 组件文档: https://cn.vuejs.org/guide/components/
- 公司内部 Vue 开发规范: https://kb.example.com/page/2747146127
