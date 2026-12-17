# app_saas / saas Queue 跨项目同步检查清单

## 目标

针对 `app_saas` 审查场景，确保队列关键链路与 `saas` 同步，避免“单边修复、另一侧遗漏”导致线上消费异常。

---

## CROSS-QUEUE-001: 关键文件同路径比对

**严重级别**: 🔴 Critical

**检查要点**:
- 对以下文件执行同路径差异比对:
  - `service/Queue/Client.php`
  - `service/Queue/Worker.php`
  - `service/Queue/Worker/**`
  - `conf/*Queue.php`
  - `application/library/QueueTopic.php`
- 以 `saas` 侧为基准，识别 app_saas 缺失逻辑。

---

## CROSS-QUEUE-002: Topic/Action 双向一致性

**严重级别**: 🔴 Critical

**检查要点**:
- 两侧 `QueueTopic` 常量名称和值一致；
- 两侧 `conf/*Queue.php` TOPICS 注册一致；
- 变更 topic 的 actions 在两侧都完成声明。

---

## CROSS-QUEUE-003: Worker 文件命名与大小写一致性

**严重级别**: 🔴 Critical

**检查要点**:
- 针对新增/修改 topic，校验两侧 Worker 文件名大小写一致；
- 校验 namespace/class/filename 三者一致；
- 重点识别 Linux 大小写敏感风险。

---

## 报告输出模板

```markdown
## 🔀 跨项目交叉校验 (Queue 专项)

- 文件: `service/Queue/Worker/Delivery/AtshopOvertimeTag.php`
- saas: `AtshopOvertimeTag.php`
- app_saas: `AtshopOverTimeTag.php`
- 结论: 🔴 Critical（大小写不一致，Linux 存在 class_exists 失败风险）
```

