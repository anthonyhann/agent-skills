# Vue 模板规范

> 基于 Vue 官方风格指南和公司内部开发规范

本文件定义 Vue.js 模板开发的核心规范，包括表达式简化、指令使用、key 绑定、性能优化等规则。

---

## 规则索引

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| VUE-TPL-001 | 模板中使用简单的表达式 | 🟡 |
| VUE-TPL-002 | 指令都使用缩写形式 | 🟢 |
| VUE-TPL-003 | v-for 必须设置 key | 🔴 |
| VUE-TPL-004 | v-for 与 v-if 不能同时使用 | 🟡 |
| VUE-TPL-005 | v-show vs v-if 选择 | 🟢 |
| VUE-TPL-006 | 避免在模板中使用复杂逻辑 | 🟡 |
| VUE-TPL-007 | 模板表达式中避免使用方法调用 | 🟢 |
| VUE-TPL-008 | 使用计算属性代替复杂表达式 | 🟡 |
| VUE-TPL-009 | 模板中避免使用 this | 🟢 |
| VUE-TPL-010 | 合理使用 v-once 优化性能 | 🟢 |

---

## 规则详情

### 🟡 VUE-TPL-001: 模板中使用简单的表达式

**规则描述**:
模板中的表达式应该保持简单，复杂的逻辑应该抽取到计算属性或方法中，提高模板的可读性和可维护性。

**检查要点**:
- [ ] 表达式是否过于复杂
- [ ] 是否包含多层嵌套运算
- [ ] 是否可以抽取为计算属性
- [ ] 是否影响模板可读性

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 简单表达式 -->
    <p>{{ userName }}</p>
    <p>{{ fullName }}</p>
    <p>{{ isVip ? 'VIP用户' : '普通用户' }}</p>
  </div>
</template>

<script>
export default {
  data() {
    return {
      firstName: '张',
      lastName: '三',
      userName: 'zhangsan'
    }
  },
  computed: {
    // ✅ 复杂逻辑放在计算属性中
    fullName() {
      return `${this.firstName}${this.lastName}`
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
    <p>{{ firstName + ' ' + lastName + (age > 18 ? ' (成年)' : ' (未成年)') }}</p>

    <!-- ❌ 多层嵌套运算 -->
    <p>{{ list.filter(item => item.status === 'active').map(item => item.name).join(', ') }}</p>

    <!-- ❌ 复杂三元运算 -->
    <p>{{ userLevel > 5 ? (userLevel > 8 ? 'VIP' : '高级用户') : '普通用户' }}</p>
  </div>
</template>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响模板可读性
- 难以维护和调试
- 逻辑重复使用困难
- 不利于单元测试

**修复建议**:
1. 将复杂表达式抽取为计算属性
2. 三元运算最多一层嵌套
3. 数组操作放在 computed 中
4. 保持模板简洁清晰

---

### 🟢 VUE-TPL-002: 指令都使用缩写形式

**规则描述**:
Vue 指令应该使用缩写形式，提高代码简洁性和一致性：`v-bind:` → `:`，`v-on:` → `@`，`v-slot:` → `#`。

**检查要点**:
- [ ] v-bind 是否使用 : 缩写
- [ ] v-on 是否使用 @ 缩写
- [ ] v-slot 是否使用 # 缩写
- [ ] 是否保持项目内一致性

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 使用缩写形式 -->
    <img :src="avatarUrl" :alt="userName" />

    <button @click="handleClick" @mouseenter="handleHover">
      点击
    </button>

    <input
      :value="inputValue"
      :disabled="isDisabled"
      @input="handleInput"
      @focus="handleFocus"
    />

    <MyComponent #header>
      <h1>标题</h1>
    </MyComponent>
  </div>
</template>
```

**反例**:
```vue
<template>
  <div>
    <!-- ❌ 使用完整形式 -->
    <img v-bind:src="avatarUrl" v-bind:alt="userName" />

    <button v-on:click="handleClick">
      点击
    </button>

    <input
      v-bind:value="inputValue"
      v-on:input="handleInput"
    />

    <MyComponent v-slot:header>
      <h1>标题</h1>
    </MyComponent>
  </div>
</template>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 轻微影响代码简洁性
- 影响代码风格一致性

**修复建议**:
1. 统一使用缩写形式：`:` 代替 `v-bind:`
2. 统一使用缩写形式：`@` 代替 `v-on:`
3. 统一使用缩写形式：`#` 代替 `v-slot:`
4. 配置 ESLint 规则 `vue/v-on-style` 和 `vue/v-bind-style` 自动检查

---

### 🔴 VUE-TPL-003: v-for 必须设置 key

**规则描述**:
使用 `v-for` 渲染列表时，必须为每个元素设置唯一的 `key` 属性，以便 Vue 正确追踪节点变化，提高渲染性能。

**检查要点**:
- [ ] v-for 是否设置了 key
- [ ] key 是否唯一
- [ ] key 是否稳定（不使用 index）
- [ ] key 是否使用了合适的值

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 使用唯一 ID 作为 key -->
    <div
      v-for="user in userList"
      :key="user.id"
    >
      {{ user.name }}
    </div>

    <!-- ✅ 使用复合 key -->
    <div
      v-for="item in items"
      :key="`${item.category}-${item.id}`"
    >
      {{ item.name }}
    </div>

    <!-- ✅ 字符串数组使用 item + index -->
    <li
      v-for="(tag, index) in tags"
      :key="`tag-${index}-${tag}`"
    >
      {{ tag }}
    </li>
  </div>
</template>

<script>
export default {
  data() {
    return {
      userList: [
        { id: 1, name: '张三' },
        { id: 2, name: '李四' }
      ],
      items: [],
      tags: ['Vue', 'React', 'Angular']
    }
  }
}
</script>
```

**反例**:
```vue
<template>
  <div>
    <!-- ❌ 没有设置 key -->
    <div v-for="user in userList">
      {{ user.name }}
    </div>

    <!-- ❌ 使用 index 作为 key（列表会变化时不推荐） -->
    <div
      v-for="(user, index) in userList"
      :key="index"
    >
      {{ user.name }}
    </div>

    <!-- ❌ 使用不稳定的值作为 key -->
    <div
      v-for="user in userList"
      :key="Math.random()"
    >
      {{ user.name }}
    </div>
  </div>
</template>
```

**严重级别**: 🔴 Critical

**影响范围**:
- 严重影响渲染性能
- 导致列表更新错误
- 组件状态可能错乱
- 动画效果异常
- 可能导致数据显示错误

**修复建议**:
1. 始终为 v-for 设置唯一的 key
2. 优先使用数据的唯一 ID 作为 key
3. 避免使用 index 作为 key（除非列表静态不变）
4. 避免使用随机值或不稳定的值作为 key
5. 配置 ESLint 规则 `vue/require-v-for-key` 自动检查

---

### 🟡 VUE-TPL-004: v-for 与 v-if 不能同时使用

**规则描述**:
不应该在同一元素上同时使用 `v-for` 和 `v-if`，因为 `v-if` 的优先级更高（Vue 3）或 `v-for` 优先级更高（Vue 2），容易导致性能问题。

**检查要点**:
- [ ] 同一元素上是否同时使用了 v-for 和 v-if
- [ ] 是否可以使用 computed 过滤数据
- [ ] 是否可以使用 template 包裹
- [ ] 是否理解优先级规则

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 使用 computed 过滤数据 -->
    <div
      v-for="user in activeUsers"
      :key="user.id"
    >
      {{ user.name }}
    </div>

    <!-- ✅ 使用 template 包裹 v-if -->
    <template v-if="isVisible">
      <div
        v-for="user in users"
        :key="user.id"
      >
        {{ user.name }}
      </div>
    </template>

    <!-- ✅ 条件渲染整个列表 -->
    <ul v-if="users.length > 0">
      <li
        v-for="user in users"
        :key="user.id"
      >
        {{ user.name }}
      </li>
    </ul>
  </div>
</template>

<script>
export default {
  data() {
    return {
      users: [
        { id: 1, name: '张三', active: true },
        { id: 2, name: '李四', active: false }
      ],
      isVisible: true
    }
  },
  computed: {
    // ✅ 使用 computed 过滤
    activeUsers() {
      return this.users.filter(user => user.active)
    }
  }
}
</script>
```

**反例**:
```vue
<template>
  <div>
    <!-- ❌ 同时使用 v-for 和 v-if -->
    <div
      v-for="user in users"
      v-if="user.active"
      :key="user.id"
    >
      {{ user.name }}
    </div>

    <!-- ❌ 用 v-if 判断列表本身是否渲染 -->
    <li
      v-for="user in users"
      v-if="users.length > 0"
      :key="user.id"
    >
      {{ user.name }}
    </li>
  </div>
</template>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响渲染性能
- 每次重新渲染都会遍历整个列表
- Vue 2 和 Vue 3 行为不一致
- 代码可读性差

**修复建议**:
1. 使用 computed 过滤数据后再渲染
2. 使用 template 标签分离 v-if 和 v-for
3. 将 v-if 移到父元素或使用条件渲染整个列表
4. 配置 ESLint 规则 `vue/no-use-v-if-with-v-for` 自动检查

---

### 🟢 VUE-TPL-005: v-show vs v-if 选择

**规则描述**:
根据使用场景选择 `v-show` 或 `v-if`：频繁切换使用 `v-show`，条件很少改变使用 `v-if`。

**检查要点**:
- [ ] 是否需要频繁切换显示隐藏
- [ ] 是否有运行时条件变化
- [ ] 初始渲染成本是否重要
- [ ] 是否需要懒加载

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 频繁切换使用 v-show -->
    <div class="tooltip" v-show="isTooltipVisible">
      提示信息
    </div>

    <div class="modal" v-show="isModalOpen">
      模态框内容
    </div>

    <!-- ✅ 条件很少改变使用 v-if -->
    <div v-if="userRole === 'admin'">
      管理员面板
    </div>

    <div v-if="hasPermission">
      敏感操作区域
    </div>

    <!-- ✅ 懒加载使用 v-if -->
    <HeavyComponent v-if="shouldLoadComponent" />
  </div>
</template>

<script>
export default {
  data() {
    return {
      // 频繁切换的状态
      isTooltipVisible: false,
      isModalOpen: false,

      // 很少改变的条件
      userRole: 'admin',
      hasPermission: true,
      shouldLoadComponent: false
    }
  }
}
</script>
```

**反例**:
```vue
<template>
  <div>
    <!-- ❌ 频繁切换使用 v-if，性能差 -->
    <div v-if="isHovering">
      鼠标悬停提示
    </div>

    <!-- ❌ 条件很少改变使用 v-show，初始渲染成本高 -->
    <AdminPanel v-show="userRole === 'admin'" />

    <!-- ❌ 需要懒加载使用 v-show -->
    <HeavyComponent v-show="shouldLoad" />
  </div>
</template>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 轻微影响性能
- 初始渲染时间可能增加
- 切换性能可能降低

**修复建议**:
1. 频繁切换场景使用 `v-show`（切换成本低）
2. 条件很少改变使用 `v-if`（初始渲染成本低）
3. 需要懒加载使用 `v-if`
4. v-show 不支持 template 标签和 v-else

---

### 🟡 VUE-TPL-006: 避免在模板中使用复杂逻辑

**规则描述**:
模板中应该只包含简单的展示逻辑，复杂的业务逻辑应该放在 computed、methods 或 script 中。

**检查要点**:
- [ ] 模板中是否有复杂的条件判断
- [ ] 是否有复杂的数据转换
- [ ] 是否有多层嵌套运算
- [ ] 是否影响模板可读性

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 简单的展示逻辑 -->
    <p>{{ userName }}</p>
    <p>{{ formattedDate }}</p>
    <p class="status" :class="statusClass">{{ statusText }}</p>

    <button :disabled="isSubmitDisabled">
      {{ submitButtonText }}
    </button>
  </div>
</template>

<script>
export default {
  data() {
    return {
      userName: '张三',
      date: new Date(),
      status: 'active',
      formData: {}
    }
  },
  computed: {
    // ✅ 复杂逻辑放在 computed 中
    formattedDate() {
      return this.date.toLocaleDateString('zh-CN')
    },

    statusClass() {
      const classMap = {
        active: 'status-active',
        pending: 'status-pending',
        inactive: 'status-inactive'
      }
      return classMap[this.status] || ''
    },

    statusText() {
      const textMap = {
        active: '活跃',
        pending: '待审核',
        inactive: '已停用'
      }
      return textMap[this.status] || '未知'
    },

    isSubmitDisabled() {
      return !this.formData.name || !this.formData.email || this.formData.age < 18
    },

    submitButtonText() {
      return this.isSubmitDisabled ? '请完善信息' : '提交'
    }
  }
}
</script>
```

**反例**:
```vue
<template>
  <div>
    <!-- ❌ 复杂的日期格式化 -->
    <p>{{ new Date(date).toLocaleDateString('zh-CN', { year: 'numeric', month: '2-digit', day: '2-digit' }) }}</p>

    <!-- ❌ 复杂的条件判断 -->
    <p :class="status === 'active' ? 'status-active' : (status === 'pending' ? 'status-pending' : 'status-inactive')">
      {{ status === 'active' ? '活跃' : (status === 'pending' ? '待审核' : '已停用') }}
    </p>

    <!-- ❌ 复杂的业务逻辑 -->
    <button :disabled="!formData.name || !formData.email || formData.age < 18 || !formData.phone || formData.phone.length !== 11">
      {{ !formData.name || !formData.email ? '请完善信息' : '提交' }}
    </button>
  </div>
</template>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 严重影响模板可读性
- 难以维护和修改
- 逻辑无法复用
- 不利于单元测试

**修复建议**:
1. 将复杂逻辑抽取为 computed 属性
2. 将数据转换放在 computed 中
3. 将条件判断逻辑封装为 computed
4. 保持模板简洁，专注于展示

---

### 🟢 VUE-TPL-007: 模板表达式中避免使用方法调用

**规则描述**:
模板表达式中应该避免频繁调用方法，建议使用计算属性代替，因为计算属性有缓存机制，性能更好。

**检查要点**:
- [ ] 模板中是否频繁调用方法
- [ ] 方法是否有副作用
- [ ] 是否可以改用 computed
- [ ] 是否影响性能

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 使用 computed 属性 -->
    <p>{{ fullName }}</p>
    <p>{{ formattedPrice }}</p>
    <p>{{ itemCount }}</p>

    <!-- ✅ 事件处理使用方法 -->
    <button @click="handleSubmit">提交</button>
    <input @input="handleInput" />
  </div>
</template>

<script>
export default {
  data() {
    return {
      firstName: '张',
      lastName: '三',
      price: 99.99,
      items: [1, 2, 3]
    }
  },
  computed: {
    // ✅ 展示逻辑使用 computed
    fullName() {
      return `${this.firstName}${this.lastName}`
    },

    formattedPrice() {
      return `¥${this.price.toFixed(2)}`
    },

    itemCount() {
      return this.items.length
    }
  },
  methods: {
    // ✅ 事件处理使用 methods
    handleSubmit() {
      console.log('提交表单')
    },

    handleInput(event) {
      console.log('输入值:', event.target.value)
    }
  }
}
</script>
```

**反例**:
```vue
<template>
  <div>
    <!-- ❌ 模板中频繁调用方法，每次渲染都会执行 -->
    <p>{{ getFullName() }}</p>
    <p>{{ formatPrice() }}</p>
    <p>{{ getItemCount() }}</p>

    <!-- ❌ 在 v-for 中调用方法 -->
    <div v-for="item in items" :key="item.id">
      {{ formatItem(item) }}
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      firstName: '张',
      lastName: '三',
      price: 99.99,
      items: []
    }
  },
  methods: {
    // ❌ 展示逻辑使用 methods，无缓存
    getFullName() {
      console.log('getFullName 被调用')  // 每次渲染都会打印
      return `${this.firstName}${this.lastName}`
    },

    formatPrice() {
      return `¥${this.price.toFixed(2)}`
    },

    getItemCount() {
      return this.items.length
    },

    formatItem(item) {
      // 在 v-for 中调用，性能差
      return item.name.toUpperCase()
    }
  }
}
</script>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 影响渲染性能
- 方法会在每次重新渲染时执行
- 无法利用缓存机制
- 可能导致不必要的计算

**修复建议**:
1. 展示逻辑使用 computed 属性（有缓存）
2. 事件处理使用 methods
3. 避免在 v-for 中调用方法
4. 有副作用的操作使用 methods

---

### 🟡 VUE-TPL-008: 使用计算属性代替复杂表达式

**规则描述**:
当模板表达式过于复杂时，应该使用计算属性代替，提高代码可读性和可维护性。

**检查要点**:
- [ ] 表达式是否超过一行
- [ ] 表达式是否包含复杂逻辑
- [ ] 表达式是否重复使用
- [ ] 是否可以提取为 computed

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 使用 computed 属性 -->
    <p>{{ userDisplayName }}</p>
    <p>{{ priceWithTax }}</p>
    <p>{{ sortedAndFilteredList }}</p>

    <div :class="containerClass">
      内容
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      user: {
        firstName: '张',
        lastName: '三',
        vip: true
      },
      price: 100,
      taxRate: 0.13,
      list: [
        { id: 1, name: 'A', active: true },
        { id: 2, name: 'C', active: false },
        { id: 3, name: 'B', active: true }
      ],
      isHighlighted: true,
      isDisabled: false
    }
  },
  computed: {
    // ✅ 复杂逻辑提取为 computed
    userDisplayName() {
      const name = `${this.user.firstName}${this.user.lastName}`
      return this.user.vip ? `${name} (VIP)` : name
    },

    priceWithTax() {
      return (this.price * (1 + this.taxRate)).toFixed(2)
    },

    sortedAndFilteredList() {
      return this.list
        .filter(item => item.active)
        .sort((a, b) => a.name.localeCompare(b.name))
    },

    containerClass() {
      return {
        'container': true,
        'container-highlighted': this.isHighlighted,
        'container-disabled': this.isDisabled
      }
    }
  }
}
</script>
```

**反例**:
```vue
<template>
  <div>
    <!-- ❌ 复杂表达式直接写在模板中 -->
    <p>{{ user.firstName + user.lastName + (user.vip ? ' (VIP)' : '') }}</p>

    <p>{{ (price * (1 + taxRate)).toFixed(2) }}</p>

    <p v-for="item in list.filter(item => item.active).sort((a, b) => a.name.localeCompare(b.name))" :key="item.id">
      {{ item.name }}
    </p>

    <div :class="{ 'container': true, 'container-highlighted': isHighlighted, 'container-disabled': isDisabled }">
      内容
    </div>
  </div>
</template>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 严重影响模板可读性
- 逻辑难以维护
- 无法复用逻辑
- 不利于单元测试

**修复建议**:
1. 将复杂表达式提取为 computed 属性
2. computed 属性命名应该语义清晰
3. 一个 computed 只做一件事
4. 利用 computed 的缓存机制提升性能

---

### 🟢 VUE-TPL-009: 模板中避免使用 this

**规则描述**:
在 Vue 模板中，不需要使用 `this` 关键字来访问 data、computed、methods，Vue 会自动绑定上下文。

**检查要点**:
- [ ] 模板中是否使用了 this
- [ ] 是否可以直接使用属性名
- [ ] 是否理解 Vue 的自动绑定机制

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 直接使用属性名 -->
    <p>{{ userName }}</p>
    <p>{{ fullName }}</p>

    <button @click="handleClick">
      {{ buttonText }}
    </button>

    <input :value="inputValue" @input="handleInput" />
  </div>
</template>

<script>
export default {
  data() {
    return {
      userName: '张三',
      inputValue: '',
      buttonText: '点击'
    }
  },
  computed: {
    fullName() {
      // ✅ script 中使用 this
      return `${this.firstName} ${this.lastName}`
    }
  },
  methods: {
    handleClick() {
      // ✅ script 中使用 this
      console.log(this.userName)
    },

    handleInput(event) {
      this.inputValue = event.target.value
    }
  }
}
</script>
```

**反例**:
```vue
<template>
  <div>
    <!-- ❌ 模板中使用 this -->
    <p>{{ this.userName }}</p>
    <p>{{ this.fullName }}</p>

    <button @click="this.handleClick">
      {{ this.buttonText }}
    </button>

    <input :value="this.inputValue" />
  </div>
</template>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 影响代码简洁性
- 不符合 Vue 最佳实践
- 可能引起新手混淆

**修复建议**:
1. 模板中直接使用属性名，不加 this
2. script 中使用 this 访问实例属性
3. 理解 Vue 的自动上下文绑定

---

### 🟢 VUE-TPL-010: 合理使用 v-once 优化性能

**规则描述**:
对于只需要渲染一次、后续不会变化的内容，可以使用 `v-once` 指令优化性能，避免不必要的重新渲染。

**检查要点**:
- [ ] 是否有静态内容
- [ ] 内容是否不会变化
- [ ] 是否适合使用 v-once
- [ ] 是否过度使用 v-once

**正例**:
```vue
<template>
  <div>
    <!-- ✅ 静态内容使用 v-once -->
    <header v-once>
      <h1>{{ appTitle }}</h1>
      <p>{{ appDescription }}</p>
    </header>

    <!-- ✅ 初始化后不会变化的内容 -->
    <div class="user-info" v-once>
      <p>用户ID: {{ userId }}</p>
      <p>注册时间: {{ registerTime }}</p>
    </div>

    <!-- ✅ 静态的大型列表 -->
    <ul v-once>
      <li v-for="item in staticList" :key="item.id">
        {{ item.name }}
      </li>
    </ul>

    <!-- ✅ 需要更新的内容不使用 v-once -->
    <div>
      <p>当前时间: {{ currentTime }}</p>
      <p>在线用户: {{ onlineCount }}</p>
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      // 初始化后不变的数据
      appTitle: '我的应用',
      appDescription: '这是一个很棒的应用',
      userId: 12345,
      registerTime: '2023-01-01',
      staticList: [
        { id: 1, name: '选项1' },
        { id: 2, name: '选项2' }
      ],

      // 会变化的数据
      currentTime: new Date(),
      onlineCount: 100
    }
  }
}
</script>
```

**反例**:
```vue
<template>
  <div>
    <!-- ❌ 动态内容使用 v-once，数据变化后不会更新 -->
    <p v-once>当前时间: {{ currentTime }}</p>

    <div v-once>
      <p>在线用户: {{ onlineCount }}</p>
    </div>

    <!-- ❌ 过度使用 v-once，影响功能 -->
    <button v-once @click="count++">
      点击次数: {{ count }}
    </button>
  </div>
</template>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 轻微影响性能（正确使用可提升性能）
- 错误使用会导致数据不更新
- 过度使用增加维护成本

**修复建议**:
1. 只对真正静态的内容使用 v-once
2. 初始化后不变的数据可以使用 v-once
3. 动态数据不要使用 v-once
4. 大型静态列表可以使用 v-once 优化性能
5. 不要过度使用，优先保证功能正确

---

## 参考资料

- Vue 官方风格指南: https://cn.vuejs.org/v2/style-guide/
- Vue 3 模板语法: https://cn.vuejs.org/guide/essentials/template-syntax.html
- 公司内部 Vue 开发规范: https://kb.example.com/page/2747146127
