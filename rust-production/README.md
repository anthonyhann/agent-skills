# rust-production

## 简介

Rust 生产服务开发与排障红线 skill。源于三起真实生产事故（跳板机重连假死、全局 RwLock 进程级死锁、musl 分配器内存上涨）的复盘沉淀。

## 使用场景

- 开发 / 重构 Rust 网络服务：遵守核心红线 R1-R9（任一违反即返工）
- CR / 上线前：逐条对照检查清单，任一不通过即 BLOCK
- 生产假死 / 内存异常排障：按排障方法论执行（现场采集、容器 PID1 陷阱、futex_wait 读法）

## 快速开始

- 明确指令：`/rust-production`
- 触发词：rust生产、rust假死、rust死锁、rust内存上涨、rust排障、rust上线检查、RwLock死锁、parking_lot、tokio卡死、musl内存、mimalloc 等

## 内容

- **核心红线 R1-R9**（P0/P1 分级，任一违反即 BLOCK）：超时全覆盖、根治优先、热路径无锁、诊断无锁、锁纪律、阻塞隔离、分配器标配、有界原则、可观测基建
- **CR / 上线前检查清单**：超时 / async-sync 边界 / 锁与共享状态 / 内存 / 可观测性 五节（问题式，按红线 ID 对照）
- **排障方法论**（`references/troubleshooting-playbook.md`）：现场采集顺序、容器 PID1 陷阱、周期信号齐停判定、futex_wait 读法、gdb 生产前提、日志纪律 + 三案例速查

## 来源

gbsync 仓库 `docs/playbook/rust-production-incidents.md`（2026-07 ~ 2026-08 三起生产事故完整复盘）。
