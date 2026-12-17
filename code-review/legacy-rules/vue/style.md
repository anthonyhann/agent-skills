# Vue 样式规范

本文档定义 Vue 组件 `<style>` 部分的开发规范，包括 scoped、CSS 命名、SCSS 组织、BEM 规范等。

**规则数量**: 8 条
**严重级别分布**: 🔴 Critical 0 条, 🟡 Suggestion 6 条, 🟢 Nice to Have 2 条

---

## 目录

1. [VUE-STYLE-001: 必须使用 scoped](#vue-style-001-必须使用-scoped)
2. [VUE-STYLE-002: CSS 类名使用 BEM 命名](#vue-style-002-css-类名使用-bem-命名)
3. [VUE-STYLE-003: 避免使用元素选择器](#vue-style-003-避免使用元素选择器)
4. [VUE-STYLE-004: SCSS 嵌套不超过 3 层](#vue-style-004-scss-嵌套不超过-3-层)
5. [VUE-STYLE-005: 使用变量管理颜色和尺寸](#vue-style-005-使用变量管理颜色和尺寸)
6. [VUE-STYLE-006: 避免使用 !important](#vue-style-006-避免使用-important)
7. [VUE-STYLE-007: 样式与逻辑分离](#vue-style-007-样式与逻辑分离)
8. [VUE-STYLE-008: 响应式设计规范](#vue-style-008-响应式设计规范)

---

## 规则详情

### 🟡 VUE-STYLE-001: 必须使用 scoped

**规则描述**:
组件的样式必须使用 `scoped` 属性，避免样式污染全局。只有在明确需要全局样式时才省略 `scoped`。

**检查要点**:
- [ ] `<style>` 标签是否使用 `scoped` 属性
- [ ] 全局样式是否放在单独的全局样式文件中
- [ ] 是否避免在组件中定义全局样式

**正例**:
```vue
<template>
  <div class="user-card">
    <h3 class="user-card__title">{{ user.name }}</h3>
    <p class="user-card__description">{{ user.bio }}</p>
  </div>
</template>

<style scoped>
/* ✅ 使用 scoped，样式只作用于当前组件 */
.user-card {
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  padding: 16px;
}

.user-card__title {
  font-size: 18px;
  font-weight: bold;
  margin-bottom: 8px;
}

.user-card__description {
  color: #666;
  font-size: 14px;
}
</style>
```

**使用 SCSS 的正例**:
```vue
<style scoped lang="scss">
/* ✅ scoped + SCSS */
.user-card {
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  padding: 16px;

  &__title {
    font-size: 18px;
    font-weight: bold;
    margin-bottom: 8px;
  }

  &__description {
    color: #666;
    font-size: 14px;
  }
}
</style>
```

**反例**:
```vue
<style>
/* ❌ 未使用 scoped，样式会污染全局 */
.user-card {
  border: 1px solid #e0e0e0;
}

/* ❌ 会影响所有 h3 元素 */
h3 {
  font-size: 18px;
}
</style>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 样式污染全局，影响其他组件
- 样式冲突难以调试
- 组件复用性差

**修复建议**:
1. 为所有组件添加 `scoped` 属性：
   ```vue
   <style scoped>
   /* 样式只作用于当前组件 */
   </style>
   ```

2. 全局样式放在 `src/styles/global.scss` 等全局文件中

3. 如需修改子组件样式，使用深度选择器：
   ```vue
   <style scoped>
   /* Vue 2 */
   .parent >>> .child {
     color: red;
   }

   /* Vue 3 */
   .parent :deep(.child) {
     color: red;
   }
   </style>
   ```

---

### 🟡 VUE-STYLE-002: CSS 类名使用 BEM 命名

**规则描述**:
CSS 类名应该使用 BEM（Block Element Modifier）命名规范，提高样式的可读性和可维护性。

**BEM 命名规则**:
- **Block（块）**: 独立的组件，如 `.user-card`
- **Element（元素）**: 块的组成部分，使用 `__` 连接，如 `.user-card__title`
- **Modifier（修饰符）**: 块或元素的变体，使用 `--` 连接，如 `.user-card--large`

**检查要点**:
- [ ] 类名是否使用 BEM 命名规范
- [ ] 是否避免使用驼峰命名（camelCase）
- [ ] 是否避免使用下划线单独连接（snake_case）

**正例**:
```vue
<template>
  <div class="product-card product-card--featured">
    <img class="product-card__image" :src="product.image" />
    <h3 class="product-card__title">{{ product.name }}</h3>
    <p class="product-card__price product-card__price--discount">
      ${{ product.price }}
    </p>
    <button class="product-card__button product-card__button--primary">
      Add to Cart
    </button>
  </div>
</template>

<style scoped lang="scss">
/* ✅ BEM 命名 */
.product-card {
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  padding: 16px;

  /* ✅ Modifier：特色商品卡片 */
  &--featured {
    border-color: #ff6b6b;
    background-color: #fff5f5;
  }

  /* ✅ Element：图片 */
  &__image {
    width: 100%;
    height: 200px;
    object-fit: cover;
    border-radius: 4px;
  }

  /* ✅ Element：标题 */
  &__title {
    font-size: 18px;
    font-weight: bold;
    margin: 12px 0 8px;
  }

  /* ✅ Element：价格 */
  &__price {
    color: #333;
    font-size: 16px;

    /* ✅ Modifier：折扣价格 */
    &--discount {
      color: #ff6b6b;
      font-weight: bold;
    }
  }

  /* ✅ Element：按钮 */
  &__button {
    width: 100%;
    padding: 10px;
    border: none;
    border-radius: 4px;
    cursor: pointer;

    /* ✅ Modifier：主要按钮 */
    &--primary {
      background-color: #4caf50;
      color: white;

      &:hover {
        background-color: #45a049;
      }
    }
  }
}
</style>
```

**反例**:
```vue
<template>
  <div class="productCard featured">
    <img class="image" :src="product.image" />
    <h3 class="title">{{ product.name }}</h3>
    <p class="price discount_price">${{ product.price }}</p>
    <button class="btn btn-primary">Add to Cart</button>
  </div>
</template>

<style scoped>
/* ❌ 使用驼峰命名 */
.productCard {
  border: 1px solid #e0e0e0;
}

/* ❌ 类名过于简单，容易冲突 */
.image {
  width: 100%;
}

.title {
  font-size: 18px;
}

/* ❌ 使用下划线连接 */
.discount_price {
  color: red;
}

/* ❌ 使用缩写 */
.btn {
  padding: 10px;
}
</style>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 样式可读性差
- 类名冲突风险高
- 团队协作困难

**修复建议**:
1. 使用 BEM 命名规范：
   - Block: `.user-card`
   - Element: `.user-card__title`
   - Modifier: `.user-card--large`

2. 使用 SCSS 的 `&` 简化 BEM 写法

3. 避免使用驼峰命名和下划线连接

---

### 🟡 VUE-STYLE-003: 避免使用元素选择器

**规则描述**:
在 scoped 样式中避免使用元素选择器（如 `div`、`span`），优先使用类选择器。

**检查要点**:
- [ ] 是否避免使用元素选择器
- [ ] 是否优先使用类选择器
- [ ] 是否避免使用后代选择器（如 `div p`）

**正例**:
```vue
<template>
  <div class="article">
    <h2 class="article__title">{{ title }}</h2>
    <p class="article__content">{{ content }}</p>
    <a class="article__link" :href="link">Read More</a>
  </div>
</template>

<style scoped>
/* ✅ 使用类选择器 */
.article {
  padding: 20px;
}

.article__title {
  font-size: 24px;
  margin-bottom: 10px;
}

.article__content {
  line-height: 1.6;
  color: #333;
}

.article__link {
  color: #007bff;
  text-decoration: none;

  &:hover {
    text-decoration: underline;
  }
}
</style>
```

**反例**:
```vue
<template>
  <div class="article">
    <h2>{{ title }}</h2>
    <p>{{ content }}</p>
    <a :href="link">Read More</a>
  </div>
</template>

<style scoped>
/* ❌ 使用元素选择器 */
.article {
  padding: 20px;
}

.article h2 {  /* ❌ 后代选择器 + 元素选择器 */
  font-size: 24px;
}

.article p {  /* ❌ 性能差，难以维护 */
  line-height: 1.6;
}

.article a {  /* ❌ 影响所有 a 标签 */
  color: #007bff;
}
</style>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 性能问题：元素选择器匹配速度慢
- 样式冲突：影响所有同类型元素
- 可维护性差

**修复建议**:
1. 为所有需要样式的元素添加类名

2. 使用类选择器代替元素选择器

3. 特殊情况（如 Markdown 内容）可以使用元素选择器：
   ```vue
   <style scoped>
   .markdown-content {
     /* ✅ 在特定容器内使用元素选择器 */
     h1, h2, h3 {
       margin-top: 1em;
     }

     p {
       line-height: 1.6;
     }
   }
   </style>
   ```

---

### 🟡 VUE-STYLE-004: SCSS 嵌套不超过 3 层

**规则描述**:
SCSS 嵌套层级不应超过 3 层，避免选择器过于复杂，影响性能和可维护性。

**检查要点**:
- [ ] SCSS 嵌套是否不超过 3 层
- [ ] 是否避免过度嵌套
- [ ] 复杂嵌套是否拆分为多个类

**正例**:
```vue
<style scoped lang="scss">
/* ✅ 嵌套不超过 3 层 */
.user-profile {
  padding: 20px;

  &__header {
    display: flex;
    align-items: center;

    .avatar {  /* 第 3 层 */
      width: 60px;
      height: 60px;
      border-radius: 50%;
    }
  }

  &__content {
    margin-top: 20px;

    .bio {  /* 第 3 层 */
      line-height: 1.6;
      color: #666;
    }
  }
}
</style>
```

**更好的做法（拆分类名）**:
```vue
<style scoped lang="scss">
/* ✅ 拆分为独立的类，避免深层嵌套 */
.user-profile {
  padding: 20px;
}

.user-profile__header {
  display: flex;
  align-items: center;
}

.user-profile__avatar {
  width: 60px;
  height: 60px;
  border-radius: 50%;
}

.user-profile__content {
  margin-top: 20px;
}

.user-profile__bio {
  line-height: 1.6;
  color: #666;
}
</style>
```

**反例**:
```vue
<style scoped lang="scss">
/* ❌ 嵌套超过 3 层 */
.user-profile {
  padding: 20px;

  &__header {
    display: flex;

    .avatar-container {  /* 第 3 层 */
      position: relative;

      .avatar {  /* 第 4 层 - 过深！ */
        width: 60px;
        height: 60px;

        &:hover {  /* 第 5 层 - 过深！ */
          opacity: 0.8;

          &::after {  /* 第 6 层 - 过深！ */
            content: 'Edit';
          }
        }
      }
    }
  }
}
</style>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 生成的 CSS 选择器过长，影响性能
- 代码可读性差
- 难以维护和修改

**修复建议**:
1. 限制 SCSS 嵌套不超过 3 层

2. 使用 BEM 命名拆分类名：
   ```scss
   .user-profile__avatar {
     width: 60px;
     height: 60px;

     &:hover {
       opacity: 0.8;
     }
   }
   ```

3. 使用 ESLint 插件检查嵌套深度：
   ```javascript
   // .stylelintrc.js
   rules: {
     'max-nesting-depth': 3
   }
   ```

---

### 🟡 VUE-STYLE-005: 使用变量管理颜色和尺寸

**规则描述**:
使用 CSS 变量或 SCSS 变量管理颜色、尺寸等常量，提高样式的可维护性和一致性。

**检查要点**:
- [ ] 是否使用变量管理颜色
- [ ] 是否使用变量管理尺寸
- [ ] 是否避免硬编码颜色值

**正例（使用 CSS 变量）**:
```vue
<template>
  <div class="theme-card">
    <h3 class="theme-card__title">{{ title }}</h3>
    <p class="theme-card__description">{{ description }}</p>
  </div>
</template>

<style scoped>
/* ✅ 使用 CSS 变量 */
.theme-card {
  border: 1px solid var(--color-border);
  background-color: var(--color-background);
  border-radius: var(--border-radius-base);
  padding: var(--spacing-md);
}

.theme-card__title {
  color: var(--color-text-primary);
  font-size: var(--font-size-lg);
  margin-bottom: var(--spacing-sm);
}

.theme-card__description {
  color: var(--color-text-secondary);
  font-size: var(--font-size-base);
  line-height: var(--line-height-base);
}
</style>
```

**正例（使用 SCSS 变量）**:
```vue
<style scoped lang="scss">
// ✅ 导入全局变量
@import '@/styles/variables.scss';

.theme-card {
  border: 1px solid $color-border;
  background-color: $color-background;
  border-radius: $border-radius-base;
  padding: $spacing-md;

  &__title {
    color: $color-text-primary;
    font-size: $font-size-lg;
    margin-bottom: $spacing-sm;
  }

  &__description {
    color: $color-text-secondary;
    font-size: $font-size-base;
    line-height: $line-height-base;
  }
}
</style>
```

**变量定义示例**:
```scss
// variables.scss
$color-primary: #007bff;
$color-success: #28a745;
$color-danger: #dc3545;
$color-warning: #ffc107;

$color-text-primary: #333;
$color-text-secondary: #666;
$color-border: #e0e0e0;
$color-background: #ffffff;

$font-size-sm: 12px;
$font-size-base: 14px;
$font-size-lg: 18px;
$font-size-xl: 24px;

$spacing-xs: 4px;
$spacing-sm: 8px;
$spacing-md: 16px;
$spacing-lg: 24px;
$spacing-xl: 32px;

$border-radius-base: 4px;
$border-radius-lg: 8px;

$line-height-base: 1.6;
```

**反例**:
```vue
<style scoped>
/* ❌ 硬编码颜色和尺寸 */
.theme-card {
  border: 1px solid #e0e0e0;  /* ❌ 硬编码颜色 */
  background-color: #ffffff;  /* ❌ 硬编码颜色 */
  border-radius: 4px;  /* ❌ 硬编码尺寸 */
  padding: 16px;  /* ❌ 硬编码尺寸 */
}

.theme-card__title {
  color: #333;  /* ❌ 硬编码颜色 */
  font-size: 18px;  /* ❌ 硬编码尺寸 */
  margin-bottom: 8px;  /* ❌ 硬编码尺寸 */
}

.theme-card__description {
  color: #666;  /* ❌ 硬编码颜色 */
  font-size: 14px;  /* ❌ 硬编码尺寸 */
  line-height: 1.6;  /* ❌ 硬编码数值 */
}
</style>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 样式不一致
- 主题切换困难
- 维护成本高

**修复建议**:
1. 创建全局变量文件 `src/styles/variables.scss`

2. 使用 CSS 变量支持动态主题切换

3. 使用 SCSS 变量简化开发

---

### 🟢 VUE-STYLE-006: 避免使用 !important

**规则描述**:
避免使用 `!important`，优先通过提高选择器优先级或调整样式结构解决样式冲突。

**检查要点**:
- [ ] 是否避免使用 `!important`
- [ ] 是否通过选择器优先级解决冲突
- [ ] 是否调整样式结构

**正例**:
```vue
<style scoped>
/* ✅ 通过提高选择器优先级 */
.button {
  background-color: #007bff;
  color: white;
}

.button.button--primary {
  background-color: #28a745;  /* 优先级更高 */
}

/* ✅ 使用深度选择器覆盖子组件样式 */
.parent :deep(.child-component) {
  color: red;
}
</style>
```

**反例**:
```vue
<style scoped>
/* ❌ 使用 !important */
.button {
  background-color: #007bff !important;
  color: white !important;
}

/* ❌ !important 导致样式难以覆盖 */
.button--primary {
  background-color: #28a745 !important;
}
</style>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 样式优先级混乱
- 难以调试和覆盖
- 维护成本高

**修复建议**:
1. 删除 `!important`，使用更具体的选择器

2. 调整样式结构，避免样式冲突

3. 使用深度选择器覆盖子组件样式

---

### 🟡 VUE-STYLE-007: 样式与逻辑分离

**规则描述**:
样式应该通过 CSS 类控制，避免在 JavaScript 中直接操作 DOM 样式。

**检查要点**:
- [ ] 是否避免在 JavaScript 中使用 `style` 属性
- [ ] 是否使用 CSS 类控制样式
- [ ] 动态样式是否使用 `:class` 或 `:style`

**正例**:
```vue
<template>
  <div
    class="status-badge"
    :class="{
      'status-badge--active': isActive,
      'status-badge--error': hasError
    }"
  >
    {{ statusText }}
  </div>
</template>

<script>
export default {
  data() {
    return {
      isActive: true,
      hasError: false
    }
  },

  computed: {
    statusText() {
      if (this.hasError) return 'Error'
      if (this.isActive) return 'Active'
      return 'Inactive'
    }
  }
}
</script>

<style scoped>
.status-badge {
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 12px;
  background-color: #e0e0e0;
  color: #666;
}

.status-badge--active {
  background-color: #28a745;
  color: white;
}

.status-badge--error {
  background-color: #dc3545;
  color: white;
}
</style>
```

**使用 `:style` 的正例**:
```vue
<template>
  <div
    class="progress-bar"
    :style="{ width: progress + '%' }"
  ></div>
</template>

<script>
export default {
  data() {
    return {
      progress: 50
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
    updateStatus() {
      // ❌ 直接操作 DOM 样式
      const element = this.$refs.statusBadge
      element.style.backgroundColor = '#28a745'
      element.style.color = 'white'
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 违反 Vue 的设计理念
- 样式难以维护
- 代码可读性差

**修复建议**:
1. 使用 `:class` 动态绑定 CSS 类

2. 使用 `:style` 绑定动态样式（如宽度、位置）

3. 避免在 JavaScript 中直接操作 DOM 样式

---

### 🟢 VUE-STYLE-008: 响应式设计规范

**规则描述**:
使用媒体查询实现响应式设计，优先使用移动优先（Mobile First）策略。

**检查要点**:
- [ ] 是否使用媒体查询
- [ ] 是否使用移动优先策略
- [ ] 断点是否统一管理

**正例（移动优先）**:
```vue
<style scoped lang="scss">
/* ✅ 移动优先：先定义移动端样式 */
.responsive-card {
  padding: 12px;
  font-size: 14px;

  /* 平板及以上 */
  @media (min-width: 768px) {
    padding: 16px;
    font-size: 16px;
  }

  /* 桌面端 */
  @media (min-width: 1024px) {
    padding: 20px;
    font-size: 18px;
  }
}
</style>
```

**使用 SCSS 变量管理断点**:
```vue
<style scoped lang="scss">
// ✅ 导入断点变量
@import '@/styles/breakpoints.scss';

.responsive-card {
  padding: 12px;

  @media (min-width: $breakpoint-md) {
    padding: 16px;
  }

  @media (min-width: $breakpoint-lg) {
    padding: 20px;
  }
}
</style>
```

**断点变量定义**:
```scss
// breakpoints.scss
$breakpoint-sm: 576px;  // 手机横屏
$breakpoint-md: 768px;  // 平板
$breakpoint-lg: 1024px; // 桌面
$breakpoint-xl: 1280px; // 大屏
```

**反例**:
```vue
<style scoped>
/* ❌ 桌面优先，需要覆盖更多样式 */
.responsive-card {
  padding: 20px;
  font-size: 18px;

  @media (max-width: 1024px) {
    padding: 16px;
    font-size: 16px;
  }

  @media (max-width: 768px) {
    padding: 12px;
    font-size: 14px;
  }
}

/* ❌ 硬编码断点 */
@media (max-width: 800px) {
  /* 断点不统一 */
}
</style>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 移动端体验差
- 样式维护困难
- 断点不一致

**修复建议**:
1. 使用移动优先策略（`min-width`）

2. 统一管理断点变量

3. 使用 `rem` 或 `em` 单位提高可访问性

---

## 总结

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| VUE-STYLE-001 | 必须使用 scoped | 🟡 Suggestion |
| VUE-STYLE-002 | CSS 类名使用 BEM 命名 | 🟡 Suggestion |
| VUE-STYLE-003 | 避免使用元素选择器 | 🟡 Suggestion |
| VUE-STYLE-004 | SCSS 嵌套不超过 3 层 | 🟡 Suggestion |
| VUE-STYLE-005 | 使用变量管理颜色和尺寸 | 🟡 Suggestion |
| VUE-STYLE-006 | 避免使用 !important | 🟢 Nice to Have |
| VUE-STYLE-007 | 样式与逻辑分离 | 🟡 Suggestion |
| VUE-STYLE-008 | 响应式设计规范 | 🟢 Nice to Have |

**严重级别统计**:
- 🔴 Critical: 0 条
- 🟡 Suggestion: 6 条
- 🟢 Nice to Have: 2 条

**参考文档**:
- Vue 官方风格指南: https://cn.vuejs.org/v2/style-guide/
- 公司内部 Vue 开发规范: https://kb.example.com/page/2747146127
- BEM 命名规范: http://getbem.com/
