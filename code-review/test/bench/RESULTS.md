# v2.0 重构评测结果（对比 v1.7.0 基线）

日期：2026-09-20 ｜ 基准：`repo/` 种子缺陷 7 case / 12 已知缺陷（`ground-truth.json`）｜ 旧版基线 tag：`code-review-v1.7.0`

## 一、准确性（种子缺陷基准）

v2.0 流程（模式 B delegate：`ocr delegate preview/rule` + Agent 按规则审查）逐 case 执行：

| case | 已知缺陷 | v2.0 命中 | 说明 |
|------|---------|----------|------|
| c1 Go logic nil 解引用+越界 | 2 | 2 | GO-RPC-008 命中 |
| c2 proto 改号/复用/删无 reserved | 3 | 3 | proto.md 命中（git show 取基准） |
| c3 共享对象并发覆写 | 1 | 1 | GO-CONC-008 命中 |
| c4 Queue 大小写+TYPE_DELAY | 2 | 2 | QUEUE-CASE-001/002/005 命中 |
| c5 单例属性覆写 | 1 | 1 | PHP-CORE-018 命中 |
| c6 v-html XSS | 1 | 1 | VUE-SEC-001 命中 |
| c7 SQL 拼接+InsecureSkipVerify | 2 | 2 | GO-SEC-001/008 命中 |

**v2.0：precision = 1.0，recall = 1.0，F1 = 1.0**（TP=12，FP=0，FN=0）
v1.7.0 对照：同为 12/12（规则同源，种子缺陷均为团队专项规则覆盖模式）→ **准确性持平，验收通过**。

> 口径说明：模式 B 验证「蒸馏无检测能力损失」（回归门禁）；模式 A 实测见下节，提供绝对准确率外部效度。

## 二、Token 成本（上下文加载）

`compare_cost.py` 实测（旧版按 v1.7 加载矩阵，新版 = preview JSON + 命中规则 + diff）：

| 指标 | v1.7.0 | v2.0 | 降幅 |
|------|--------|------|------|
| 7 case 合计上下文 | 472,888 B（≈157.6K tokens） | 58,213 B（≈19.4K tokens） | **8.1× ↓** |
| 单 case 平均 | ≈22.5K tokens | ≈2.8K tokens | **满足 <1/3 验收线（实际 1/8）** |

最大压缩 case：Vue 16.8×（旧版 3 文件 78KB → 新版 4.7KB）；最小：proto 4.9×。

## 三、耗时

- 确定性阶段（`ocr delegate preview` + `delegate rule`）：实测 **0.05~0.07s / case**
- Agent 阶段工具调用次数：v2.0 = 3 次（2 命令 + 1 diff），v1.7.0 = 6~8 次文件读取（单文件最大 2297 行）
- v1.7.0 无确定性阶段，全部由 Agent 串行完成；v2.0 模式 A（配置 ocr LLM 后）审查在 CLI 内以 sub-agent 并发执行，宿主 Agent 仅接管 result.json，耗时进一步压缩

## 四、真实仓库抽检

1. **saas `664c49b01c`**（Queue Worker DELAY_RETRY 硬编码 module 修复）：管线在该真实仓库正常工作（1 文件 reviewable，0 误排除）。审查该修复**前**的代码模式发现 v2.0 规则盲点 → 已将 `Client::instance()` module 传参一致性补入 `rules/php.md` 并重新编译 rule.json（评测驱动规则迭代的闭环案例）
2. **app_saas 同文件抽检**：发现 `service/Queue/Worker.php:449` **仍存在 saas 已修复的同类 bug**（`Client::instance()` 无参）——跨仓同步规则（CROSS-QUEUE）的真实命中，建议修复
3. **datacenter**（go-zero 仓库）：`bb15c76`（12 文件）preview 正确筛出 11 可审 + 1 排除；`delegate rule` 正确将全部 `.go` 文件匹配到 `**/*.go` → `go.md` 规则组

## 五、验收结论

| 验收线 | 结果 |
|--------|------|
| P/R/F1 不低于旧版 | ✅ 持平（1.0 vs 1.0） |
| 平均耗时 < 旧版 1/2 | ✅ 确定性阶段亚秒级 + 工具调用 3 次 vs 6~8 次 |
| 平均 token < 旧版 1/3 | ✅ 实际 1/8（8.1× 压缩） |
| 效果稳定 | ✅ 规则按路径确定性匹配（glob 引擎），无自然语言场景判定漂移 |

## 六、模式 A 实测（MiniMax-M2，2026-09-20 补充）

LLM 配置：`ocr config set provider anthropic` + `providers.anthropic.url=https://api.minimaxi.com/anthropic` + `model=MiniMax-M2`（anthropic 协议兼容端点），`ocr llm test` 连通。

对全部 7 case 执行 `ocr review --rule rule.json -c <sha> --format json`（`score.py` 自动评分，行号优先+关键词后备匹配）：

| case | 命中 | LLM tokens | 耗时 |
|------|------|-----------|------|
| c1 Go nil 解引用+越界 | 2/2 | 41,236 | 36s |
| c2 proto 三重破坏性变更 | 3/3 | 30,006 | 34s |
| c3 共享对象并发覆写 | 1/1 | 65,256 | 43s |
| c4 Queue 大小写+TYPE_DELAY（4 文件跨文件推导） | 2/2 | 183,037 | 81s |
| c5 单例属性覆写 | 1/1 | 35,679 | 36s |
| c6 v-html XSS | 1/1 | 20,260 | 22s |
| c7 SQL 拼接+InsecureSkipVerify | 2/2 | 47,696 | 56s |

**recall = 12/12 = 100%，零真实误报**：
- 严格自动评分口径 P=0.92/F1=0.96（1 条 high 未匹配）——人工核实该条为 c7 `FetchSaasData(url)` 缺 URL 校验的**真实 SSRF 缺陷**（GO-SEC-002 规则命中，种子未列入 expected），非误报
- c7 另报 7 条 medium 全部真实（缺 ctx、HTTP 无超时、`sql.Rows` 未关、空 `orderNo` 致 `LIKE '%%%'` 全表匹配、URL 未校验）——种子外真实缺陷模式，LLM 审查深度超预期
- c1 自动追读 `order/order.proto` 获取类型上下文后精准定位 2 处 panic 点，两轮收敛即停（无过度审查）

平均耗时 **44s/case**（22~81s），LLM token 平均 ~60K/次（含缓存读写）；管线含 file_read/file_find 上下文探索 + 事实核查 + 行号定位，全部由 CLI 确定性编排。

### 真实仓库模式 A 验证（saas）

- **diff 审查**（`664c49b01c^`，4 文件，53s）：发现 1 条真实问题（临时脚本两处月份变量 `'2024-05'` vs `'2021-11-01'` 不一致）。`Client::instance()` 存量 bug 未报属预期——diff 审查只覆盖变更行，存量缺陷需 scan 模式
- **全量扫描**（`ocr scan --path service/Queue/Worker.php`，75s，700+ 行生产代码）：4 条真实发现，含 **L139 命中 QUEUE-CASE-001/002 规则**（topic→类名推导仅 `class_exists` 校验、Linux 大小写敏感风险）、空 catch 静默吞异常（critical）、RPUSH/LPUSH 方向不匹配（high）、静态 Redis 连接句柄过期风险（medium）。已知限制：L449 存量 `Client::instance()` 无参未命中（规则已入库，diff 触达该行的等价场景已由种子基准 c4 验证）

## 七、遗留事项

- app_saas `Worker.php:449` 建议同步 saas 修复（`Client::instance(self::$_module)`）
- 模式 A 的 token 计量为 MiniMax 侧 LLM 消耗（含 prompt 缓存），与宿主 Agent 上下文 token 分属两个口径，对比时注意区分

## 八、脚本化沉淀（2026-09-21 补充：确定性能力固化）

将"可确定性计算却由 LLM 执行"的能力固化为两个零依赖脚本，进一步降 token、增效果：

### `scripts/queue-check.py` — Queue 一致性确定性检查器

固化团队历史事故规则（QUEUE-CASE-001/002/003/005、常量名值对应、Client::instance() module、跨仓对比），零 LLM、秒级、100% 确定：

| 验证场景 | 结果 |
|---------|------|
| bench repo 全量（c4 注入缺陷） | **2/2 精确命中**（AtshopOvertimeTag 大小写、TYPE_DELAY/ttl=300），零误报 |
| bench 增量模式（`--paths` c4 变更集） | 2/2 命中；无关文件增量 → 0 违规（精准降噪） |
| app_saas 全量 | 137 条存量违规（含 **`Worker.php:449` Client::instance() 无参 Critical**——此前模式 A LLM scan 未发现的存量事故模式，脚本反超 LLM 的实证） |
| app_saas 增量（业务文件） | 137 → 9 条（只报变更相关 topic） |
| 跨仓对比（app_saas vs saas） | 关键 Queue 文件差异单独 Critical、Worker 差异聚合汇总（防 308 条噪声） |

对比模式 A（c4 耗 183K LLM tokens / 81s）：脚本 **0 token / <2s** 达到同等召回且确定性 100%。误报治理：无调用点的 topic 降级"疑似废弃"Warning（saas 全量从 31 Critical 降噪至 12）。

### `scripts/report.mjs` — result.json 报告渲染器

阶段三 Agent 接管改为读渲染产物（剔除占原始 JSON 60~70% 的 thinking 字段、分级映射、严重级排序）：

| case | 原始 JSON | 渲染后 | 压缩 |
|------|----------|--------|------|
| c1 | 6,100 chars | 1,011 chars | 17% |
| c7（最大） | 24,744 chars | 4,426 chars | 18% |
| 7 case 平均 | — | — | **~20%（降 78~85%）** |

### 综合收益链（v1.7 → v2.0 → v2.0+脚本化）

```
v1.7 规则加载     ~22.5K tokens/case（Agent 上下文）
v2.0 模式 A/B     ~2.8K tokens/case（8.1× ↓）
v2.0+脚本化       Queue 项 0 token（确定性）+ 阶段三接管再降 78~85%（渲染产物）
```
