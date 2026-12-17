# Web 命名规范

本文档定义 Web 开发中的命名规范，包括项目命名、目录命名、文件命名、变量命名等。

**规则数量**: 10 条
**严重级别分布**: 🔴 Critical 0 条, 🟡 Suggestion 8 条, 🟢 Nice to Have 2 条

**基于**: 公司内部 HTML+JS+CSS 开发规范

---

## 目录

1. [WEB-NAME-001: 项目命名规范](#web-name-001-项目命名规范)
2. [WEB-NAME-002: 目录命名规范](#web-name-002-目录命名规范)
3. [WEB-NAME-003: HTML 文件命名](#web-name-003-html-文件命名)
4. [WEB-NAME-004: CSS 文件命名](#web-name-004-css-文件命名)
5. [WEB-NAME-005: JavaScript 文件命名](#web-name-005-javascript-文件命名)
6. [WEB-NAME-006: 图片文件命名](#web-name-006-图片文件命名)
7. [WEB-NAME-007: 变量命名规范](#web-name-007-变量命名规范)
8. [WEB-NAME-008: 函数命名规范](#web-name-008-函数命名规范)
9. [WEB-NAME-009: 常量命名规范](#web-name-009-常量命名规范)
10. [WEB-NAME-010: 布尔值命名规范](#web-name-010-布尔值命名规范)

---

## 规则详情

### 🟡 WEB-NAME-001: 项目命名规范

**规则描述**:
项目名称应该使用小写字母，多个单词使用连字符（`-`）连接。

**检查要点**:
- [ ] 项目名称是否使用小写字母
- [ ] 多个单词是否使用连字符连接
- [ ] 是否避免使用驼峰命名

**正例**:
```
✅ my-project
✅ user-management-system
✅ e-commerce-platform
✅ blog-website
```

**反例**:
```
❌ MyProject
❌ userManagementSystem
❌ user_management_system
❌ BLOG_WEBSITE
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 项目识别困难
- 团队协作不统一

**修复建议**:
1. 使用小写字母和连字符

2. 项目名称应该简洁明了

---

### 🟡 WEB-NAME-002: 目录命名规范

**规则描述**:
目录名称应该使用小写字母，多个单词使用连字符（`-`）连接。

**检查要点**:
- [ ] 目录名称是否使用小写字母
- [ ] 多个单词是否使用连字符连接

**正例**:
```
project/
├── src/
│   ├── components/
│   ├── views/
│   ├── utils/
│   ├── assets/
│   │   ├── images/
│   │   ├── styles/
│   │   └── fonts/
│   └── api/
├── public/
├── tests/
└── docs/
```

**反例**:
```
project/
├── SRC/                 ❌ 使用大写
├── Components/          ❌ 使用大写开头
├── user_views/          ❌ 使用下划线
└── ApiService/          ❌ 使用驼峰命名
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 目录结构混乱
- 跨平台兼容性问题

**修复建议**:
1. 使用小写字母和连字符

2. 常用目录命名：
   - `src`: 源代码
   - `components`: 组件
   - `views`: 页面
   - `utils`: 工具函数
   - `assets`: 静态资源
   - `public`: 公共文件
   - `tests`: 测试文件
   - `docs`: 文档

---

### 🟡 WEB-NAME-003: HTML 文件命名

**规则描述**:
HTML 文件名应该使用小写字母，多个单词使用连字符（`-`）连接。

**检查要点**:
- [ ] HTML 文件名是否使用小写字母
- [ ] 多个单词是否使用连字符连接

**正例**:
```
✅ index.html
✅ user-profile.html
✅ product-list.html
✅ about-us.html
```

**反例**:
```
❌ Index.html
❌ userProfile.html
❌ ProductList.html
❌ about_us.html
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 文件识别困难
- URL 不友好

**修复建议**:
1. 使用小写字母和连字符

2. 文件名应该简洁明了

---

### 🟡 WEB-NAME-004: CSS 文件命名

**规则描述**:
CSS 文件名应该使用小写字母，多个单词使用连字符（`-`）连接。

**检查要点**:
- [ ] CSS 文件名是否使用小写字母
- [ ] 多个单词是否使用连字符连接

**正例**:
```
✅ style.css
✅ main.css
✅ user-profile.css
✅ product-list.css
✅ reset.css
✅ variables.css
```

**反例**:
```
❌ Style.css
❌ userProfile.css
❌ ProductList.css
❌ reset_style.css
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 文件识别困难
- 引入路径混乱

**修复建议**:
1. 使用小写字母和连字符

2. 常用 CSS 文件命名：
   - `style.css`: 主样式文件
   - `reset.css`: 重置样式
   - `variables.css`: CSS 变量
   - `utilities.css`: 工具类
   - `[component-name].css`: 组件样式

---

### 🟡 WEB-NAME-005: JavaScript 文件命名

**规则描述**:
JavaScript 文件名应该使用小写字母，多个单词使用连字符（`-`）连接。

**检查要点**:
- [ ] JavaScript 文件名是否使用小写字母
- [ ] 多个单词是否使用连字符连接

**正例**:
```
✅ index.js
✅ main.js
✅ user-service.js
✅ api-client.js
✅ utils.js
✅ constants.js
```

**反例**:
```
❌ Index.js
❌ userService.js
❌ ApiClient.js
❌ user_service.js
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 文件识别困难
- 引入路径混乱

**修复建议**:
1. 使用小写字母和连字符

2. 常用 JavaScript 文件命名：
   - `index.js`: 入口文件
   - `main.js`: 主文件
   - `utils.js`: 工具函数
   - `constants.js`: 常量
   - `config.js`: 配置
   - `[feature-name].js`: 功能模块

---

### 🟡 WEB-NAME-006: 图片文件命名

**规则描述**:
图片文件名应该使用小写字母，多个单词使用连字符（`-`）连接，包含有意义的描述。

**检查要点**:
- [ ] 图片文件名是否使用小写字母
- [ ] 多个单词是否使用连字符连接
- [ ] 文件名是否包含有意义的描述

**正例**:
```
✅ logo.png
✅ user-avatar.jpg
✅ product-thumbnail.jpg
✅ banner-home.jpg
✅ icon-search.svg
✅ bg-header.png
```

**反例**:
```
❌ Logo.png
❌ userAvatar.jpg
❌ ProductThumbnail.jpg
❌ img1.jpg           ❌ 无意义命名
❌ pic_001.jpg        ❌ 使用下划线
❌ 图片.png           ❌ 使用中文
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 图片识别困难
- 难以维护

**修复建议**:
1. 使用小写字母和连字符

2. 文件名应该包含有意义的描述

3. 常用图片命名前缀：
   - `logo-`: Logo 图片
   - `icon-`: 图标
   - `bg-`: 背景图
   - `banner-`: Banner 图
   - `avatar-`: 头像
   - `thumbnail-`: 缩略图

---

### 🟡 WEB-NAME-007: 变量命名规范

**规则描述**:
变量名应该使用 lowerCamelCase（小驼峰）命名，名称应该清晰表达其用途。

**检查要点**:
- [ ] 变量名是否使用 lowerCamelCase
- [ ] 变量名是否清晰表达用途
- [ ] 是否避免使用缩写

**正例**:
```javascript
// ✅ 使用 lowerCamelCase
let userName = 'John'
let userAge = 25
let isLoggedIn = false
let totalPrice = 100.50

// ✅ 数组使用复数形式
let users = []
let products = []
let items = []

// ✅ 对象使用名词
let userInfo = {
  name: 'John',
  email: 'john@example.com'
}

let productDetail = {
  id: 1,
  name: 'Product 1'
}
```

**反例**:
```javascript
// ❌ 使用下划线
let user_name = 'John'
let user_age = 25

// ❌ 使用 PascalCase
let UserName = 'John'
let UserAge = 25

// ❌ 使用缩写
let un = 'John'
let ua = 25

// ❌ 无意义命名
let a = 'John'
let b = 25
let temp = []
let data = {}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 代码可读性差
- 难以理解变量用途

**修复建议**:
1. 使用 lowerCamelCase 命名

2. 使用完整的单词，避免缩写

3. 变量名应该清晰表达用途

---

### 🟡 WEB-NAME-008: 函数命名规范

**规则描述**:
函数名应该使用 lowerCamelCase（小驼峰）命名，使用动词开头，清晰表达其功能。

**检查要点**:
- [ ] 函数名是否使用 lowerCamelCase
- [ ] 函数名是否使用动词开头
- [ ] 函数名是否清晰表达功能

**正例**:
```javascript
// ✅ 使用动词开头
function fetchUserData() {
  // 获取用户数据
}

function updateProfile() {
  // 更新个人资料
}

function deleteItem(id) {
  // 删除项目
}

function validateForm() {
  // 验证表单
}

// ✅ 事件处理函数使用 handle 前缀
function handleClick() {
  // 处理点击事件
}

function handleSubmit() {
  // 处理表单提交
}

// ✅ 布尔值判断函数使用 is/has/can 前缀
function isValid() {
  return true
}

function hasPermission() {
  return true
}

function canEdit() {
  return true
}
```

**反例**:
```javascript
// ❌ 使用名词
function user() {
  // 应该是 fetchUser 或 getUser
}

// ❌ 使用缩写
function upd() {
  // 应该是 update
}

// ❌ 函数名不清晰
function do() {
  // 应该明确说明做什么
}

// ❌ 事件处理函数命名不规范
function click() {
  // 应该是 handleClick
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 代码可读性差
- 难以理解函数功能

**修复建议**:
1. 使用 lowerCamelCase 命名

2. 使用动词开头：
   - `fetch`/`get`: 获取数据
   - `update`/`set`: 更新数据
   - `delete`/`remove`: 删除数据
   - `create`/`add`: 创建数据
   - `validate`: 验证
   - `handle`: 处理事件

3. 布尔值判断函数使用 `is`/`has`/`can` 前缀

---

### 🟡 WEB-NAME-009: 常量命名规范

**规则描述**:
常量名应该使用全大写字母，多个单词使用下划线（`_`）连接。

**检查要点**:
- [ ] 常量名是否使用全大写字母
- [ ] 多个单词是否使用下划线连接

**正例**:
```javascript
// ✅ 使用全大写字母和下划线
const API_BASE_URL = 'https://api.example.com'
const MAX_RETRY_COUNT = 3
const DEFAULT_TIMEOUT = 5000
const USER_ROLE_ADMIN = 'admin'
const USER_ROLE_USER = 'user'

// ✅ 枚举对象
const USER_STATUS = {
  ACTIVE: 'active',
  INACTIVE: 'inactive',
  PENDING: 'pending'
}

const HTTP_STATUS = {
  OK: 200,
  NOT_FOUND: 404,
  SERVER_ERROR: 500
}
```

**反例**:
```javascript
// ❌ 使用 lowerCamelCase
const apiBaseUrl = 'https://api.example.com'
const maxRetryCount = 3

// ❌ 使用 PascalCase
const ApiBaseUrl = 'https://api.example.com'
const MaxRetryCount = 3

// ❌ 使用连字符
const api-base-url = 'https://api.example.com'
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 常量识别困难
- 代码风格不统一

**修复建议**:
1. 使用全大写字母和下划线

2. 常量应该在文件顶部定义

---

### 🟢 WEB-NAME-010: 布尔值命名规范

**规则描述**:
布尔值变量名应该使用 `is`、`has`、`can`、`should` 等前缀，清晰表达其含义。

**检查要点**:
- [ ] 布尔值变量名是否使用前缀
- [ ] 变量名是否清晰表达含义

**正例**:
```javascript
// ✅ 使用 is 前缀
let isLoggedIn = true
let isValid = false
let isActive = true
let isLoading = false

// ✅ 使用 has 前缀
let hasPermission = true
let hasError = false
let hasData = true

// ✅ 使用 can 前缀
let canEdit = true
let canDelete = false
let canSubmit = true

// ✅ 使用 should 前缀
let shouldUpdate = true
let shouldRender = false
```

**反例**:
```javascript
// ❌ 不使用前缀
let loggedIn = true
let valid = false
let active = true

// ❌ 使用名词
let user = true
let data = false

// ❌ 无意义命名
let flag = true
let status = false
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 代码可读性差
- 难以理解变量含义

**修复建议**:
1. 使用 `is`/`has`/`can`/`should` 前缀

2. 变量名应该清晰表达含义

---

## 总结

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| WEB-NAME-001 | 项目命名规范 | 🟡 Suggestion |
| WEB-NAME-002 | 目录命名规范 | 🟡 Suggestion |
| WEB-NAME-003 | HTML 文件命名 | 🟡 Suggestion |
| WEB-NAME-004 | CSS 文件命名 | 🟡 Suggestion |
| WEB-NAME-005 | JavaScript 文件命名 | 🟡 Suggestion |
| WEB-NAME-006 | 图片文件命名 | 🟡 Suggestion |
| WEB-NAME-007 | 变量命名规范 | 🟡 Suggestion |
| WEB-NAME-008 | 函数命名规范 | 🟡 Suggestion |
| WEB-NAME-009 | 常量命名规范 | 🟡 Suggestion |
| WEB-NAME-010 | 布尔值命名规范 | 🟢 Nice to Have |

**严重级别统计**:
- 🔴 Critical: 0 条
- 🟡 Suggestion: 8 条
- 🟢 Nice to Have: 2 条

**命名规范总结**:
- **项目/目录/文件**: 小写字母 + 连字符（`my-project`, `user-profile.html`）
- **变量/函数**: lowerCamelCase（`userName`, `fetchUserData`）
- **常量**: 全大写 + 下划线（`API_BASE_URL`, `MAX_RETRY_COUNT`）
- **布尔值**: `is`/`has`/`can` 前缀（`isLoggedIn`, `hasPermission`）

**参考文档**:
- 公司内部 HTML+JS+CSS 开发规范: https://kb.example.com/page/2747375987
