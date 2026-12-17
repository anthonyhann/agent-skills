# Web 性能规范

本文档定义 Web 应用的性能优化规范，包括首屏优化、资源压缩、懒加载、CDN 使用等。

**规则数量**: 8 条
**严重级别分布**: 🔴 Critical 2 条, 🟡 Suggestion 5 条, 🟢 Nice to Have 1 条

---

## 目录

1. [WEB-PERF-001: 首屏优化](#web-perf-001-首屏优化)
2. [WEB-PERF-002: 资源压缩](#web-perf-002-资源压缩)
3. [WEB-PERF-003: 图片懒加载](#web-perf-003-图片懒加载)
4. [WEB-PERF-004: 使用 CDN](#web-perf-004-使用-cdn)
5. [WEB-PERF-005: 减少 HTTP 请求](#web-perf-005-减少-http-请求)
6. [WEB-PERF-006: 使用缓存](#web-perf-006-使用缓存)
7. [WEB-PERF-007: 避免阻塞渲染](#web-perf-007-避免阻塞渲染)
8. [WEB-PERF-008: 性能监控](#web-perf-008-性能监控)

---

## 规则详情

### 🔴 WEB-PERF-001: 首屏优化

**规则描述**:
首屏加载时间应该控制在 3 秒以内，优化首屏渲染性能。

**检查要点**:
- [ ] 首屏加载时间是否 < 3 秒
- [ ] 是否使用骨架屏或 Loading 动画
- [ ] 是否使用代码分割和懒加载
- [ ] 是否优化关键渲染路径

**正例（使用骨架屏）**:
```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <title>首屏优化示例</title>
  <style>
    /* ✅ 内联关键 CSS */
    .skeleton {
      background: linear-gradient(90deg, #f0f0f0 25%, #e0e0e0 50%, #f0f0f0 75%);
      background-size: 200% 100%;
      animation: loading 1.5s infinite;
    }

    @keyframes loading {
      0% { background-position: 200% 0; }
      100% { background-position: -200% 0; }
    }

    .skeleton-header {
      height: 60px;
      margin-bottom: 20px;
    }

    .skeleton-content {
      height: 20px;
      margin-bottom: 10px;
    }
  </style>
</head>
<body>
  <!-- ✅ 骨架屏 -->
  <div id="skeleton">
    <div class="skeleton skeleton-header"></div>
    <div class="skeleton skeleton-content"></div>
    <div class="skeleton skeleton-content"></div>
    <div class="skeleton skeleton-content"></div>
  </div>

  <!-- 实际内容 -->
  <div id="app" style="display: none;">
    <!-- 页面内容 -->
  </div>

  <script>
    // ✅ 内容加载完成后隐藏骨架屏
    window.addEventListener('DOMContentLoaded', () => {
      document.getElementById('skeleton').style.display = 'none'
      document.getElementById('app').style.display = 'block'
    })
  </script>

  <!-- ✅ 延迟加载非关键 JavaScript -->
  <script defer src="main.js"></script>
</body>
</html>
```

**使用代码分割的正例**:
```javascript
// ✅ 路由懒加载
const routes = [
  {
    path: '/',
    component: () => import('./views/Home.vue')  // 懒加载
  },
  {
    path: '/about',
    component: () => import('./views/About.vue')  // 懒加载
  }
]

// ✅ 组件懒加载
export default {
  components: {
    HeavyComponent: () => import('./HeavyComponent.vue')
  }
}
```

**反例**:
```html
<!DOCTYPE html>
<html>
<head>
  <title>首屏优化示例</title>
  <!-- ❌ 引入大量 CSS 文件 -->
  <link rel="stylesheet" href="bootstrap.css">
  <link rel="stylesheet" href="font-awesome.css">
  <link rel="stylesheet" href="custom.css">
  <link rel="stylesheet" href="animations.css">
</head>
<body>
  <!-- ❌ 无骨架屏，白屏时间长 -->
  <div id="app"></div>

  <!-- ❌ 阻塞渲染的 JavaScript -->
  <script src="jquery.js"></script>
  <script src="bootstrap.js"></script>
  <script src="main.js"></script>
</body>
</html>
```

**严重级别**: 🔴 Critical

**影响范围**:
- 用户体验差（白屏时间长）
- 跳出率高
- SEO 效果差

**性能对比**:
- **不优化**: 首屏加载时间 ~5-8 秒
- **优化后**: 首屏加载时间 ~1-2 秒
- **性能提升**: ~60-75%

**修复建议**:
1. 使用骨架屏或 Loading 动画

2. 内联关键 CSS

3. 使用代码分割和懒加载

4. 延迟加载非关键资源（`defer`、`async`）

5. 优化关键渲染路径

---

### 🔴 WEB-PERF-002: 资源压缩

**规则描述**:
所有静态资源（HTML、CSS、JavaScript、图片）必须压缩后再发布。

**检查要点**:
- [ ] HTML/CSS/JavaScript 是否压缩（minify）
- [ ] 图片是否压缩
- [ ] 是否启用 Gzip 或 Brotli 压缩
- [ ] 是否使用 WebP 格式图片

**正例（使用 Webpack 压缩）**:
```javascript
// webpack.config.js
const TerserPlugin = require('terser-webpack-plugin')
const CssMinimizerPlugin = require('css-minimizer-webpack-plugin')
const HtmlMinimizerPlugin = require('html-minimizer-webpack-plugin')
const ImageMinimizerPlugin = require('image-minimizer-webpack-plugin')

module.exports = {
  optimization: {
    minimize: true,
    minimizer: [
      // ✅ 压缩 JavaScript
      new TerserPlugin({
        terserOptions: {
          compress: {
            drop_console: true  // 移除 console
          }
        }
      }),

      // ✅ 压缩 CSS
      new CssMinimizerPlugin(),

      // ✅ 压缩 HTML
      new HtmlMinimizerPlugin(),

      // ✅ 压缩图片
      new ImageMinimizerPlugin({
        minimizer: {
          implementation: ImageMinimizerPlugin.imageminMinify,
          options: {
            plugins: [
              ['imagemin-mozjpeg', { quality: 80 }],
              ['imagemin-pngquant', { quality: [0.6, 0.8] }],
              ['imagemin-svgo']
            ]
          }
        }
      })
    ]
  }
}
```

**启用 Gzip 压缩（Nginx）**:
```nginx
# ✅ 启用 Gzip 压缩
gzip on;
gzip_vary on;
gzip_proxied any;
gzip_comp_level 6;
gzip_types text/plain text/css text/xml text/javascript application/json application/javascript application/xml+rss application/rss+xml font/truetype font/opentype application/vnd.ms-fontobject image/svg+xml;
gzip_disable "msie6";
```

**使用 WebP 图片的正例**:
```html
<!-- ✅ 使用 WebP 格式，降级到 JPEG -->
<picture>
  <source type="image/webp" srcset="image.webp">
  <source type="image/jpeg" srcset="image.jpg">
  <img src="image.jpg" alt="图片">
</picture>
```

**反例**:
```javascript
// ❌ 未压缩的 JavaScript（包含空格、注释、console）
function fetchUserData() {
  // 获取用户数据
  console.log('Fetching user data...')

  return fetch('/api/user')
    .then(response => response.json())
    .then(data => {
      console.log('User data:', data)
      return data
    })
}
```

**严重级别**: 🔴 Critical

**影响范围**:
- 资源体积大，加载时间长
- 流量浪费
- 服务器带宽压力大

**性能对比**:
- **未压缩**: main.js 500KB, style.css 200KB
- **Minify 压缩**: main.js 150KB, style.css 50KB
- **Gzip 压缩**: main.js 50KB, style.css 15KB
- **性能提升**: ~90%

**修复建议**:
1. 使用 Webpack/Vite 等工具压缩资源

2. 启用 Gzip 或 Brotli 压缩

3. 使用 WebP 格式图片

4. 使用 TinyPNG 或 ImageOptim 压缩图片

---

### 🟡 WEB-PERF-003: 图片懒加载

**规则描述**:
非首屏图片必须使用懒加载，减少首屏加载时间。

**检查要点**:
- [ ] 非首屏图片是否使用懒加载
- [ ] 是否使用原生 `loading="lazy"` 属性
- [ ] 是否提供占位符

**正例（使用原生 loading 属性）**:
```html
<!-- ✅ 使用原生 loading 属性 -->
<img src="image.jpg" alt="图片" loading="lazy" />

<!-- ✅ 首屏图片不使用懒加载 -->
<img src="hero-banner.jpg" alt="首屏 Banner" loading="eager" />

<!-- ✅ 非首屏图片使用懒加载 -->
<img src="product-1.jpg" alt="产品1" loading="lazy" />
<img src="product-2.jpg" alt="产品2" loading="lazy" />
<img src="product-3.jpg" alt="产品3" loading="lazy" />
```

**使用 Intersection Observer 的正例**:
```html
<img
  data-src="image.jpg"
  alt="图片"
  class="lazy-image"
/>

<script>
// ✅ 使用 Intersection Observer
const lazyImages = document.querySelectorAll('.lazy-image')

const imageObserver = new IntersectionObserver((entries, observer) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      const img = entry.target
      img.src = img.dataset.src
      img.classList.remove('lazy-image')
      observer.unobserve(img)
    }
  })
})

lazyImages.forEach(img => imageObserver.observe(img))
</script>
```

**反例**:
```html
<!-- ❌ 所有图片都立即加载 -->
<img src="hero-banner.jpg" alt="首屏 Banner" />
<img src="product-1.jpg" alt="产品1" />
<img src="product-2.jpg" alt="产品2" />
<img src="product-3.jpg" alt="产品3" />
<!-- ... 100 张图片 ... -->
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 首屏加载时间长
- 流量浪费

**修复建议**:
1. 使用原生 `loading="lazy"` 属性

2. 使用 Intersection Observer API

3. 提供占位符或骨架屏

---

### 🟡 WEB-PERF-004: 使用 CDN

**规则描述**:
静态资源应该使用 CDN 加速，提高加载速度。

**检查要点**:
- [ ] 静态资源是否使用 CDN
- [ ] 是否使用多个 CDN 域名
- [ ] 是否配置 CDN 缓存

**正例**:
```html
<!-- ✅ 使用 CDN 加载第三方库 -->
<script src="https://cdn.jsdelivr.net/npm/vue@3/dist/vue.global.js"></script>
<script src="https://cdn.jsdelivr.net/npm/axios/dist/axios.min.js"></script>

<!-- ✅ 使用 CDN 加载静态资源 -->
<link rel="stylesheet" href="https://cdn.example.com/static/css/main.css">
<script src="https://cdn.example.com/static/js/main.js"></script>
<img src="https://cdn.example.com/static/images/logo.png" alt="Logo">
```

**Webpack 配置 CDN**:
```javascript
// webpack.config.js
module.exports = {
  externals: {
    // ✅ 使用 CDN 加载第三方库
    vue: 'Vue',
    axios: 'axios'
  },

  output: {
    // ✅ 配置 CDN 域名
    publicPath: 'https://cdn.example.com/static/'
  }
}
```

**反例**:
```html
<!-- ❌ 所有资源都从源站加载 -->
<link rel="stylesheet" href="/css/main.css">
<script src="/js/vue.js"></script>
<script src="/js/axios.js"></script>
<script src="/js/main.js"></script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 加载速度慢
- 源站带宽压力大

**修复建议**:
1. 使用 CDN 加载静态资源

2. 使用多个 CDN 域名（突破浏览器并发限制）

3. 配置 CDN 缓存策略

---

### 🟡 WEB-PERF-005: 减少 HTTP 请求

**规则描述**:
减少 HTTP 请求数量，提高页面加载速度。

**检查要点**:
- [ ] 是否合并 CSS/JavaScript 文件
- [ ] 是否使用雪碧图（CSS Sprites）
- [ ] 是否使用 Data URI 或 SVG
- [ ] 是否使用 HTTP/2 多路复用

**正例（合并文件）**:
```html
<!-- ✅ 合并 CSS 文件 -->
<link rel="stylesheet" href="all.min.css">

<!-- ✅ 合并 JavaScript 文件 -->
<script src="all.min.js"></script>
```

**使用雪碧图的正例**:
```css
/* ✅ 使用雪碧图 */
.icon {
  background-image: url('sprites.png');
  background-repeat: no-repeat;
}

.icon-home {
  background-position: 0 0;
  width: 32px;
  height: 32px;
}

.icon-user {
  background-position: -32px 0;
  width: 32px;
  height: 32px;
}
```

**使用 SVG 的正例**:
```html
<!-- ✅ 使用 SVG 代替多个图片 -->
<svg width="32" height="32">
  <use xlink:href="#icon-home"></use>
</svg>

<svg style="display: none;">
  <symbol id="icon-home" viewBox="0 0 32 32">
    <path d="M16 2L2 14h4v14h8v-8h4v8h8V14h4z"/>
  </symbol>
</svg>
```

**反例**:
```html
<!-- ❌ 引入多个 CSS 文件 -->
<link rel="stylesheet" href="reset.css">
<link rel="stylesheet" href="common.css">
<link rel="stylesheet" href="layout.css">
<link rel="stylesheet" href="components.css">
<link rel="stylesheet" href="pages.css">

<!-- ❌ 引入多个 JavaScript 文件 -->
<script src="utils.js"></script>
<script src="api.js"></script>
<script src="components.js"></script>
<script src="pages.js"></script>

<!-- ❌ 使用多个小图片 -->
<img src="icon-home.png" alt="Home">
<img src="icon-user.png" alt="User">
<img src="icon-settings.png" alt="Settings">
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- HTTP 请求过多，加载时间长
- 服务器压力大

**修复建议**:
1. 合并 CSS/JavaScript 文件

2. 使用雪碧图或 SVG

3. 使用 Data URI（小图片）

4. 启用 HTTP/2 多路复用

---

### 🟡 WEB-PERF-006: 使用缓存

**规则描述**:
合理使用浏览器缓存和 HTTP 缓存，减少重复请求。

**检查要点**:
- [ ] 是否配置 HTTP 缓存头
- [ ] 是否使用版本号或哈希值
- [ ] 是否使用 Service Worker

**正例（Nginx 配置缓存）**:
```nginx
# ✅ 配置静态资源缓存
location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
  expires 1y;
  add_header Cache-Control "public, immutable";
}

# ✅ HTML 不缓存
location ~* \.html$ {
  expires -1;
  add_header Cache-Control "no-cache, no-store, must-revalidate";
}
```

**使用版本号的正例**:
```html
<!-- ✅ 使用版本号或哈希值 -->
<link rel="stylesheet" href="main.css?v=1.0.0">
<script src="main.js?v=1.0.0"></script>

<!-- ✅ 使用哈希值 -->
<link rel="stylesheet" href="main.a1b2c3d4.css">
<script src="main.e5f6g7h8.js"></script>
```

**使用 Service Worker 的正例**:
```javascript
// service-worker.js
// ✅ 缓存静态资源
self.addEventListener('install', event => {
  event.waitUntil(
    caches.open('v1').then(cache => {
      return cache.addAll([
        '/',
        '/css/main.css',
        '/js/main.js',
        '/images/logo.png'
      ])
    })
  )
})

// ✅ 从缓存返回资源
self.addEventListener('fetch', event => {
  event.respondWith(
    caches.match(event.request).then(response => {
      return response || fetch(event.request)
    })
  )
})
```

**反例**:
```nginx
# ❌ 未配置缓存
location / {
  root /var/www/html;
}
```

```html
<!-- ❌ 未使用版本号 -->
<link rel="stylesheet" href="main.css">
<script src="main.js"></script>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 重复请求资源
- 加载时间长

**修复建议**:
1. 配置 HTTP 缓存头

2. 使用版本号或哈希值

3. 使用 Service Worker 缓存

---

### 🟡 WEB-PERF-007: 避免阻塞渲染

**规则描述**:
避免 CSS 和 JavaScript 阻塞页面渲染。

**检查要点**:
- [ ] CSS 是否放在 `<head>` 中
- [ ] JavaScript 是否使用 `defer` 或 `async`
- [ ] 是否内联关键 CSS

**正例**:
```html
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>避免阻塞渲染</title>

  <!-- ✅ 内联关键 CSS -->
  <style>
    body { margin: 0; padding: 0; }
    .header { height: 60px; background: #333; }
  </style>

  <!-- ✅ 非关键 CSS 异步加载 -->
  <link rel="preload" href="style.css" as="style" onload="this.onload=null;this.rel='stylesheet'">
  <noscript><link rel="stylesheet" href="style.css"></noscript>
</head>
<body>
  <div class="header">Header</div>
  <div class="content">Content</div>

  <!-- ✅ 使用 defer 延迟执行 -->
  <script defer src="main.js"></script>

  <!-- ✅ 使用 async 异步加载 -->
  <script async src="analytics.js"></script>
</body>
</html>
```

**反例**:
```html
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>阻塞渲染示例</title>

  <!-- ❌ 引入大量 CSS 文件 -->
  <link rel="stylesheet" href="bootstrap.css">
  <link rel="stylesheet" href="font-awesome.css">
  <link rel="stylesheet" href="style.css">

  <!-- ❌ 阻塞渲染的 JavaScript -->
  <script src="jquery.js"></script>
  <script src="main.js"></script>
</head>
<body>
  <div class="header">Header</div>
  <div class="content">Content</div>
</body>
</html>
```

**严重级别**: 🟡 Suggestion

**影响范围**:
- 页面渲染被阻塞
- 白屏时间长

**修复建议**:
1. CSS 放在 `<head>` 中

2. JavaScript 使用 `defer` 或 `async`

3. 内联关键 CSS

4. 异步加载非关键 CSS

---

### 🟢 WEB-PERF-008: 性能监控

**规则描述**:
使用性能监控工具，持续监控和优化性能。

**检查要点**:
- [ ] 是否使用性能监控工具
- [ ] 是否监控首屏加载时间
- [ ] 是否监控 Core Web Vitals

**正例（使用 Performance API）**:
```javascript
// ✅ 监控首屏加载时间
window.addEventListener('load', () => {
  const perfData = performance.timing
  const pageLoadTime = perfData.loadEventEnd - perfData.navigationStart
  const domReadyTime = perfData.domContentLoadedEventEnd - perfData.navigationStart
  const firstPaintTime = perfData.responseEnd - perfData.fetchStart

  console.log('页面加载时间:', pageLoadTime, 'ms')
  console.log('DOM Ready 时间:', domReadyTime, 'ms')
  console.log('首屏渲染时间:', firstPaintTime, 'ms')

  // ✅ 上报性能数据
  fetch('/api/performance', {
    method: 'POST',
    body: JSON.stringify({
      pageLoadTime,
      domReadyTime,
      firstPaintTime
    })
  })
})

// ✅ 监控 Core Web Vitals
import { getLCP, getFID, getCLS } from 'web-vitals'

getLCP(console.log)  // Largest Contentful Paint
getFID(console.log)  // First Input Delay
getCLS(console.log)  // Cumulative Layout Shift
```

**使用 Lighthouse 的正例**:
```bash
# ✅ 使用 Lighthouse 检测性能
lighthouse https://example.com --output html --output-path ./report.html
```

**严重级别**: 🟢 Nice to Have

**影响范围**:
- 无法发现性能问题
- 无法持续优化

**修复建议**:
1. 使用 Performance API 监控性能

2. 使用 Lighthouse 定期检测

3. 监控 Core Web Vitals

4. 使用第三方性能监控工具（如 Google Analytics）

---

## 总结

| 规则编号 | 规则名称 | 严重级别 |
|---------|---------|---------|
| WEB-PERF-001 | 首屏优化 | 🔴 Critical |
| WEB-PERF-002 | 资源压缩 | 🔴 Critical |
| WEB-PERF-003 | 图片懒加载 | 🟡 Suggestion |
| WEB-PERF-004 | 使用 CDN | 🟡 Suggestion |
| WEB-PERF-005 | 减少 HTTP 请求 | 🟡 Suggestion |
| WEB-PERF-006 | 使用缓存 | 🟡 Suggestion |
| WEB-PERF-007 | 避免阻塞渲染 | 🟡 Suggestion |
| WEB-PERF-008 | 性能监控 | 🟢 Nice to Have |

**严重级别统计**:
- 🔴 Critical: 2 条
- 🟡 Suggestion: 5 条
- 🟢 Nice to Have: 1 条

**性能优化总结**:
1. **首屏优化**: 骨架屏、代码分割、懒加载
2. **资源压缩**: Minify、Gzip、WebP
3. **图片懒加载**: `loading="lazy"`、Intersection Observer
4. **使用 CDN**: 加速静态资源加载
5. **减少请求**: 合并文件、雪碧图、SVG
6. **使用缓存**: HTTP 缓存、Service Worker
7. **避免阻塞**: `defer`、`async`、内联关键 CSS
8. **性能监控**: Performance API、Lighthouse、Core Web Vitals

**参考文档**:
- Web.dev 性能指南: https://web.dev/performance/
- Core Web Vitals: https://web.dev/vitals/
- 公司内部 HTML+JS+CSS 开发规范: https://kb.example.com/page/2747375987
