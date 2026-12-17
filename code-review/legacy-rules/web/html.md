# HTML 规范

本文档定义 HTML 开发规范，包括语义化标签、结构规范、无障碍等。

**规则数量**: 8 条
**严重级别分布**: 🔴 Critical 1 条, 🟡 Suggestion 5 条, 🟢 Nice to Have 2 条

**基于**: 公司内部 HTML+JS+CSS 开发规范

---

## 目录

1. [WEB-HTML-001: 使用语义化标签](#web-html-001-使用语义化标签)
2. [WEB-HTML-002: 分块注释](#web-html-002-分块注释)
3. [WEB-HTML-003: 属性使用双引号](#web-html-003-属性使用双引号)
4. [WEB-HTML-004: 标签必须闭合](#web-html-004-标签必须闭合)
5. [WEB-HTML-005: 图片必须添加 alt 属性](#web-html-005-图片必须添加-alt-属性)
6. [WEB-HTML-006: 表单元素必须关联 label](#web-html-006-表单元素必须关联-label)
7. [WEB-HTML-007: 避免使用内联样式](#web-html-007-避免使用内联样式)
8. [WEB-HTML-008: DOCTYPE 和 meta 声明](#web-html-008-doctype-和-meta-声明)

---

## 规则详情

### 🟡 WEB-HTML-001: 使用语义化标签

**规则描述**:
优先使用 HTML5 语义化标签（`<header>`、`<nav>`、`<main>`、`<article>`、`<section>`、`<aside>`、`<footer>`），而不是无意义的 `<div>`。

**检查要点**:
- [ ] 是否使用语义化标签
- [ ] 是否避免过度使用 `<div>`
- [ ] 标签是否符合其语义

**正例**:
```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <title>语义化 HTML 示例</title>
</head>
<body>
  <!-- ✅ 使用 header 标签 -->
  <header>
    <h1>网站标题</h1>
    <!-- ✅ 使用 nav 标签 -->
    <nav>
      <ul>
        <li><a href="/">首页</a></li>
        <li><a href="/about">关于</a></li>
        <li><a href="/contact">联系</a></li>
      </ul>
    </nav>
  </header>

  <!-- ✅ 使用 main 标签 -->
  <main>
    <!-- ✅ 使用 article 标签 -->
    <article>
      <h2>文章标题</h2>
      <!-- ✅ 使用 section 标签 -->
      <section>
        <h3>章节标题</h3>
        <p>章节内容...</p>
      </section>
    </article>

    <!-- ✅ 使用 aside 标签 -->
    <aside>
      <h3>相关文章</h3>
      <ul>
        <li><a href="/article1">文章1</a></li>
        <li><a href="/article2">文章2</a></li>
      </ul>
    </aside>
  </main>

  <!-- ✅ 使用 footer 标签 -->
  <footer>
    <p>&copy; 2024 公司名称</p>
  </footer>
</body>
</html>
```

**反例**:
```html
<body>
  <!-- ❌ 过度使用 div -->
  <div class="header">
    <div class="title">网站标题</div>
    <div class="nav">
      <div><a href="/">首页</a></div>
      <div><a href="/about">关于</a></div>
    </div>
  </div>

  <div class="main">
    <div class="article">
      <div class="title">文章标题</div>
      <div class="content">文章内容...</div>
    </div>
  </div>

  <div class="footer">
    <div>&copy; 2024 公司名称</div>
  </div>
</body>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- SEO 效果差
- 可访问性差
- 代码可读性差

**修复建议**:
1. 使用 HTML5 语义化标签

2. 标签语义对照表：
   - `<header>`: 页眉或区块头部
   - `<nav>`: 导航链接
   - `<main>`: 主要内容
   - `<article>`: 独立的内容单元
   - `<section>`: 文档中的章节
   - `<aside>`: 侧边栏或相关内容
   - `<footer>`: 页脚或区块底部

---

### 🟡 WEB-HTML-002: 分块注释

**规则描述**:
为 HTML 代码添加分块注释，提高代码可读性。

**检查要点**:
- [ ] 是否为主要区块添加注释
- [ ] 注释是否清晰明了
- [ ] 是否避免过度注释

**正例**:
```html
<body>
  <!-- S 头部区域 -->
  <header>
    <h1>网站标题</h1>
    <nav>
      <ul>
        <li><a href="/">首页</a></li>
        <li><a href="/about">关于</a></li>
      </ul>
    </nav>
  </header>
  <!-- E 头部区域 -->

  <!-- S 主内容区域 -->
  <main>
    <!-- S 文章列表 -->
    <section class="article-list">
      <article>
        <h2>文章标题1</h2>
        <p>文章内容...</p>
      </article>
    </section>
    <!-- E 文章列表 -->

    <!-- S 侧边栏 -->
    <aside class="sidebar">
      <h3>热门文章</h3>
      <ul>
        <li><a href="/hot1">热门1</a></li>
        <li><a href="/hot2">热门2</a></li>
      </ul>
    </aside>
    <!-- E 侧边栏 -->
  </main>
  <!-- E 主内容区域 -->

  <!-- S 底部区域 -->
  <footer>
    <p>&copy; 2024 公司名称</p>
  </footer>
  <!-- E 底部区域 -->
</body>
```

**注释规范**:
- `<!-- S 区块名称 -->`: 区块开始（Start）
- `<!-- E 区块名称 -->`: 区块结束（End）

**反例**:
```html
<body>
  <!-- ❌ 无注释 -->
  <header>
    <h1>网站标题</h1>
  </header>

  <main>
    <section>
      <article>
        <h2>文章标题</h2>
      </article>
    </section>
  </main>

  <footer>
    <p>&copy; 2024</p>
  </footer>
</body>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 代码可读性差
- 团队协作困难

**修复建议**:
1. 为主要区块添加 `<!-- S ... -->` 和 `<!-- E ... -->` 注释

2. 注释应该简洁明了

---

### 🟡 WEB-HTML-003: 属性使用双引号

**规则描述**:
HTML 属性值必须使用双引号（`"`），而不是单引号（`'`）。

**检查要点**:
- [ ] 属性值是否使用双引号
- [ ] 是否避免使用单引号

**正例**:
```html
<!-- ✅ 使用双引号 -->
<div class="container">
  <img src="image.jpg" alt="图片描述" />
  <a href="https://example.com" target="_blank">链接</a>
  <input type="text" placeholder="请输入内容" />
</div>
```

**反例**:
```html
<!-- ❌ 使用单引号 -->
<div class='container'>
  <img src='image.jpg' alt='图片描述' />
  <a href='https://example.com' target='_blank'>链接</a>
</div>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 代码风格不统一
- 可能导致解析错误

**修复建议**:
1. 统一使用双引号

2. 配置 ESLint 或 Prettier 自动检查

---

### 🔴 WEB-HTML-004: 标签必须闭合

**规则描述**:
所有 HTML 标签必须正确闭合，自闭合标签使用 `/>`。

**检查要点**:
- [ ] 标签是否正确闭合
- [ ] 自闭合标签是否使用 `/>`

**正例**:
```html
<!-- ✅ 标签正确闭合 -->
<div>
  <p>段落内容</p>
  <ul>
    <li>列表项1</li>
    <li>列表项2</li>
  </ul>
</div>

<!-- ✅ 自闭合标签 -->
<img src="image.jpg" alt="图片" />
<br />
<hr />
<input type="text" />
<meta charset="UTF-8" />
```

**反例**:
```html
<!-- ❌ 标签未闭合 -->
<div>
  <p>段落内容
  <ul>
    <li>列表项1
    <li>列表项2
  </ul>
</div>

<!-- ❌ 自闭合标签未使用 /> -->
<img src="image.jpg" alt="图片">
<br>
<input type="text">
```

**严重级别**: 🔴 Critical

**影响范围**:
- 页面渲染错误
- 浏览器兼容性问题
- 代码难以维护

**修复建议**:
1. 确保所有标签正确闭合

2. 自闭合标签使用 `/>`

3. 使用 HTML 验证工具检查

---

### 🟡 WEB-HTML-005: 图片必须添加 alt 属性

**规则描述**:
所有 `<img>` 标签必须添加 `alt` 属性，提供图片的文本描述。

**检查要点**:
- [ ] 图片是否添加 `alt` 属性
- [ ] `alt` 描述是否有意义
- [ ] 装饰性图片的 `alt` 是否为空

**正例**:
```html
<!-- ✅ 有意义的 alt 描述 -->
<img src="user-avatar.jpg" alt="用户头像" />
<img src="product.jpg" alt="iPhone 15 Pro 手机" />

<!-- ✅ 装饰性图片 alt 为空 -->
<img src="decoration.png" alt="" />

<!-- ✅ Logo 图片 -->
<img src="logo.svg" alt="公司 Logo" />
```

**反例**:
```html
<!-- ❌ 缺少 alt 属性 -->
<img src="user-avatar.jpg" />

<!-- ❌ alt 描述无意义 -->
<img src="product.jpg" alt="图片" />
<img src="photo.jpg" alt="image" />

<!-- ❌ 装饰性图片使用有意义的 alt -->
<img src="decoration.png" alt="装饰图片" />
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 可访问性差（屏幕阅读器无法读取）
- SEO 效果差
- 图片加载失败时无提示

**修复建议**:
1. 为所有图片添加 `alt` 属性

2. `alt` 描述应该简洁明了

3. 装饰性图片使用空 `alt`（`alt=""`）

---

### 🟡 WEB-HTML-006: 表单元素必须关联 label

**规则描述**:
所有表单元素（`<input>`、`<select>`、`<textarea>`）必须关联 `<label>`，提高可访问性。

**检查要点**:
- [ ] 表单元素是否关联 `label`
- [ ] `label` 是否使用 `for` 属性
- [ ] 是否使用隐式关联

**正例（显式关联）**:
```html
<!-- ✅ 使用 for 属性关联 -->
<label for="username">用户名：</label>
<input type="text" id="username" name="username" />

<label for="email">邮箱：</label>
<input type="email" id="email" name="email" />

<label for="gender">性别：</label>
<select id="gender" name="gender">
  <option value="male">男</option>
  <option value="female">女</option>
</select>
```

**正例（隐式关联）**:
```html
<!-- ✅ label 包裹 input -->
<label>
  用户名：
  <input type="text" name="username" />
</label>

<label>
  <input type="checkbox" name="agree" />
  我同意用户协议
</label>
```

**反例**:
```html
<!-- ❌ 未关联 label -->
<span>用户名：</span>
<input type="text" name="username" />

<!-- ❌ label 未使用 for 属性 -->
<label>用户名：</label>
<input type="text" id="username" name="username" />
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 可访问性差
- 用户体验差（点击 label 无法聚焦输入框）

**修复建议**:
1. 使用 `for` 属性关联 `label` 和表单元素

2. 或使用隐式关联（`label` 包裹表单元素）

---

### 🟢 WEB-HTML-007: 避免使用内联样式

**规则描述**:
避免在 HTML 中使用内联样式（`style` 属性），样式应该放在 CSS 文件中。

**检查要点**:
- [ ] 是否避免使用 `style` 属性
- [ ] 样式是否放在 CSS 文件中

**正例**:
```html
<!-- ✅ 使用 class，样式在 CSS 文件中 -->
<div class="container">
  <h1 class="title">标题</h1>
  <p class="description">描述内容</p>
</div>
```

```css
/* styles.css */
.container {
  padding: 20px;
  background-color: #f5f5f5;
}

.title {
  font-size: 24px;
  color: #333;
}

.description {
  font-size: 14px;
  color: #666;
}
```

**反例**:
```html
<!-- ❌ 使用内联样式 -->
<div style="padding: 20px; background-color: #f5f5f5;">
  <h1 style="font-size: 24px; color: #333;">标题</h1>
  <p style="font-size: 14px; color: #666;">描述内容</p>
</div>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 样式难以复用
- 代码可维护性差
- 无法利用 CSS 缓存

**修复建议**:
1. 将样式移到 CSS 文件中

2. 使用 `class` 或 `id` 应用样式

3. 特殊情况（如动态样式）可以使用内联样式

---

### 🟢 WEB-HTML-008: DOCTYPE 和 meta 声明

**规则描述**:
HTML 文档必须声明 DOCTYPE 和必要的 meta 标签。

**检查要点**:
- [ ] 是否声明 DOCTYPE
- [ ] 是否声明字符编码
- [ ] 是否声明视口设置（移动端）

**正例**:
```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <!-- ✅ 声明字符编码 -->
  <meta charset="UTF-8">

  <!-- ✅ 视口设置（移动端） -->
  <meta name="viewport" content="width=device-width, initial-scale=1.0">

  <!-- ✅ IE 兼容模式 -->
  <meta http-equiv="X-UA-Compatible" content="IE=edge">

  <!-- ✅ SEO 相关 -->
  <meta name="description" content="页面描述">
  <meta name="keywords" content="关键词1,关键词2">

  <title>页面标题</title>
</head>
<body>
  <!-- 页面内容 -->
</body>
</html>
```

**反例**:
```html
<!-- ❌ 缺少 DOCTYPE -->
<html>
<head>
  <!-- ❌ 缺少字符编码声明 -->
  <title>页面标题</title>
</head>
<body>
  <!-- 页面内容 -->
</body>
</html>
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 浏览器兼容性问题
- 字符编码错误
- 移动端显示异常

**修复建议**:
1. 添加 `<!DOCTYPE html>`

2. 添加字符编码声明 `<meta charset="UTF-8">`

3. 移动端添加视口设置

---

## 总结

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| WEB-HTML-001 | 使用语义化标签 | 🟡 Suggestion |
| WEB-HTML-002 | 分块注释 | 🟡 Suggestion |
| WEB-HTML-003 | 属性使用双引号 | 🟡 Suggestion |
| WEB-HTML-004 | 标签必须闭合 | 🔴 Critical |
| WEB-HTML-005 | 图片必须添加 alt 属性 | 🟡 Suggestion |
| WEB-HTML-006 | 表单元素必须关联 label | 🟡 Suggestion |
| WEB-HTML-007 | 避免使用内联样式 | 🟢 Nice to Have |
| WEB-HTML-008 | DOCTYPE 和 meta 声明 | 🟢 Nice to Have |

**严重级别统计**:
- 🔴 Critical: 1 条
- 🟡 Suggestion: 5 条
- 🟢 Nice to Have: 2 条

**参考文档**:
- HTML5 规范: https://html.spec.whatwg.org/
- 公司内部 HTML+JS+CSS 开发规范: https://kb.example.com/page/2747375987
