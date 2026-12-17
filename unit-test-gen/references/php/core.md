# PHP 测试规范（语言路由入口）

> 本文件是 PHP 语言测试的**路由入口与框架机制速查**（机制层）。语言检测信号与层级能力以 `references/php/manifest.md` 为唯一权威源（规范见 `common/language-manifest.md`），按测试层级附加 manifest `level_files` 声明的文件；项目级数值（容器名、错误码约定、数据阈值）从项目测试知识包获取（见 `common/knowledge-integration.md`）。

## 层级路由

层级判断优先级与 `--level` 解析见 SKILL.md 入口预检；未指定时按 manifest `levels` 全集。关键词映射：

| 用户关键词                                                                        | 层级 | 附加文件             |
|------------------------------------------------------------------------------|------|------------------|
| 单元测试、unit test、纯逻辑测试                                                         | 第一层 | `unit.md`        |
| 集成测试、integration test、Service/Model 测试、业务链路测试                                | 第二层 | `integration.md` |
| API、接口测试、Controller 测试、HTTP 测试、端到端接口测试（见下方语义区分注） | 第三层（API HTTP 测试，接口级） | `api.md`         |

> **「端到端接口测试」语义区分**（与 `references/common/knowledge-integration.md` §test_level 一致）：用户说「端到端接口测试」且意图是接口级 HTTP 契约验证 → 本 skill 第三层；意图是 request_id 全链路对账 → 转介 `e2e-tester`，不属本 skill。
| 未指定 → 自动判断：工具类/纯计算→第一层；Service/Model/含 DB→第二层；Controller/Action→第三层；不确定→询问用户 | — | 对应文件             |

## 通用规范（PHP-TEST-CORE）

- 框架：PHPUnit（Yaf 项目通常 9.x）；文件 `{ClassName}Test.php`，类 `extends \PHPUnit\Framework\TestCase`（或项目基类），方法 `test{Method}_{Scenario}`（R6）
- 纯逻辑 Mock 用 `createMock`/`createStub`；DataProvider 枚举场景（R12）
- 运行环境（容器/本地、bootstrap 路径、运行命令）来源与消费规则统一见 `common/knowledge-integration.md` §3

## Yaf / QFramework 框架机制速查（机制层）

| 机制 | 一句话说明 | 详见 |
|------|-----------|------|
| BaseModel 单例 | Model 用静态 `$_instances` 管理单例，测试间须反射清空保证隔离 | `unit.md` PHP-TEST-UNIT-002 |
| 多租户注入 | BaseModel 可能自动注入租户 WHERE 条件（如 merchant_id），测试需绕过或正确设置 | `unit.md` / 项目知识包 |
| 模式开关（IS_DEBUGGING 类） | 项目根标记文件触发：覆盖 DB/Redis/应用配置、切换同步/异步分支、改变 `result()` 行为 | 项目知识包 experience |
| `result()` return seam | Controller 输出方法在调试模式下 return 替代 exit，使进程内 API 捕获输出成为可能 | `api.md` |
| Queue 单例 | 队列客户端同为单例，可通过反射注入拦截器，任务捕获到内存 | `integration.md` |
| Yaf Dispatcher 进程内分发 | 不发起真实 HTTP 调用，在进程内模拟完整 Dispatcher 请求（备份/恢复超全局变量 + ob_start 捕获输出） | `api.md` |

> 表中机制的具体开关方式、配置覆盖文件名、影响范围属于**项目级知识**，从项目知识包取值。
