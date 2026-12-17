# Vue 性能规范

本文档定义 Vue 应用的性能优化规范，包括虚拟滚动、懒加载、v-once、组件拆分等。

**规则数量**: 5 条
**严重级别分布**: 🔴 Critical 2 条, 🟡 Suggestion 3 条, 🟢 Nice to Have 0 条

---

## 目录

1. [VUE-PERF-001: 大列表使用虚拟滚动](#vue-perf-001-大列表使用虚拟滚动)
2. [VUE-PERF-002: 图片懒加载和压缩](#vue-perf-002-图片懒加载和压缩)
3. [VUE-PERF-003: 使用 v-once 渲染静态内容](#vue-perf-003-使用-v-once-渲染静态内容)
4. [VUE-PERF-004: 合理拆分组件](#vue-perf-004-合理拆分组件)
5. [VUE-PERF-005: 使用 keep-alive 缓存组件](#vue-perf-005-使用-keep-alive-缓存组件)

---

## 规则详情

### 🔴 VUE-PERF-001: 大列表使用虚拟滚动

**规则描述**:
当列表数据超过 1000 条时，必须使用虚拟滚动（Virtual Scroll）技术，只渲染可见区域的元素。

**检查要点**:
- [ ] 列表数据量是否超过 1000 条
- [ ] 是否使用虚拟滚动库（如 vue-virtual-scroller）
- [ ] 是否避免一次性渲染所有数据

**正例（使用 vue-virtual-scroller）**:
```vue
<template>
  <div class="virtual-list">
    <!-- ✅ 使用虚拟滚动 -->
    <RecycleScroller
      :items="items"
      :item-size="60"
      key-field="id"
      v-slot="{ item }"
    >
      <div class="list-item">
        <img :src="item.avatar" alt="" />
        <span>{{ item.name }}</span>
      </div>
    </RecycleScroller>
  </div>
</template>

<script>
import { RecycleScroller } from 'vue-virtual-scroller'
import 'vue-virtual-scroller/dist/vue-virtual-scroller.css'

export default {
  components: {
    RecycleScroller
  },

  data() {
    return {
      // ✅ 10000 条数据，使用虚拟滚动
      items: Array.from({ length: 10000 }, (_, i) => ({
        id: i,
        name: `User ${i}`,
        avatar: `https://via.placeholder.com/40`
      }))
    }
  }
}
</script>

<style scoped>
.virtual-list {
  height: 600px;
}

.list-item {
  display: flex;
  align-items: center;
  padding: 10px;
  border-bottom: 1px solid #e0e0e0;
}

.list-item img {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  margin-right: 10px;
}
</style>
```

**使用 vue-virtual-scroll-list 的正例**:
```vue
<template>
  <div class="virtual-list">
    <!-- ✅ 另一个虚拟滚动库 -->
    <virtual-list
      :data-key="'id'"
      :data-sources="items"
      :data-component="itemComponent"
      :estimate-size="60"
    />
  </div>
</template>

<script>
import VirtualList from 'vue-virtual-scroll-list'
import ListItem from './ListItem.vue'

export default {
  components: {
    VirtualList
  },

  data() {
    return {
      items: Array.from({ length: 10000 }, (_, i) => ({
        id: i,
        name: `User ${i}`
      })),
      itemComponent: ListItem
    }
  }
}
</script>
```

**反例**:
```vue
<template>
  <div class="list">
    <!-- ❌ 一次性渲染 10000 个元素 -->
    <div
      v-for="item in items"
      :key="item.id"
      class="list-item"
    >
      <img :src="item.avatar" alt="" />
      <span>{{ item.name }}</span>
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      // ❌ 10000 条数据，未使用虚拟滚动
      items: Array.from({ length: 10000 }, (_, i) => ({
        id: i,
        name: `User ${i}`,
        avatar: `https://via.placeholder.com/40`
      }))
    }
  }
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- **页面卡顿**: 渲染大量 DOM 元素导致页面卡顿
- **内存占用高**: 内存占用过高，可能导致浏览器崩溃
- **首屏加载慢**: 首次渲染时间过长

**性能对比**:
- **不使用虚拟滚动**: 10000 条数据渲染时间 ~3000ms，内存占用 ~200MB
- **使用虚拟滚动**: 10000 条数据渲染时间 ~50ms，内存占用 ~20MB
- **性能提升**: ~60 倍

**修复建议**:
1. 安装虚拟滚动库：
   ```bash
   npm install vue-virtual-scroller
   # 或
   npm install vue-virtual-scroll-list
   ```

2. 使用虚拟滚动组件代替 `v-for`

3. 设置合适的 `item-size`（每项高度）

---

### 🔴 VUE-PERF-002: 图片懒加载和压缩

**规则描述**:
图片必须使用懒加载，大图片（>500KB）必须压缩后再使用。

**检查要点**:
- [ ] 是否使用图片懒加载
- [ ] 图片是否压缩（< 500KB）
- [ ] 是否使用 WebP 格式
- [ ] 是否使用响应式图片

**正例（使用 vue-lazyload）**:
```vue
<template>
  <div class="image-gallery">
    <!-- ✅ 使用懒加载 -->
    <img
      v-for="(image, index) in images"
      :key="index"
      v-lazy="image.url"
      :alt="image.alt"
      class="lazy-image"
    />
  </div>
</template>

<script>
export default {
  data() {
    return {
      images: [
        { url: 'https://example.com/image1.webp', alt: 'Image 1' },
        { url: 'https://example.com/image2.webp', alt: 'Image 2' },
        // ...
      ]
    }
  }
}
</script>

<style scoped>
.lazy-image {
  width: 100%;
  height: 200px;
  object-fit: cover;
}

/* ✅ 懒加载占位符 */
.lazy-image[lazy=loading] {
  background: #f0f0f0;
}

.lazy-image[lazy=error] {
  background: #ff6b6b;
}
</style>
```

**使用原生 loading 属性的正例**:
```vue
<template>
  <div class="image-gallery">
    <!-- ✅ 使用原生 loading 属性 -->
    <img
      v-for="(image, index) in images"
      :key="index"
      :src="image.url"
      :alt="image.alt"
      loading="lazy"
      class="lazy-image"
    />
  </div>
</template>
```

**使用 Intersection Observer 的正例**:
```vue
<template>
  <div class="image-gallery">
    <!-- ✅ 自定义懒加载指令 -->
    <img
      v-for="(image, index) in images"
      :key="index"
      v-lazy-load="image.url"
      :alt="image.alt"
      class="lazy-image"
    />
  </div>
</template>

<script>
export default {
  directives: {
    lazyLoad: {
      inserted(el, binding) {
        // ✅ 使用 Intersection Observer
        const observer = new IntersectionObserver(entries => {
          entries.forEach(entry => {
            if (entry.isIntersecting) {
              el.src = binding.value
              observer.unobserve(el)
            }
          })
        })
        observer.observe(el)
      }
    }
  }
}
</script>
```

**响应式图片正例**:
```vue
<template>
  <picture>
    <!-- ✅ WebP 格式 -->
    <source
      type="image/webp"
      srcset="
        image-320w.webp 320w,
        image-640w.webp 640w,
        image-1280w.webp 1280w
      "
      sizes="(max-width: 640px) 100vw, 640px"
    />
    <!-- ✅ 降级到 JPEG -->
    <img
      src="image-640w.jpg"
      srcset="
        image-320w.jpg 320w,
        image-640w.jpg 640w,
        image-1280w.jpg 1280w
      "
      sizes="(max-width: 640px) 100vw, 640px"
      alt="Responsive Image"
      loading="lazy"
    />
  </picture>
</template>
```

**反例**:
```vue
<template>
  <div class="image-gallery">
    <!-- ❌ 未使用懒加载 -->
    <img
      v-for="(image, index) in images"
      :key="index"
      :src="image.url"
      :alt="image.alt"
    />
  </div>
</template>

<script>
export default {
  data() {
    return {
      images: [
        // ❌ 使用大图片（> 1MB）
        { url: 'https://example.com/large-image-1.jpg', alt: 'Image 1' },
        { url: 'https://example.com/large-image-2.jpg', alt: 'Image 2' },
        // ...
      ]
    }
  }
}
</script>
```

**严重级别**: 🔴 Critical

**影响范围**:
- **首屏加载慢**: 加载大量图片导致首屏时间过长
- **流量浪费**: 用户未查看的图片也会加载
- **性能问题**: 大图片占用大量内存

**性能对比**:
- **不使用懒加载**: 首屏加载 20 张图片（每张 500KB），总计 10MB
- **使用懒加载**: 首屏只加载 3 张可见图片，总计 1.5MB
- **性能提升**: 首屏加载时间减少 ~85%

**修复建议**:
1. 安装懒加载库：
   ```bash
   npm install vue-lazyload
   ```

2. 压缩图片：
   - 使用 TinyPNG 或 ImageOptim 压缩
   - 目标：< 500KB

3. 使用 WebP 格式（体积减少 ~30%）

4. 使用响应式图片（`srcset`）

---

### 🟡 VUE-PERF-003: 使用 v-once 渲染静态内容

**规则描述**:
对于不会变化的静态内容，使用 `v-once` 指令只渲染一次，避免重复渲染。

**检查要点**:
- [ ] 静态内容是否使用 `v-once`
- [ ] 是否避免在动态内容上使用 `v-once`

**正例**:
```vue
<template>
  <div class="article">
    <!-- ✅ 静态标题使用 v-once -->
    <h1 v-once>{{ article.title }}</h1>

    <!-- ✅ 静态作者信息使用 v-once -->
    <div v-once class="author">
      <img :src="article.author.avatar" alt="" />
      <span>{{ article.author.name }}</span>
    </div>

    <!-- ✅ 静态发布时间使用 v-once -->
    <p v-once class="publish-time">
      发布时间：{{ article.publishTime }}
    </p>

    <!-- ❌ 动态内容不使用 v-once -->
    <div class="content">
      {{ article.content }}
    </div>

    <!-- ❌ 点赞数是动态的，不使用 v-once -->
    <div class="likes">
      点赞数：{{ likes }}
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      article: {
        title: 'Vue 性能优化指南',
        author: {
          name: 'John Doe',
          avatar: 'https://via.placeholder.com/40'
        },
        publishTime: '2024-01-01',
        content: '...'
      },
      likes: 100  // 动态数据
    }
  }
}
</script>
```

**使用 v-once 的组件示例**:
```vue
<template>
  <div class="static-component" v-once>
    <!-- ✅ 整个组件都是静态的 -->
    <h2>关于我们</h2>
    <p>
      我们是一家专注于前端开发的公司...
    </p>
    <ul>
      <li>成立时间：2020年</li>
      <li>团队规模：50人</li>
      <li>主要业务：前端开发、UI设计</li>
    </ul>
  </div>
</template>
```

**反例**:
```vue
<template>
  <div class="article">
    <!-- ❌ 静态内容未使用 v-once -->
    <h1>{{ article.title }}</h1>

    <div class="author">
      <img :src="article.author.avatar" alt="" />
      <span>{{ article.author.name }}</span>
    </div>

    <!-- ❌ 在动态内容上使用 v-once -->
    <div class="likes" v-once>
      点赞数：{{ likes }}  <!-- ❌ likes 会变化，不应该使用 v-once -->
    </div>
  </div>
</template>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 重复渲染静态内容
- 性能浪费

**性能对比**:
- **不使用 v-once**: 每次组件更新都会重新渲染静态内容
- **使用 v-once**: 静态内容只渲染一次
- **性能提升**: 减少 ~10-20% 的渲染时间

**修复建议**:
1. 为静态内容添加 `v-once` 指令

2. 避免在动态内容上使用 `v-once`

3. 整个组件都是静态时，在根元素上使用 `v-once`

---

### 🟡 VUE-PERF-004: 合理拆分组件

**规则描述**:
将大组件拆分为多个小组件，提高组件的可复用性和性能。

**检查要点**:
- [ ] 单个组件代码是否超过 300 行
- [ ] 是否将重复的 UI 提取为组件
- [ ] 是否避免过度拆分

**正例（拆分前）**:
```vue
<!-- ❌ 大组件（500+ 行） -->
<template>
  <div class="user-dashboard">
    <!-- 用户信息 -->
    <div class="user-info">
      <img :src="user.avatar" alt="" />
      <h2>{{ user.name }}</h2>
      <p>{{ user.email }}</p>
    </div>

    <!-- 统计数据 -->
    <div class="statistics">
      <div class="stat-item">
        <span>文章数</span>
        <strong>{{ stats.articles }}</strong>
      </div>
      <div class="stat-item">
        <span>粉丝数</span>
        <strong>{{ stats.followers }}</strong>
      </div>
      <div class="stat-item">
        <span>点赞数</span>
        <strong>{{ stats.likes }}</strong>
      </div>
    </div>

    <!-- 文章列表 -->
    <div class="article-list">
      <div
        v-for="article in articles"
        :key="article.id"
        class="article-item"
      >
        <h3>{{ article.title }}</h3>
        <p>{{ article.summary }}</p>
        <span>{{ article.publishTime }}</span>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      user: {},
      stats: {},
      articles: []
    }
  },
  // ... 500+ 行代码
}
</script>
```

**正例（拆分后）**:
```vue
<!-- ✅ 主组件（100 行） -->
<template>
  <div class="user-dashboard">
    <UserInfo :user="user" />
    <Statistics :stats="stats" />
    <ArticleList :articles="articles" />
  </div>
</template>

<script>
import UserInfo from './UserInfo.vue'
import Statistics from './Statistics.vue'
import ArticleList from './ArticleList.vue'

export default {
  components: {
    UserInfo,
    Statistics,
    ArticleList
  },

  data() {
    return {
      user: {},
      stats: {},
      articles: []
    }
  }
}
</script>
```

```vue
<!-- ✅ 用户信息组件（50 行） -->
<template>
  <div class="user-info">
    <img :src="user.avatar" alt="" />
    <h2>{{ user.name }}</h2>
    <p>{{ user.email }}</p>
  </div>
</template>

<script>
export default {
  name: 'UserInfo',
  props: {
    user: {
      type: Object,
      required: true
    }
  }
}
</script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 组件难以维护
- 组件复用性差
- 性能问题（大组件重新渲染）

**修复建议**:
1. 单个组件代码不超过 300 行

2. 将重复的 UI 提取为组件

3. 按功能模块拆分组件

---

### 🟡 VUE-PERF-005: 使用 keep-alive 缓存组件

**规则描述**:
对于频繁切换的组件，使用 `<keep-alive>` 缓存组件状态，避免重复渲染。

**检查要点**:
- [ ] 是否使用 `<keep-alive>` 缓存组件
- [ ] 是否使用 `include`/`exclude` 控制缓存
- [ ] 是否使用 `activated`/`deactivated` 钩子

**正例**:
```vue
<template>
  <div class="tabs">
    <button
      v-for="tab in tabs"
      :key="tab"
      @click="currentTab = tab"
      :class="{ active: currentTab === tab }"
    >
      {{ tab }}
    </button>

    <!-- ✅ 使用 keep-alive 缓存组件 -->
    <keep-alive :include="['Tab1', 'Tab2']">
      <component :is="currentTab"></component>
    </keep-alive>
  </div>
</template>

<script>
import Tab1 from './Tab1.vue'
import Tab2 from './Tab2.vue'
import Tab3 from './Tab3.vue'

export default {
  components: {
    Tab1,
    Tab2,
    Tab3
  },

  data() {
    return {
      currentTab: 'Tab1',
      tabs: ['Tab1', 'Tab2', 'Tab3']
    }
  }
}
</script>
```

**使用 activated/deactivated 钩子**:
```vue
<script>
export default {
  name: 'Tab1',

  data() {
    return {
      timer: null
    }
  },

  // ✅ 组件激活时调用
  activated() {
    console.log('Tab1 activated')
    // 重新启动定时器
    this.timer = setInterval(() => {
      console.log('tick')
    }, 1000)
  },

  // ✅ 组件停用时调用
  deactivated() {
    console.log('Tab1 deactivated')
    // 清理定时器
    if (this.timer) {
      clearInterval(this.timer)
      this.timer = null
    }
  }
}
</script>
```

**在路由中使用 keep-alive**:
```vue
<template>
  <div id="app">
    <!-- ✅ 缓存所有路由组件 -->
    <keep-alive>
      <router-view></router-view>
    </keep-alive>
  </div>
</template>
```

**根据路由 meta 控制缓存**:
```vue
<template>
  <div id="app">
    <!-- ✅ 根据 meta.keepAlive 控制缓存 -->
    <keep-alive>
      <router-view v-if="$route.meta.keepAlive"></router-view>
    </keep-alive>
    <router-view v-if="!$route.meta.keepAlive"></router-view>
  </div>
</template>
```

```javascript
// router/index.js
const routes = [
  {
    path: '/user',
    name: 'User',
    component: () => import('@/views/User.vue'),
    meta: {
      // ✅ 缓存此页面
      keepAlive: true
    }
  },
  {
    path: '/order',
    name: 'Order',
    component: () => import('@/views/Order.vue'),
    meta: {
      // ❌ 不缓存此页面
      keepAlive: false
    }
  }
]
```

**反例**:
```vue
<template>
  <div class="tabs">
    <button
      v-for="tab in tabs"
      :key="tab"
      @click="currentTab = tab"
    >
      {{ tab }}
    </button>

    <!-- ❌ 未使用 keep-alive，每次切换都会重新渲染 -->
    <component :is="currentTab"></component>
  </div>
</template>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 频繁切换组件导致重复渲染
- 组件状态丢失
- 性能浪费

**性能对比**:
- **不使用 keep-alive**: 每次切换都会销毁和重新创建组件
- **使用 keep-alive**: 组件状态被缓存，切换时只是显示/隐藏
- **性能提升**: 切换速度提升 ~10 倍

**修复建议**:
1. 对频繁切换的组件使用 `<keep-alive>`

2. 使用 `include`/`exclude` 控制缓存范围

3. 使用 `activated`/`deactivated` 钩子管理副作用

---

## 总结

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| VUE-PERF-001 | 大列表使用虚拟滚动 | 🔴 Critical |
| VUE-PERF-002 | 图片懒加载和压缩 | 🔴 Critical |
| VUE-PERF-003 | 使用 v-once 渲染静态内容 | 🟡 Suggestion |
| VUE-PERF-004 | 合理拆分组件 | 🟡 Suggestion |
| VUE-PERF-005 | 使用 keep-alive 缓存组件 | 🟡 Suggestion |

**严重级别统计**:
- 🔴 Critical: 2 条
- 🟡 Suggestion: 3 条
- 🟢 Nice to Have: 0 条

**参考文档**:
- Vue 官方性能指南: https://cn.vuejs.org/guide/best-practices/performance.html
- 公司内部 Vue 开发规范: https://kb.example.com/page/2747146127
