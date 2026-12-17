# Queue 一致性专项检查清单

## 目标

用于识别 `QueueTopic -> conf/*Queue.php -> Worker 类/文件` 映射链路中的不一致问题，重点拦截 Linux 大小写敏感导致的线上故障。

---

## QUEUE-CASE-001: Topic 到 Worker 类名推导一致性

**严重级别**: 🔴 Critical

**检查要点**:
- `topic` 按 `service/Queue/Worker.php` 的推导算法生成 Worker 全限定类名:
  - `$_worker = strtr(str_replace('_', '', ucwords($topic, ':_')), ':', '\\');`
  - `$_worker = "\\Service\\Queue\\Worker\\{$_worker}";`
- 推导结果必须与代码中的类名和命名空间一致。

---

## QUEUE-CASE-002: Worker 文件路径大小写严格一致

**严重级别**: 🔴 Critical

**检查要点**:
- 根据推导类名计算期望文件路径（`service/Queue/Worker/.../*.php`）。
- 文件名大小写必须与类名逐字符一致。
- 禁止 `OverTime` / `Overtime` 这类仅大小写差异的命名。

**风险说明**:
- macOS 默认大小写不敏感，开发环境可能“看起来正常”；
- Linux 大小写敏感，`class_exists` 会失败，Worker 无法启动消费。

---

## QUEUE-CASE-003: QueueTopic、conf/Queue、Worker 三段链路闭环

**严重级别**: 🔴 Critical

**检查要点**:
- `QueueTopic` 中定义的 topic 必须在 `conf/*Queue.php` `TOPICS` 中注册。
- `conf/*Queue.php` 中 topic 必须能映射到真实 Worker 类文件。
- `Client::add()` 使用的 topic/action 必须都可在常量与配置中追踪到。

---

## QUEUE-CASE-004: 变更触发策略（Diff 模式）

**严重级别**: 🟡 Suggestion

当变更包含以下任意路径时，应自动触发 Queue 一致性专项扫描:
- `application/library/QueueTopic.php`
- `conf/*Queue.php`
- `service/Queue/Worker/**`
- `service/Queue/Worker.php`
- `service/Queue/Client.php`

---

## QUEUE-CASE-005: add() 第四参数 $ttl 与 conf/*Queue.php type 配置一致性

**严重级别**: 🔴 Critical

**检查要点**:
- 扫描代码中所有 `\Service\Queue\Client::instance()->add($topic, $action, $data, $ttl)` 调用
- 当 `add()` 第四参数 `$ttl` 有传值（> 0）时,`conf/*Queue.php` 中该 topic 的 `type` **必须**为 `Queue::TYPE_DELAY`
- 当 `add()` 未传 `$ttl` 时,无论 `type` 为 `TYPE_DELAY` 还是 `TYPE_REAL` 均无影响,不强制校验
- 队列类型: `TYPE_DELAY`（延迟队列）、`TYPE_REAL`（实时队列）
- **混合调用**: 同一 topic 存在多次 `add()` 调用且部分传 `$ttl`、部分不传时,按最严格调用判定 — 只要任一调用传了 `$ttl > 0`,`type` 就必须为 `TYPE_DELAY`
- **$ttl 为变量**: 当 `$ttl` 是变量而非字面量时,默认按 `$ttl > 0` 处理,仍要求 `type` 为 `TYPE_DELAY`

**一致性判定矩阵**:

| add() $ttl | conf/*Queue.php type | 判定 |
|------------|---------------------|------|
| 有值 (> 0) | TYPE_DELAY | ✅ 正确 |
| 有值 (> 0) | TYPE_REAL | ❌ Critical（延迟消息不会被消费,队列积压） |
| 未传 / 0 | TYPE_DELAY | ✅ 无影响 |
| 未传 / 0 | TYPE_REAL | ✅ 无影响 |

**风险说明**:
- `$ttl > 0` 但 `type` 为 `TYPE_REAL`: 延迟消息不会被消费,导致队列积压
- 未传 `$ttl` 时,延迟队列和实时队列均无影响,不做强制校验

**检查示例**:

```php
// add() 传了 $ttl=300,期望延迟 300 秒
\Service\Queue\Client::instance()->add(
    QueueTopic::DELIVERY_TRACK_POINTS_CHANNEL,
    QueueTopic::ACTION_DEFAULT,
    $params,
    300
);

// 对应 conf/*Queue.php 必须配置:
QueueTopic::DELIVERY_TRACK_POINTS_CHANNEL => [
    'type'    => Queue::TYPE_DELAY,   // ✅ 必须为 TYPE_DELAY
    'actions' => [QueueTopic::ACTION_DEFAULT],
],
```

---

## 报告输出模板

```markdown
### 🔴 Queue 命名/大小写一致性问题

- topic: `delivery:atshop_overtime_tag`
- 期望类名: `\\Service\\Queue\\Worker\\Delivery\\AtshopOvertimeTag`
- 期望路径: `service/Queue/Worker/Delivery/AtshopOvertimeTag.php`
- 实际结果: 文件不存在/命中大小写不一致文件 `AtshopOverTimeTag.php`
- 风险: Linux 线上环境 class_exists 失败，消息无法消费
```

```markdown
### 🔴 Queue TYPE_DELAY 类型不一致

- topic: `delivery:track_points_channel`
- add() 调用: `add(QueueTopic::DELIVERY_TRACK_POINTS_CHANNEL, ..., $params, 300)` — 传了 $ttl=300
- conf/*Queue.php 配置: `'type' => Queue::TYPE_REAL` — 配置为实时队列
- 期望配置: `'type' => Queue::TYPE_DELAY`
- 风险: 延迟消息不会被消费，导致队列积压
```
