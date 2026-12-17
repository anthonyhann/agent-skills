---
name: rust-production
description: "Rust 生产服务开发与排障红线 skill，源于三起真实生产事故（跳板机重连假死、全局 RwLock 进程级死锁、musl 分配器内存上涨）的复盘沉淀。贯穿开发→CR→上线→排障四场景：超时治理（覆盖 close/shutdown、底层 API 自带超时、枚举全部调用点）、锁与共享状态红线（热路径禁全局 sync 锁、简单数值用原子类型、诊断路径零共享锁、parking_lot 不可重入 read 与 guard 不跨 await）、async/sync 边界（spawn_blocking + 外层 timeout）、内存（musl 服务 mimalloc/jemalloc 标配、RSS 自观测、集合有界）、可观测性（线程心跳、日志单一出口 + LogTracer 桥接、SIGUSR1 无锁自诊断、gdb 生产前提）、排障方法论（现场按破坏性递增采集、容器 PID1 陷阱、周期信号齐停=进程级冻结、futex_wait 分类读法）。触发词：rust生产、rust假死、rust死锁、rust内存上涨、rust排障、rust上线检查、rust cr清单、RwLock死锁、parking_lot、tokio卡死、musl内存、mimalloc、jemalloc、生产事故复盘。明确指令：/rust-production（直接触发，按场景路由执行）。NOT for：Go/go-zero 项目（用 go-frame / zero-skills）、通用多语言代码审查（用 code-review）、Rust 语言入门教学。"
version: 1.0.0
author: anthonyhann
tags: [rust, production, incident, checklist, tokio, troubleshooting, code-review]
allowed-tools:
  - Read
  - Grep
  - glob_file_search
---

# Rust 生产服务开发与排障红线（rust-production）

> **定位**：Rust 生产服务的开发红线 + CR/上线前强制清单 + 生产排障方法论。
> **来源**：2026-07 ~ 2026-08 gbsync 三起真实生产事故（跳板机重连假死、全局 RwLock 进程级死锁、musl 分配器内存上涨）的完整复盘，原文见 gbsync 仓库 `docs/playbook/rust-production-incidents.md`。
> **核心价值**：把用生产事故换来的教训前置——编码时守红线，CR/上线前对照清单，出事故时按方法论执行。

---

## 场景路由

| 场景 | 执行内容 |
|------|---------|
| 开发 / 重构 Rust 网络服务 | 遵守下方「核心红线」，任一违反即返工 |
| CR / 上线前 | 逐条对照「CR / 上线前检查清单」，任一不通过即 BLOCK |
| 生产假死 / 内存异常排障 | 按 `references/troubleshooting-playbook.md` 执行 |

## 场景执行流程

### 场景 A：CR / 上线前检查

1. **确认审查范围**：拿到 diff / 目标文件清单；信息不足（如 R8 有界性、R9 心跳无法从片段判断）先向提交人索要，禁止臆测。⚠️ diff 超过 ~1000 行时先向用户确认审查策略（按模块分批 / 只审高危路径）
2. **逐节对照检查清单**：五节逐项标记——✅通过 / ❌违反（记红线 ID + 代码位置 + 证据）/ ❓待确认（列出缺口信息）
3. **[✅检查点] 输出结论表前**：若存在 ❌/❓，先向用户展示初评结果与修复方向，确认无异议后输出正式结论；仅 P1 级问题需放行时，**必须用户明确确认风险**（在结论表标注「P1 风险放行 + 确认人」）
4. **输出结论表**（模板如下）：任一 ❌ → **BLOCK**；仅 ✅/❓ → PASS，但 ❓ 项须列为放行前置条件
5. **BLOCK 时**：对每个 ❌ 给修复方向（对照红线表与「教训」段的机理），开发者修复后**回到步骤 2 复检**，直到全部通过才放行

```text
结论：BLOCK / PASS
| 检查项 | 结果 | 红线 | 证据（文件:行/片段） | 修复方向 |
|--------|------|------|----------------------|----------|
```

### 场景 B：开发 / 重构

1. 按服务类型圈定适用红线：网络服务 → R1-R9 全量；非网络（CLI / 纯计算 / 批处理）→ 仅 R5 / R8 / R9 适用，R1/R2/R6/R7 按实际 IO 情况裁剪
2. 设计阶段逐条对照红线，输出「违反风险 + 规避方案」清单（如：metrics 计数 → 原子类型，连接关闭 → 底层封装内建超时）
3. 编码完成后**必经场景 A 复检**再提测

### 场景 C：生产排障

1. 读 `references/troubleshooting-playbook.md`，按「现场优先」采集顺序执行，每步产物带时间戳落盘
2. **[✅检查点] 侵入性操作前**：`kill -USR1` / `gdb -p` 等侵入动作执行前，向用户确认目标 PID 与操作影响（尤其先确认已避开容器 PID 1 = tini 的陷阱）；**重启前必须向用户确认证据已全部落盘**——现场重启后永远消失
3. 按「周期信号」与「futex_wait 分类」判读证据，输出根因假设排序（附每条假设的验证手段）
4. 定位根因后，映射对应红线给出根治方案（只重启不复盘 = 下次再犯）

---

## 核心红线（任一违反即 BLOCK）

| ID | 规则 | 级别 |
|----|------|------|
| R1 | **超时全覆盖**：所有网络 IO（connect/read/write/**close/shutdown**）必须有超时，包括「看起来不会挂」的；超时动作 = 有限报错/重试，禁止挂起 | P0 |
| R2 | **根治优先**：同类问题枚举**全部**调用点（含依赖 crate 内部路径）；优先让底层 API 自带超时（一处根治），调用点再加双保险 | P0 |
| R3 | **热路径无锁**：每事件/每请求的热路径禁止全局 sync 锁 write；计数/水位/速率等简单数值一律原子类型，不为监控读一致性引入锁 | P0 |
| R4 | **诊断无锁**：健康检查 / SIGUSR1 dump 等诊断路径与主路径**零共享锁** | P0 |
| R5 | **锁纪律**：parking_lot guard 不 Send，禁止跨 `.await` 持有（先取值 drop 锁再 await）；sync 锁内只做内存读写（禁 `.await`/tracing 日志/HTTP/DB/耗时计算）；同函数不对同一把 RwLock 重复 `.read()`（合并为一次快照）；DashMap `iter()` 回调里不写同分片 | P0 |
| R6 | **阻塞隔离**：同步阻塞库（redis-rs、reqwest::blocking、文件 IO）必须 `spawn_blocking`，调用方加外层 `timeout`（blocking 池也会满） | P1 |
| R7 | **分配器标配**：musl 静态链接的生产服务，全局分配器用 mimalloc/jemalloc（标配，非优化项）；进程自观测 RSS（读 `/proc/self/status` 随心跳/指标输出），与业务指标同屏对照 | P1 |
| R8 | **有界原则**：集合类缓存必须有界（CR 必问「这个 map 的 key 会无限增长吗，清理路径在哪」）；unbounded channel/buffer 必须有指标 + 告警阈值 | P1 |
| R9 | **可观测基建**：每个长期存活的线程/task 有心跳或周期日志；运行期日志单一出口（tracing → 文件），依赖库的 `log` crate 日志用 `tracing_log::LogTracer` 桥接；排障基建：镜像内置 gdb/binutils/procps，release 保留符号表（`strip = false`），compose 配 `cap_add: SYS_PTRACE`，现场采集脚本常备 | P1 |

### 红线背后的教训（一句话版）

- **R1**：`TcpStream::shutdown()` 在对端半开（静默丢包、不发 RST/FIN）+ 内核缓冲未排空时**永久 pending**——生产实证，「close 不会挂」是错误假设。跳板机/LB/NAT 等中间设备的行为假设是故障温床，只能靠应用层心跳 + 超时兜底。
- **R2**：修了三处调用点，但 99% 的重连走 crate 内部路径（两处未修）= 主假死路径依然敞开。修了一个调用点 ≠ 修好了。
- **R3/R4**：全局 `parking_lot::RwLock` 写者优先（eventual fairness）且 `lock_shared` 不可重入，特定时序下写者 `wait_for_readers` 与读者互等 = **进程级死锁**；自诊断任务共享同一把锁，出事时一起死、现场零输出。
- **R7**：RSS 涨 ≠ 内存泄漏。musl malloc 碎片让 RSS 只涨不降而存活对象稳定。判定顺序：业务指标对表 → 集合审计 → 分配器，一上来就 review 代码找泄漏大概率浪费时间。
- **并发正确性**：低流量环境的「稳定运行」证明不了并发正确性——三实例中只有流量最大的那个踩中死锁。并发正确性靠设计和压测，不靠观察。

---

## CR / 上线前检查清单

> 规则定义以「核心红线」表为唯一出处，此处仅列检查问题（按红线 ID 对照），逐项标记 ✅/❌/❓。

| 节 | 检查问题 |
|----|---------|
| 超时 | R1：每个网络 IO 调用点（connect/read/write/close/shutdown，含「看起来不会挂」的）都有超时？超时动作是有限报错/重试而非挂起？R2：同类问题已枚举全部调用点（含依赖 crate 内部）？底层 API 是否已自带超时？ |
| async/sync 边界 | R6：同步阻塞库（redis-rs、reqwest::blocking、文件 IO）走 `spawn_blocking` 且调用方有外层 `timeout`？R5：parking_lot guard 未跨 `.await`（先取值 drop 锁再 await）？sync 锁内只有内存读写？ |
| 锁与共享状态 | R3：计数/水位/速率等简单数值用原子类型？热路径无全局 sync 锁 write？R5：同函数对同一 RwLock 不重复 `.read()`？DashMap `iter()` 回调不写同分片？R4：诊断/健康检查路径与主路径零共享锁？ |
| 内存 | R7：musl 服务分配器为 mimalloc/jemalloc？进程自观测 RSS 且与业务指标同屏对照？R8：集合缓存有界（key 会无限增长吗，清理路径在哪）？unbounded channel/buffer 有指标 + 告警阈值？ |
| 可观测性 | R9：线程/task 有心跳？日志单一出口 + LogTracer 桥接？SIGUSR1 自诊断实现路径无锁？排障基建齐备（镜像 gdb/binutils/procps、保留符号表、SYS_PTRACE、采集脚本常备）？ |

---

## 异常与边界

| # | 场景 | 处理 |
|---|------|------|
| 1 | CR 材料（diff/片段）信息不足以判定 | 标 ❓ 并列出需补充的信息（如集合类型/调用点范围），禁止臆测结论 |
| 2 | 非 musl 部署（glibc） | R7 分配器不强制，但 RSS 自观测与有界审计仍适用 |
| 3 | 生产镜像无 gdb / 无 SYS_PTRACE | 按 playbook 降级路径：落盘 `/proc` 栈、ss、日志尾部等零侵入产物；并把镜像补齐列为复发预防项 |
