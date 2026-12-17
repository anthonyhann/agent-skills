# CSS 规范

本文档定义 CSS 开发规范，包括命名规范、选择器规范、BEM 规范等。

**规则数量**: 10 条
**严重级别分布**: 🔴 Critical 0 条, 🟡 Suggestion 8 条, 🟢 Nice to Have 2 条

**基于**: 公司内部 HTML+JS+CSS 开发规范

---

## 目录

1. [WEB-CSS-001: 类名使用小写字母和连字符](#web-css-001-类名使用小写字母和连字符)
2. [WEB-CSS-002: 避免使用 ID 选择器](#web-css-002-避免使用-id-选择器)
3. [WEB-CSS-003: 避免使用标签选择器](#web-css-003-避免使用标签选择器)
4. [WEB-CSS-004: 使用直接子选择器](#web-css-004-使用直接子选择器)
5. [WEB-CSS-005: 属性书写顺序](#web-css-005-属性书写顺序)
6. [WEB-CSS-006: 使用简写属性](#web-css-006-使用简写属性)
7. [WEB-CSS-007: 避免使用 !important](#web-css-007-避免使用-important)
8. [WEB-CSS-008: 颜色值使用小写](#web-css-008-颜色值使用小写)
9. [WEB-CSS-009: 零值不带单位](#web-css-009-零值不带单位)
10. [WEB-CSS-010: 使用 CSS 变量](#web-css-010-使用-css-变量)

---

## 规则详情

### 🟡 WEB-CSS-001: 类名使用小写字母和连字符

**规则描述**:
CSS 类名应该使用小写字母，多个单词使用连字符（`-`）连接，遵循 BEM 命名规范。

**检查要点**:
- [ ] 类名是否使用小写字母
- [ ] 多个单词是否使用连字符连接
- [ ] 是否避免使用驼峰命名

**正例**:
```css
/* ✅ 使用小写字母和连字符 */
.user-card {
  padding: 20px;
}

.user-card__title {
  font-size: 18px;
}

.user-card__description {
  color: #666;
}

.user-card--featured {
  border-color: #ff6b6b;
}

/* ✅ BEM 命名 */
.product-list {
  display: flex;
}

.product-list__item {
  flex: 1;
}

.product-list__item--active {
  background-color: #f5f5f5;
}
```

**反例**:
```css
/* ❌ 使用驼峰命名 */
.userCard {
  padding: 20px;
}

.userCardTitle {
  font-size: 18px;
}

/* ❌ 使用下划线连接 */
.user_card {
  padding: 20px;
}

.user_card_title {
  font-size: 18px;
}

/* ❌ 使用大写字母 */
.UserCard {
  padding: 20px;
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 代码风格不统一
- 团队协作困难

**修复建议**:
1. 使用小写字母和连字符

2. 遵循 BEM 命名规范：
   - Block: `.user-card`
   - Element: `.user-card__title`
   - Modifier: `.user-card--featured`

---

### 🟡 WEB-CSS-002: 避免使用 ID 选择器

**规则描述**:
避免使用 ID 选择器（`#id`），优先使用类选择器（`.class`）。

**检查要点**:
- [ ] 是否避免使用 ID 选择器
- [ ] 是否优先使用类选择器

**正例**:
```css
/* ✅ 使用类选择器 */
.header {
  background-color: #333;
  color: white;
}

.nav {
  display: flex;
}

.nav__item {
  margin-right: 20px;
}
```

**反例**:
```css
/* ❌ 使用 ID 选择器 */
#header {
  background-color: #333;
}

#nav {
  display: flex;
}

#nav-item {
  margin-right: 20px;
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 选择器优先级过高，难以覆盖
- 样式复用性差
- ID 应该用于 JavaScript

**修复建议**:
1. 将 ID 选择器改为类选择器

2. ID 仅用于 JavaScript 操作或锚点

---

### 🟡 WEB-CSS-003: 避免使用标签选择器

**规则描述**:
避免使用标签选择器（如 `div`、`span`），优先使用类选择器。

**检查要点**:
- [ ] 是否避免使用标签选择器
- [ ] 是否优先使用类选择器

**正例**:
```css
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
}
```

**反例**:
```css
/* ❌ 使用标签选择器 */
article {
  padding: 20px;
}

article h2 {
  font-size: 24px;
}

article p {
  line-height: 1.6;
}
```

**特殊情况（可以使用标签选择器）**:
```css
/* ✅ Reset 样式 */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

/* ✅ 通用样式 */
body {
  font-family: Arial, sans-serif;
}

/* ✅ Markdown 内容 */
.markdown-content h1,
.markdown-content h2,
.markdown-content h3 {
  margin-top: 1em;
}

.markdown-content p {
  line-height: 1.6;
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 选择器性能差
- 样式冲突风险高
- 难以维护

**修复建议**:
1. 使用类选择器代替标签选择器

2. 特殊情况（Reset、Markdown）可以使用标签选择器

---

### 🟡 WEB-CSS-004: 使用直接子选择器

**规则描述**:
优先使用直接子选择器（`>`），避免使用后代选择器（空格）。

**检查要点**:
- [ ] 是否优先使用直接子选择器
- [ ] 是否避免过度使用后代选择器

**正例**:
```css
/* ✅ 使用直接子选择器 */
.nav > .nav__item {
  margin-right: 20px;
}

.menu > .menu__item > .menu__link {
  color: #333;
}

/* ✅ 只影响直接子元素 */
.list > li {
  padding: 10px;
}
```

**反例**:
```css
/* ❌ 使用后代选择器 */
.nav .nav__item {
  margin-right: 20px;  /* 会影响所有后代 */
}

.menu .menu__item .menu__link {
  color: #333;  /* 选择器过长 */
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 后代选择器性能差
- 可能影响嵌套的相同类名

**修复建议**:
1. 使用 `>` 代替空格

2. 减少选择器层级

---

### 🟡 WEB-CSS-005: 属性书写顺序

**规则描述**:
CSS 属性应该按照固定的顺序书写，提高代码可读性。

**推荐顺序**:
1. **布局属性**: `display`, `position`, `float`, `clear`, `visibility`, `overflow`
2. **尺寸属性**: `width`, `height`, `margin`, `padding`, `border`
3. **文本属性**: `font`, `line-height`, `text-align`, `text-decoration`, `color`
4. **背景属性**: `background`, `background-color`, `background-image`
5. **其他属性**: `cursor`, `z-index`, `transform`, `transition`, `animation`

**检查要点**:
- [ ] 属性是否按顺序书写
- [ ] 是否使用一致的顺序

**正例**:
```css
.button {
  /* 1. 布局属性 */
  display: inline-block;
  position: relative;

  /* 2. 尺寸属性 */
  width: 120px;
  height: 40px;
  padding: 10px 20px;
  border: 1px solid #007bff;
  border-radius: 4px;

  /* 3. 文本属性 */
  font-size: 14px;
  line-height: 1.5;
  text-align: center;
  color: white;

  /* 4. 背景属性 */
  background-color: #007bff;

  /* 5. 其他属性 */
  cursor: pointer;
  transition: all 0.3s;
}

.button:hover {
  background-color: #0056b3;
  transform: translateY(-2px);
}
```

**反例**:
```css
.button {
  /* ❌ 属性顺序混乱 */
  color: white;
  width: 120px;
  background-color: #007bff;
  display: inline-block;
  font-size: 14px;
  border: 1px solid #007bff;
  cursor: pointer;
  padding: 10px 20px;
  transition: all 0.3s;
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 代码可读性差
- 难以查找属性

**修复建议**:
1. 按照推荐顺序书写属性

2. 使用 Stylelint 自动排序：
   ```javascript
   // .stylelintrc.js
   rules: {
     'order/properties-order': [
       'display',
       'position',
       'width',
       'height',
       // ...
     ]
   }
   ```

---

### 🟡 WEB-CSS-006: 使用简写属性

**规则描述**:
优先使用 CSS 简写属性，减少代码量。

**检查要点**:
- [ ] 是否使用简写属性
- [ ] 简写属性是否正确

**正例**:
```css
/* ✅ 使用简写属性 */
.box {
  /* margin 简写 */
  margin: 10px 20px 15px 20px;

  /* padding 简写 */
  padding: 10px 20px;

  /* border 简写 */
  border: 1px solid #ccc;

  /* font 简写 */
  font: 14px/1.5 Arial, sans-serif;

  /* background 简写 */
  background: #f5f5f5 url('bg.png') no-repeat center;
}
```

**反例**:
```css
/* ❌ 未使用简写属性 */
.box {
  margin-top: 10px;
  margin-right: 20px;
  margin-bottom: 15px;
  margin-left: 20px;

  padding-top: 10px;
  padding-right: 20px;
  padding-bottom: 10px;
  padding-left: 20px;

  border-width: 1px;
  border-style: solid;
  border-color: #ccc;

  font-size: 14px;
  line-height: 1.5;
  font-family: Arial, sans-serif;
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 代码冗长
- 可读性差

**修复建议**:
1. 使用简写属性

2. 常用简写：
   - `margin`: `top right bottom left`
   - `padding`: `top right bottom left`
   - `border`: `width style color`
   - `font`: `size/line-height family`
   - `background`: `color image repeat position`

---

### 🟡 WEB-CSS-007: 避免使用 !important

**规则描述**:
避免使用 `!important`，优先通过提高选择器优先级解决样式冲突。

**检查要点**:
- [ ] 是否避免使用 `!important`
- [ ] 是否通过选择器优先级解决冲突

**正例**:
```css
/* ✅ 通过提高选择器优先级 */
.button {
  background-color: #007bff;
}

.button.button--primary {
  background-color: #28a745;  /* 优先级更高 */
}

.header .button {
  background-color: #dc3545;  /* 优先级更高 */
}
```

**反例**:
```css
/* ❌ 使用 !important */
.button {
  background-color: #007bff !important;
}

.button--primary {
  background-color: #28a745 !important;
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 样式优先级混乱
- 难以调试和覆盖

**修复建议**:
1. 删除 `!important`

2. 使用更具体的选择器

3. 调整样式结构

---

### 🟢 WEB-CSS-008: 颜色值使用小写

**规则描述**:
颜色值使用小写字母，优先使用简写形式。

**检查要点**:
- [ ] 颜色值是否使用小写
- [ ] 是否使用简写形式

**正例**:
```css
/* ✅ 使用小写和简写 */
.box {
  color: #fff;  /* 简写 */
  background-color: #f5f5f5;
  border-color: #ccc;  /* 简写 */
}
```

**反例**:
```css
/* ❌ 使用大写 */
.box {
  color: #FFF;
  background-color: #F5F5F5;
}

/* ❌ 未使用简写 */
.box {
  color: #ffffff;  /* 应该简写为 #fff */
  border-color: #cccccc;  /* 应该简写为 #ccc */
}
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 代码风格不统一

**修复建议**:
1. 使用小写字母

2. 使用简写形式（如 `#fff` 代替 `#ffffff`）

---

### 🟢 WEB-CSS-009: 零值不带单位

**规则描述**:
数值为 0 时不需要带单位。

**检查要点**:
- [ ] 零值是否不带单位

**正例**:
```css
/* ✅ 零值不带单位 */
.box {
  margin: 0;
  padding: 0;
  border: 0;
  top: 0;
  left: 0;
}
```

**反例**:
```css
/* ❌ 零值带单位 */
.box {
  margin: 0px;
  padding: 0px;
  border: 0px;
  top: 0px;
}
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 代码冗余

**修复建议**:
1. 删除零值的单位

---

### 🟡 WEB-CSS-010: 使用 CSS 变量

**规则描述**:
使用 CSS 变量（Custom Properties）管理颜色、尺寸等常量，提高可维护性。

**检查要点**:
- [ ] 是否使用 CSS 变量
- [ ] 是否避免硬编码颜色值

**正例**:
```css
/* ✅ 定义 CSS 变量 */
:root {
  /* 颜色 */
  --color-primary: #007bff;
  --color-success: #28a745;
  --color-danger: #dc3545;
  --color-text: #333;
  --color-border: #e0e0e0;

  /* 尺寸 */
  --spacing-sm: 8px;
  --spacing-md: 16px;
  --spacing-lg: 24px;

  /* 字体 */
  --font-size-base: 14px;
  --font-size-lg: 18px;
}

/* ✅ 使用 CSS 变量 */
.button {
  padding: var(--spacing-md);
  font-size: var(--font-size-base);
  color: white;
  background-color: var(--color-primary);
  border: 1px solid var(--color-border);
}

.button--success {
  background-color: var(--color-success);
}
```

**反例**:
```css
/* ❌ 硬编码颜色值 */
.button {
  padding: 16px;
  font-size: 14px;
  color: white;
  background-color: #007bff;
  border: 1px solid #e0e0e0;
}

.button--success {
  background-color: #28a745;
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 样式不一致
- 主题切换困难
- 维护成本高

**修复建议**:
1. 在 `:root` 中定义 CSS 变量

2. 使用 `var()` 引用变量

3. 支持主题切换：
   ```css
   :root {
     --color-bg: white;
     --color-text: #333;
   }

   [data-theme="dark"] {
     --color-bg: #1a1a1a;
     --color-text: #f5f5f5;
   }

   body {
     background-color: var(--color-bg);
     color: var(--color-text);
   }
   ```

---

## 总结

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| WEB-CSS-001 | 类名使用小写字母和连字符 | 🟡 Suggestion |
| WEB-CSS-002 | 避免使用 ID 选择器 | 🟡 Suggestion |
| WEB-CSS-003 | 避免使用标签选择器 | 🟡 Suggestion |
| WEB-CSS-004 | 使用直接子选择器 | 🟡 Suggestion |
| WEB-CSS-005 | 属性书写顺序 | 🟡 Suggestion |
| WEB-CSS-006 | 使用简写属性 | 🟡 Suggestion |
| WEB-CSS-007 | 避免使用 !important | 🟡 Suggestion |
| WEB-CSS-008 | 颜色值使用小写 | 🟢 Nice to Have |
| WEB-CSS-009 | 零值不带单位 | 🟢 Nice to Have |
| WEB-CSS-010 | 使用 CSS 变量 | 🟡 Suggestion |

**严重级别统计**:
- 🔴 Critical: 0 条
- 🟡 Suggestion: 8 条
- 🟢 Nice to Have: 2 条

**参考文档**:
- CSS 规范: https://www.w3.org/Style/CSS/
- BEM 命名规范: http://getbem.com/
- 公司内部 HTML+JS+CSS 开发规范: https://kb.example.com/page/2747375987
