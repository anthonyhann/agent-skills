# JavaScript 规范

> 基于公司 HTML+JS+CSS 开发规范和 ESLint 推荐规则

本文件定义 JavaScript 开发的核心规范，包括命名规范、ES6+ 语法使用、代码风格、最佳实践等规则。

---

## 规则索引

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| WEB-JS-001 | 变量命名使用 lowerCamelCase | 🟡 |
| WEB-JS-002 | 方法名必须是动词或动词+名词 | 🟡 |
| WEB-JS-003 | 常量命名使用 UPPER_SNAKE_CASE | 🟡 |
| WEB-JS-004 | 必须使用 ES6+ 语法 | 🟡 |
| WEB-JS-005 | 关键字后必须有大括号 | 🟡 |
| WEB-JS-006 | undefined 判断使用 typeof | 🟡 |
| WEB-JS-007 | 条件判断最多两层 | 🟡 |
| WEB-JS-008 | this 转换使用 self | 🟢 |
| WEB-JS-009 | 慎用 console.log | 🟡 |
| WEB-JS-010 | 使用箭头函数 | 🟢 |
| WEB-JS-011 | 使用 const/let 代替 var | 🟡 |
| WEB-JS-012 | 使用模板字符串 | 🟢 |

---

## 规则详情

### 🟡 WEB-JS-001: 变量命名使用 lowerCamelCase

**规则描述**:
变量名和函数名必须使用小驼峰（lowerCamelCase）命名法，即第一个单词小写，后续单词首字母大写。

**检查要点**:
- [ ] 变量名是否使用 lowerCamelCase
- [ ] 是否避免使用 snake_case
- [ ] 是否避免使用 PascalCase
- [ ] 变量名是否语义清晰

**正例**:
```javascript
// ✅ 使用 lowerCamelCase
let userName = '张三'
let userId = 12345
let isActive = true
let maxCount = 100

// ✅ 布尔值使用 is/has/can 开头
let isVisible = false
let hasPermission = true
let canEdit = false

// ✅ 对象和数组使用复数形式
let userList = []
let dataItems = []
let configOptions = {}

// ✅ 函数使用 lowerCamelCase
function getUserInfo() {
  return { name: '张三' }
}

function calculateTotal(price, quantity) {
  return price * quantity
}
```

**反例**:
```javascript
// ❌ 使用 snake_case（Python 风格）
let user_name = '张三'
let user_id = 12345
let is_active = true

// ❌ 使用 PascalCase（类名风格）
let UserName = '张三'
let IsActive = true

// ❌ 使用全小写
let username = '张三'
let maxcount = 100

// ❌ 使用不清晰的缩写
let un = '张三'
let uid = 12345
let cnt = 0
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响代码可读性
- 影响团队协作
- 不符合 JavaScript 规范
- 代码风格不一致

**修复建议**:
1. 变量名使用 lowerCamelCase
2. 布尔值使用 is/has/can 等前缀
3. 避免使用不清晰的缩写
4. 配置 ESLint 规则 `camelcase` 自动检查

---

### 🟡 WEB-JS-002: 方法名必须是动词或动词+名词

**规则描述**:
函数或方法名必须使用动词或动词+名词的形式，清晰表达函数的功能和行为。

**检查要点**:
- [ ] 方法名是否以动词开头
- [ ] 方法名是否语义清晰
- [ ] 是否使用了规范的动词
- [ ] 是否表达了函数的功能

**正例**:
```javascript
// ✅ 使用动词 + 名词
function getUserInfo(userId) {
  return api.get(`/users/${userId}`)
}

function setUserName(name) {
  this.userName = name
}

function deleteItem(itemId) {
  return api.delete(`/items/${itemId}`)
}

// ✅ 常用动词
function createOrder(data) { }      // 创建
function updateUser(data) { }       // 更新
function deletePost(id) { }         // 删除
function fetchData() { }            // 获取（远程）
function loadConfig() { }           // 加载（本地）
function saveSettings() { }         // 保存
function validateForm() { }         // 验证
function calculateTotal() { }       // 计算
function formatDate() { }           // 格式化
function parseJSON() { }            // 解析
function renderComponent() { }      // 渲染
function handleClick() { }          // 处理事件
function initApp() { }              // 初始化

// ✅ 布尔值返回使用 is/has/can
function isAdmin(user) {
  return user.role === 'admin'
}

function hasPermission(user, action) {
  return user.permissions.includes(action)
}

function canEdit(user, document) {
  return user.id === document.authorId
}
```

**反例**:
```javascript
// ❌ 使用名词作为函数名
function user() {  // 应该是 getUser 或 fetchUser
  return api.get('/user')
}

function data() {  // 应该是 getData 或 fetchData
  return this.data
}

// ❌ 不清晰的函数名
function do() { }
function process() { }  // 处理什么？
function handle() { }   // 处理什么？

// ❌ 使用简写
function get() { }      // 获取什么？
function upd() { }      // update 的缩写
function del() { }      // delete 的缩写
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响代码可读性
- 难以理解函数功能
- 影响代码维护
- 不符合命名规范

**修复建议**:
1. 函数名使用动词或动词+名词
2. 使用规范的动词：get/set/create/update/delete/fetch/load/save/validate/calculate/format/parse/render/handle/init
3. 布尔值返回使用 is/has/can
4. 避免使用不清晰的简写

---

### 🟡 WEB-JS-003: 常量命名使用 UPPER_SNAKE_CASE

**规则描述**:
常量命名必须使用全大写字母+下划线（UPPER_SNAKE_CASE）格式，与变量区分开来。

**检查要点**:
- [ ] 常量是否使用 UPPER_SNAKE_CASE
- [ ] 是否使用 const 声明
- [ ] 常量是否真的不会改变
- [ ] 枚举值是否使用常量

**正例**:
```javascript
// ✅ 常量使用 UPPER_SNAKE_CASE
const MAX_COUNT = 100
const DEFAULT_TIMEOUT = 5000
const API_BASE_URL = 'https://api.example.com'
const DEFAULT_PAGE_SIZE = 20

// ✅ 枚举值使用常量
const USER_STATUS = {
  ACTIVE: 'active',
  INACTIVE: 'inactive',
  PENDING: 'pending',
  BANNED: 'banned'
}

const HTTP_STATUS = {
  OK: 200,
  CREATED: 201,
  BAD_REQUEST: 400,
  UNAUTHORIZED: 401,
  NOT_FOUND: 404,
  SERVER_ERROR: 500
}

// ✅ 配置常量
const CONFIG = {
  MAX_RETRY_COUNT: 3,
  REQUEST_TIMEOUT: 30000,
  CACHE_DURATION: 3600000
}

// ✅ 使用常量
function validateUsername(username) {
  const MIN_LENGTH = 4
  const MAX_LENGTH = 20

  if (username.length < MIN_LENGTH || username.length > MAX_LENGTH) {
    throw new Error(`用户名长度必须在 ${MIN_LENGTH} 到 ${MAX_LENGTH} 之间`)
  }
}

// ✅ 局部常量使用 const + lowerCamelCase
function calculateTotal() {
  const taxRate = 0.13  // 局部常量，不会在其他地方使用
  const basePrice = 100
  return basePrice * (1 + taxRate)
}
```

**反例**:
```javascript
// ❌ 常量使用 lowerCamelCase
const maxCount = 100
const apiBaseUrl = 'https://api.example.com'

// ❌ 使用 var 或 let 声明常量
var MAX_COUNT = 100
let API_URL = 'https://api.example.com'

// ❌ 魔法数字，没有定义为常量
function validateAge(age) {
  if (age < 18 || age > 150) {  // ❌ 18 和 150 是魔法数字
    throw new Error('年龄不合法')
  }
}

function setTimeout() {
  return 5000  // ❌ 魔法数字
}

// ❌ 枚举值没有使用常量
function checkUserStatus(status) {
  if (status === 'active') {  // ❌ 应该使用常量
    // ...
  }
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响代码可读性
- 魔法数字难以维护
- 常量难以区分
- 不符合命名规范

**修复建议**:
1. 全局常量使用 UPPER_SNAKE_CASE
2. 使用 const 声明常量
3. 避免魔法数字，定义为常量
4. 枚举值使用常量对象
5. 局部常量可以使用 lowerCamelCase

---

### 🟡 WEB-JS-004: 必须使用 ES6+ 语法

**规则描述**:
项目应该使用 ES6+ 的现代语法特性，提高代码质量和可读性，包括：let/const、箭头函数、模板字符串、解构赋值、扩展运算符等。

**检查要点**:
- [ ] 是否使用 let/const 代替 var
- [ ] 是否使用箭头函数
- [ ] 是否使用模板字符串
- [ ] 是否使用解构赋值
- [ ] 是否使用扩展运算符

**正例**:
```javascript
// ✅ 使用 let/const
const userName = '张三'
let count = 0

// ✅ 使用箭头函数
const add = (a, b) => a + b
const users = list.filter(item => item.active)

// ✅ 使用模板字符串
const message = `你好，${userName}！今天是 ${new Date().toLocaleDateString()}`

// ✅ 使用解构赋值
const { name, age, email } = user
const [first, second, ...rest] = list

// ✅ 使用扩展运算符
const newList = [...oldList, newItem]
const newObj = { ...oldObj, updated: true }

// ✅ 使用默认参数
function greet(name = '访客') {
  return `你好，${name}！`
}

// ✅ 使用 Promise 和 async/await
async function fetchData() {
  try {
    const response = await fetch('/api/data')
    const data = await response.json()
    return data
  } catch (error) {
    console.error('获取数据失败', error)
  }
}

// ✅ 使用类
class User {
  constructor(name, age) {
    this.name = name
    this.age = age
  }

  greet() {
    return `你好，我是 ${this.name}`
  }
}

// ✅ 使用模块导入导出
import { getUserInfo, updateUser } from './api'
export default User
```

**反例**:
```javascript
// ❌ 使用 var
var userName = '张三'
var count = 0

// ❌ 使用传统函数
var add = function(a, b) {
  return a + b
}

// ❌ 使用字符串拼接
var message = '你好，' + userName + '！'

// ❌ 不使用解构赋值
var name = user.name
var age = user.age
var email = user.email

// ❌ 不使用扩展运算符
var newList = oldList.concat([newItem])
var newObj = Object.assign({}, oldObj, { updated: true })

// ❌ 使用 callback 而不是 Promise
function fetchData(callback) {
  $.ajax({
    url: '/api/data',
    success: function(data) {
      callback(null, data)
    },
    error: function(error) {
      callback(error)
    }
  })
}

// ❌ 使用构造函数而不是类
function User(name, age) {
  this.name = name
  this.age = age
}

User.prototype.greet = function() {
  return '你好，我是 ' + this.name
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 代码不够现代化
- 可读性差
- 维护成本高
- 不符合最佳实践

**修复建议**:
1. 使用 let/const 代替 var
2. 使用箭头函数
3. 使用模板字符串
4. 使用解构赋值
5. 使用 async/await 代替 callback
6. 配置 Babel 转译 ES6+ 代码

---

### 🟡 WEB-JS-005: 关键字后必须有大括号

**规则描述**:
if、else、for、while、do 等关键字后面必须使用大括号，即使只有一行代码，提高代码可读性和可维护性。

**检查要点**:
- [ ] if 语句是否使用大括号
- [ ] else 语句是否使用大括号
- [ ] for 循环是否使用大括号
- [ ] while 循环是否使用大括号

**正例**:
```javascript
// ✅ if 语句使用大括号
if (isActive) {
  console.log('Active')
}

// ✅ if-else 使用大括号
if (count > 0) {
  console.log('有数据')
} else {
  console.log('无数据')
}

// ✅ for 循环使用大括号
for (let i = 0; i < list.length; i++) {
  console.log(list[i])
}

// ✅ while 循环使用大括号
while (count < 10) {
  count++
}

// ✅ 多行条件也使用大括号
if (
  user.isActive &&
  user.hasPermission &&
  user.age >= 18
) {
  console.log('允许访问')
}
```

**反例**:
```javascript
// ❌ if 语句不使用大括号
if (isActive)
  console.log('Active')

// ❌ if-else 不使用大括号
if (count > 0)
  console.log('有数据')
else
  console.log('无数据')

// ❌ 单行 if 不使用大括号
if (isActive) console.log('Active')

// ❌ for 循环不使用大括号
for (let i = 0; i < list.length; i++)
  console.log(list[i])

// ❌ 容易出错的情况
if (isActive)
  console.log('Active')
  console.log('This is active')  // ❌ 这一行不在 if 内，容易误解
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响代码可读性
- 容易引入 bug（添加代码时）
- 不符合编码规范
- 代码风格不一致

**修复建议**:
1. 所有控制语句都使用大括号
2. 即使只有一行代码也要加大括号
3. 大括号换行风格保持一致
4. 配置 ESLint 规则 `curly` 自动检查

---

### 🟡 WEB-JS-006: undefined 判断使用 typeof

**规则描述**:
判断变量是否为 undefined 时，应该使用 `typeof variable === 'undefined'`，避免直接使用 `variable === undefined` 导致的 ReferenceError。

**检查要点**:
- [ ] 是否使用 typeof 判断 undefined
- [ ] 是否避免直接比较 undefined
- [ ] 是否考虑了变量未声明的情况
- [ ] 是否处理了 null 的情况

**正例**:
```javascript
// ✅ 使用 typeof 判断 undefined
if (typeof userName === 'undefined') {
  console.log('userName 未定义')
}

// ✅ 检查全局变量是否存在
if (typeof window !== 'undefined') {
  console.log('在浏览器环境中')
}

// ✅ 检查对象属性
const user = { name: '张三' }
if (typeof user.email === 'undefined') {
  console.log('email 未定义')
}

// ✅ 函数参数默认值
function greet(name) {
  if (typeof name === 'undefined') {
    name = '访客'
  }
  return `你好，${name}！`
}

// ✅ 更好的方式：使用 ES6 默认参数
function greet(name = '访客') {
  return `你好，${name}！`
}

// ✅ 判断 null 和 undefined
if (value == null) {  // == null 会同时匹配 null 和 undefined
  console.log('value 是 null 或 undefined')
}

// ✅ 严格判断 undefined
if (value === undefined) {  // 仅当变量已声明时使用
  console.log('value 是 undefined')
}
```

**反例**:
```javascript
// ❌ 直接判断 undefined（变量未声明时会报错）
if (userName === undefined) {  // ReferenceError: userName is not defined
  console.log('未定义')
}

// ❌ 可能导致错误
if (window.someGlobalVar === undefined) {
  // 如果 window.someGlobalVar 不存在，会抛出错误
}

// ❌ 不够严谨
function greet(name) {
  if (!name) {  // 会误判 '', 0, false 等值
    name = '访客'
  }
  return `你好，${name}！`
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 可能导致 ReferenceError
- 代码健壮性差
- 可能误判其他假值
- 不符合最佳实践

**修复建议**:
1. 使用 `typeof variable === 'undefined'` 判断
2. 使用 ES6 默认参数代替手动检查
3. 区分 null 和 undefined 的场景
4. 使用可选链操作符 `?.` 处理深层属性

---

### 🟡 WEB-JS-007: 条件判断最多两层

**规则描述**:
条件判断嵌套层级不应超过两层，超过则应该考虑提前返回、提取函数或使用其他方式简化逻辑。

**检查要点**:
- [ ] 嵌套层级是否超过两层
- [ ] 是否可以使用提前返回
- [ ] 是否可以提取子函数
- [ ] 是否可以使用逻辑运算符简化

**正例**:
```javascript
// ✅ 使用提前返回（Guard Clauses）
function processUser(user) {
  // 提前返回，避免嵌套
  if (!user) {
    return null
  }

  if (!user.isActive) {
    return null
  }

  if (user.age < 18) {
    return null
  }

  // 主逻辑
  return {
    name: user.name,
    email: user.email
  }
}

// ✅ 提取子函数
function validateUser(user) {
  return user && user.isActive && user.age >= 18
}

function processUser(user) {
  if (!validateUser(user)) {
    return null
  }

  return {
    name: user.name,
    email: user.email
  }
}

// ✅ 使用逻辑运算符
function canEdit(user, document) {
  return user.isActive &&
         user.hasPermission &&
         user.id === document.authorId
}

// ✅ 使用策略模式
const userLevelHandlers = {
  vip: (user) => processVipUser(user),
  premium: (user) => processPremiumUser(user),
  normal: (user) => processNormalUser(user)
}

function processUserByLevel(user) {
  const handler = userLevelHandlers[user.level]
  return handler ? handler(user) : null
}
```

**反例**:
```javascript
// ❌ 三层嵌套
function processUser(user) {
  if (user) {
    if (user.isActive) {
      if (user.age >= 18) {
        return {
          name: user.name,
          email: user.email
        }
      } else {
        return null
      }
    } else {
      return null
    }
  } else {
    return null
  }
}

// ❌ 四层嵌套
function checkPermission(user, resource, action) {
  if (user) {
    if (user.isActive) {
      if (user.permissions) {
        if (user.permissions.includes(action)) {
          return true
        }
      }
    }
  }
  return false
}

// ❌ 复杂的嵌套逻辑
function calculateDiscount(user, product) {
  if (user) {
    if (user.isVip) {
      if (product.price > 1000) {
        if (user.points > 500) {
          return product.price * 0.7
        } else {
          return product.price * 0.8
        }
      } else {
        return product.price * 0.9
      }
    } else {
      return product.price * 0.95
    }
  } else {
    return product.price
  }
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 严重影响代码可读性
- 难以理解和维护
- 容易引入 bug
- 测试复杂度高

**修复建议**:
1. 使用提前返回（Guard Clauses）
2. 提取复杂逻辑为独立函数
3. 使用逻辑运算符简化条件
4. 使用策略模式替代复杂的 if-else
5. 最多两层嵌套

---

### 🟢 WEB-JS-008: this 转换使用 self

**规则描述**:
当需要在闭包中保存 this 引用时，建议使用 `self` 作为变量名，或者使用箭头函数自动绑定 this。

**检查要点**:
- [ ] 是否需要保存 this
- [ ] 变量名是否使用 self
- [ ] 是否可以使用箭头函数
- [ ] 是否使用了其他命名（that, me, _this）

**正例**:
```javascript
// ✅ 使用 self（ES5 风格）
function Timer() {
  const self = this
  self.seconds = 0

  setInterval(function() {
    self.seconds++
  }, 1000)
}

// ✅ 更好的方式：使用箭头函数（ES6+）
function Timer() {
  this.seconds = 0

  setInterval(() => {
    this.seconds++  // 箭头函数自动绑定 this
  }, 1000)
}

// ✅ Vue 组件中使用 self
export default {
  methods: {
    fetchData() {
      const self = this

      fetch('/api/data')
        .then(function(response) {
          return response.json()
        })
        .then(function(data) {
          self.data = data  // 闭包中使用 self
        })
    }
  }
}

// ✅ 更好的方式：使用箭头函数
export default {
  methods: {
    async fetchData() {
      const response = await fetch('/api/data')
      const data = await response.json()
      this.data = data  // 直接使用 this
    }
  }
}
```

**反例**:
```javascript
// ❌ 使用不规范的命名
function Timer() {
  const that = this  // ❌ 不推荐
  const me = this    // ❌ 不推荐
  const _this = this // ❌ 不推荐

  setInterval(function() {
    that.seconds++
  }, 1000)
}

// ❌ 直接在闭包中使用 this（错误）
function Timer() {
  this.seconds = 0

  setInterval(function() {
    this.seconds++  // ❌ this 指向错误
  }, 1000)
}
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 轻微影响代码风格
- 影响团队协作（命名不统一）
- 现代项目可以使用箭头函数

**修复建议**:
1. 优先使用箭头函数自动绑定 this
2. 必须保存 this 时，使用 `self` 命名
3. 避免使用 that, me, _this 等命名
4. 使用 bind() 方法绑定 this

---

### 🟡 WEB-JS-009: 慎用 console.log

**规则描述**:
生产环境中应该避免使用 `console.log`，开发环境中可以使用但要及时清理，建议使用日志系统或环境变量控制。

**检查要点**:
- [ ] 生产代码是否有 console.log
- [ ] 是否使用了日志系统
- [ ] 是否使用环境变量控制日志
- [ ] 是否有敏感信息输出

**正例**:
```javascript
// ✅ 使用环境变量控制日志
const isDev = process.env.NODE_ENV === 'development'

function log(...args) {
  if (isDev) {
    console.log(...args)
  }
}

log('这是开发环境的日志')

// ✅ 使用日志库（如 loglevel, winston）
import log from 'loglevel'

log.setLevel('debug')  // 开发环境
log.setLevel('error')  // 生产环境

log.debug('调试信息')
log.info('普通信息')
log.warn('警告信息')
log.error('错误信息')

// ✅ 使用错误监控系统（如 Sentry）
import * as Sentry from '@sentry/browser'

try {
  // 业务代码
} catch (error) {
  Sentry.captureException(error)
}

// ✅ 条件日志
export default {
  methods: {
    fetchData() {
      if (process.env.NODE_ENV === 'development') {
        console.log('开始请求数据')
      }

      api.getData().then(data => {
        if (process.env.NODE_ENV === 'development') {
          console.log('数据：', data)
        }
        this.data = data
      })
    }
  }
}
```

**反例**:
```javascript
// ❌ 生产代码中使用 console.log
function processData(data) {
  console.log('处理数据：', data)  // ❌ 生产环境会暴露信息

  // 业务逻辑
  const result = transform(data)

  console.log('处理结果：', result)
  return result
}

// ❌ 输出敏感信息
function login(username, password) {
  console.log('用户名：', username)
  console.log('密码：', password)  // ❌ 暴露敏感信息

  return api.login({ username, password })
}

// ❌ 大量的调试日志
function complexCalculation() {
  console.log('步骤 1')
  console.log('步骤 2')
  console.log('步骤 3')
  console.log('步骤 4')
  console.log('步骤 5')
  // ...
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 暴露调试信息
- 可能泄露敏感数据
- 影响性能
- 污染控制台输出

**修复建议**:
1. 生产环境禁用 console.log
2. 使用专业的日志库
3. 使用环境变量控制日志输出
4. 使用错误监控系统
5. 配置 ESLint 规则 `no-console` 自动检查
6. 使用构建工具自动移除 console.log

---

### 🟢 WEB-JS-010: 使用箭头函数

**规则描述**:
在适当的场景下使用箭头函数，简化代码并自动绑定 this，包括回调函数、数组方法、Promise 等场景。

**检查要点**:
- [ ] 回调函数是否使用箭头函数
- [ ] 数组方法是否使用箭头函数
- [ ] 是否需要绑定 this
- [ ] 是否适合使用箭头函数

**正例**:
```javascript
// ✅ 数组方法使用箭头函数
const activeUsers = users.filter(user => user.isActive)
const userNames = users.map(user => user.name)
const total = prices.reduce((sum, price) => sum + price, 0)

// ✅ 回调函数使用箭头函数
setTimeout(() => {
  console.log('延迟执行')
}, 1000)

button.addEventListener('click', () => {
  console.log('按钮被点击')
})

// ✅ Promise 使用箭头函数
fetch('/api/data')
  .then(response => response.json())
  .then(data => console.log(data))
  .catch(error => console.error(error))

// ✅ 自动绑定 this
class Counter {
  constructor() {
    this.count = 0
  }

  start() {
    setInterval(() => {
      this.count++  // 箭头函数自动绑定 this
      console.log(this.count)
    }, 1000)
  }
}

// ✅ 简洁的函数体
const double = x => x * 2
const greet = name => `Hello, ${name}!`
```

**反例**:
```javascript
// ❌ 使用传统函数
const activeUsers = users.filter(function(user) {
  return user.isActive
})

// ❌ 回调函数使用传统函数
setTimeout(function() {
  console.log('延迟执行')
}, 1000)

// ❌ this 绑定错误
class Counter {
  constructor() {
    this.count = 0
  }

  start() {
    setInterval(function() {
      this.count++  // ❌ this 指向 window 或 undefined
    }, 1000)
  }
}

// ❌ 不适合使用箭头函数的场景
const obj = {
  name: '张三',
  greet: () => {
    console.log(this.name)  // ❌ 箭头函数没有自己的 this
  }
}

// ❌ 构造函数不能使用箭头函数
const Person = (name) => {  // ❌ 不能作为构造函数
  this.name = name
}
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 影响代码简洁性
- 影响 this 绑定
- 代码风格不现代

**修复建议**:
1. 回调函数使用箭头函数
2. 数组方法使用箭头函数
3. 需要绑定 this 使用箭头函数
4. 对象方法不使用箭头函数
5. 构造函数不使用箭头函数

---

### 🟡 WEB-JS-011: 使用 const/let 代替 var

**规则描述**:
必须使用 ES6 的 `const` 和 `let` 声明变量，禁止使用 `var`，优先使用 `const`，只有需要重新赋值时才使用 `let`。

**检查要点**:
- [ ] 是否使用了 var
- [ ] 是否优先使用 const
- [ ] let 是否真的需要重新赋值
- [ ] 是否理解块级作用域

**正例**:
```javascript
// ✅ 优先使用 const
const userName = '张三'
const maxCount = 100
const config = { timeout: 5000 }

// ✅ 需要重新赋值使用 let
let count = 0
count++

let status = 'pending'
status = 'active'

// ✅ 块级作用域
if (true) {
  const localVar = 'local'
  console.log(localVar)  // 'local'
}
// console.log(localVar)  // ReferenceError

// ✅ 循环中使用 let
for (let i = 0; i < 10; i++) {
  console.log(i)
}

// ✅ const 声明对象可以修改属性
const user = { name: '张三' }
user.name = '李四'  // ✅ 允许修改属性
user.age = 18       // ✅ 允许添加属性
// user = {}        // ❌ 不允许重新赋值

// ✅ const 声明数组可以修改元素
const list = [1, 2, 3]
list.push(4)        // ✅ 允许修改数组
list[0] = 0         // ✅ 允许修改元素
// list = []        // ❌ 不允许重新赋值
```

**反例**:
```javascript
// ❌ 使用 var
var userName = '张三'
var count = 0

// ❌ 应该用 const 却使用了 let
let userName = '张三'  // ❌ 没有重新赋值，应该用 const
let maxCount = 100     // ❌ 没有重新赋值，应该用 const

// ❌ var 没有块级作用域
if (true) {
  var localVar = 'local'
}
console.log(localVar)  // ✅ 'local'（var 会泄露）

// ❌ 循环中使用 var
for (var i = 0; i < 10; i++) {
  setTimeout(function() {
    console.log(i)  // ❌ 输出 10 次 10
  }, 100)
}
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 影响变量作用域
- 可能导致意外的变量提升
- 不符合 ES6 规范
- 代码不够现代化

**修复建议**:
1. 禁止使用 var
2. 优先使用 const
3. 只有需要重新赋值时使用 let
4. 理解块级作用域的好处
5. 配置 ESLint 规则 `no-var` 和 `prefer-const` 自动检查

---

### 🟢 WEB-JS-012: 使用模板字符串

**规则描述**:
使用 ES6 模板字符串（template literals）代替字符串拼接，提高代码可读性和可维护性。

**检查要点**:
- [ ] 字符串拼接是否使用模板字符串
- [ ] 多行字符串是否使用模板字符串
- [ ] 是否避免使用 + 拼接
- [ ] 是否使用了表达式插值

**正例**:
```javascript
// ✅ 使用模板字符串
const userName = '张三'
const age = 18
const message = `你好，${userName}！你今年 ${age} 岁了。`

// ✅ 表达式插值
const price = 100
const total = `总价：¥${price * 1.13}`

// ✅ 多行字符串
const html = `
  <div class="card">
    <h3>${title}</h3>
    <p>${description}</p>
  </div>
`

// ✅ 嵌套模板字符串
const list = ['Apple', 'Banana', 'Orange']
const listHtml = `
  <ul>
    ${list.map(item => `<li>${item}</li>`).join('')}
  </ul>
`

// ✅ 调用函数
function formatDate(date) {
  return date.toLocaleDateString('zh-CN')
}

const message = `今天是 ${formatDate(new Date())}`

// ✅ 条件表达式
const status = 'active'
const statusText = `状态：${status === 'active' ? '活跃' : '非活跃'}`
```

**反例**:
```javascript
// ❌ 使用 + 拼接字符串
const userName = '张三'
const age = 18
const message = '你好，' + userName + '！你今年 ' + age + ' 岁了。'

// ❌ 多行字符串使用 + 拼接
const html = '<div class="card">' +
             '  <h3>' + title + '</h3>' +
             '  <p>' + description + '</p>' +
             '</div>'

// ❌ 使用 \n 换行
const message = '第一行\n' +
                '第二行\n' +
                '第三行'

// ❌ 复杂的拼接
const url = 'https://api.example.com/users/' + userId + '/posts?page=' + page + '&limit=' + limit
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 影响代码可读性
- 拼接复杂时容易出错
- 不够现代化

**修复建议**:
1. 所有字符串拼接使用模板字符串
2. 多行字符串使用模板字符串
3. 避免使用 + 拼接
4. 配置 ESLint 规则 `prefer-template` 自动检查

---

## 参考资料

- Airbnb JavaScript Style Guide: https://github.com/airbnb/javascript
- ESLint 规则: https://eslint.org/docs/rules/
- MDN JavaScript: https://developer.mozilla.org/zh-CN/docs/Web/JavaScript
- 公司 HTML+JS+CSS 开发规范: https://kb.example.com/page/2747146127
