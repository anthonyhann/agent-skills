# Rust 生产排障方法论（现场采集手册）

> 配套 SKILL.md（rust-production）使用。生产假死/内存异常时按本文执行。
> 来源：gbsync 三起生产事故复盘，原文见 gbsync 仓库 `docs/playbook/rust-production-incidents.md`。

## 1. 现场优先：重启前抓证据

假死/异常的现场在重启后永远消失。**采集顺序按破坏性递增**：

```
docker stats / docker top          → CPU 0%（冻结）vs 100%（忙循环）
/proc/<pid>/task/*/stack           → 内核栈：线程堵在哪个 syscall（无需 gdb）
ss -tnp | grep <pid>               → TCP 半开（ESTABLISHED + 队列堆积）
kill -USR1 <pid>                   → 进程自诊断（需提前实现 handler）
gdb -p <pid> -batch -ex 'thread apply all bt'  → 全线程用户态堆栈（定论）
```

## 2. 容器 PID 1 ≠ 业务进程

入口链通常是 `tini → entrypoint.sh → gosu → 业务进程`：直接抓 PID 1 抓到的是 tini 的「1 线程 sleeping」，白忙一场。**永远先 `docker top` 按进程名定位真实 PID**。同理：`kill -USR1 1` 发给 tini 无人处理。

## 3. 周期信号齐停 = 进程级冻结

把进程想象成一组周期信号源（如 flush 5s、metrics export 10s、快照 60s、配置下发 30s）：

- **全部齐停（且分属不同线程模型：tokio task + std 线程）** → 进程级问题（runtime 耗尽 / 全局锁 / CPU 饥饿 / SIGSTOP），别再查单点；
- **单一信号停** → 该链路问题（如只有 binlog 停 = binlog 链路）。

## 4. futex_wait 的读法

全线程堵 `futex_wait` 时先分类：

- tokio worker `park_condvar` / blocking pool `wait_timeout` → **正常 idle**；
- `raw_rwlock::lock_shared_slow` / `lock_exclusive_slow` → **堵锁**，堆栈里锁地址（self=0x...）相同的线程就是同一冲突域；
- 找齐「等这把锁的全部线程」后，**持有者必在其中或已消失**——写者堆栈出现 `wait_for_readers` 是「写者已占位、在等读者释放」的铁证。

## 5. gdb 在生产的前提

- 镜像内置 `gdb binutils procps`；
- release 保留符号表（`strip = false`、`debug = true`，代价几十 MB，换生产可调试性）；
- 容器需 `cap_add: SYS_PTRACE` 才能容器内 attach，否则用宿主机 gdb attach 宿主机 PID。

## 6. 日志纪律

- **运行期日志必须单一出口**（tracing → 文件），`println!/eprintln!` 会与 docker logs 分散，panic 前的关键 error 可能落在只看文件的人漏掉的地方；
- `log` crate 的依赖库日志要 `tracing_log::LogTracer` 桥接，否则静默丢失；
- `non_blocking` appender 满了**静默丢弃**——日志突然中断也可能是被丢，不只是线程死了；
- 线程级心跳（每 60s 一条）让「哪类线程先停」在日志里直接可判。

---

## 事故案例速查

### 案例一：跳板机实例重连假死

- **现象**：只有经跳板机（SSH port-forward）连 MySQL 的实例反复假死；binlog 停读，但进程活着。
- **根因**：跳板机清理连接映射时静默丢包（不发 RST/FIN），客户端 TCP 半开；重连路径上的 `stream.close().await` 无超时，对端不 ACK FIN 时永久挂起，主循环卡死。
- **修复**：底层 API（`PacketChannel::close`）内建超时，所有调用点自动受益；调用点再加超时双保险。
- **对应红线**：R1、R2。

### 案例二：全局 RwLock 全进程假死

- **现象**：metrics 接口无响应，全部周期信号同一 5 秒窗口齐停，容器 CPU 0%。
- **根因**：全局 `parking_lot::RwLock` 保护 metrics，每条事件 write 一次（高频）+ 定时 write + 连续 read；写者优先且 `lock_shared` 不可重入，特定时序写者 `wait_for_readers` 与读者互等，锁永久卡死；SIGUSR1 自诊断共享同一把锁，现场零输出。
- **修复**：MetricsCollector 全部字段原子化，`get_cluster_metrics` 无锁。
- **对应红线**：R3、R4、R5。

### 案例三：容器内存持续上涨

- **现象**：RSS 数小时持续上涨，但业务指标全部正常（buffer 不膨胀、flush 定时正常）。
- **根因**：musl 静态链接默认分配器碎片——海量大小不均的临时分配/释放，musl malloc 归还策略差，RSS 单调上涨；存活对象稳定，不是泄漏。
- **修复**：全局分配器换 mimalloc（3 行改动），RSS 几小时内企稳。
- **对应红线**：R7。
