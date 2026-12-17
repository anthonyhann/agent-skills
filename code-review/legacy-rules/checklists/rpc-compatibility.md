# RPC 接口向下兼容性专项检查清单

## 目标

用于审查 protobuf（.proto / .pb.go）+ go-zero RPC 接口变更的向下兼容性，逐项拦截会导致**上线后跨版本反序列化错乱、调用方 method not found、服务端 nil panic** 的破坏性变更。配合 `rules/golang/rpc-compatibility.md`（GO-RPC-001~009）使用。

> **比对基准**: 兼容性判断必须以旧版本 .proto / 已发布接口为基准。无基准时，先向用户索取旧定义或 `git show <base>:<proto路径>`。

---

## RPC-COMPAT-001: 字段编号 (tag number) 一致性

**严重级别**: 🔴 Critical

**检查要点**:
- [ ] 已发布字段的编号未被修改
- [ ] 没有把已删除字段的编号复用给新字段
- [ ] 新增字段使用全新、未占用的编号
- [ ] 未使用 protobuf 保留段 19000-19999

**对应规则**: GO-RPC-001

---

## RPC-COMPAT-002: reserved 占位完备性

**严重级别**: 🔴 Critical

**检查要点**:
- [ ] 删除字段时同步 `reserved <编号>;`
- [ ] 删除字段时同步 `reserved "<字段名>";`
- [ ] 重命名字段保留了旧编号的 reserved 占位
- [ ] 优先评估 `[deprecated = true]` 而非物理删除

**对应规则**: GO-RPC-002

---

## RPC-COMPAT-003: 字段类型与 enum 兼容性

**严重级别**: 🔴 Critical（类型）/ 🟡 Warning（enum）

**检查要点**:
- [ ] 已发布字段未发生 wire 不兼容类型变更（数值↔字符串、singular↔repeated）
- [ ] 换类型时走"新增字段 + reserve 旧字段"，而非原地改类型
- [ ] enum 已有取值未被删除或改整数值
- [ ] proto3 enum 第一个值为 `XXX_UNSPECIFIED = 0`
- [ ] 调用方对未知 enum 值有兜底分支

**对应规则**: GO-RPC-003、GO-RPC-004

---

## RPC-COMPAT-004: RPC method 与 service/package 稳定性

**严重级别**: 🔴 Critical

**检查要点**:
- [ ] 已发布 RPC method 未被删除或重命名
- [ ] method 的 request/response 消息类型未被替换
- [ ] streaming 语义（unary/stream）未变更
- [ ] proto `package`、service 名、`go_package` 保持稳定
- [ ] 协议升级走 `XxxV2` 新增，旧方法保留兼容窗口

**对应规则**: GO-RPC-005、GO-RPC-006

---

## RPC-COMPAT-005: go-zero logic 层 nil/零值防御（panic 防护）

**严重级别**: 🔴 Critical

**检查要点**:
- [ ] 嵌套 message 指针字段访问前判空，或使用 `GetXxx()` 安全访问器
- [ ] repeated/map 字段取下标前判 `len()`
- [ ] oneof 字段判断激活分支后再使用
- [ ] 新增 request 字段未被设为强制必填（旧调用方零值不被拒）
- [ ] 零值字段提供默认值/降级逻辑

**对应规则**: GO-RPC-007、GO-RPC-008

---

## RPC-COMPAT-006: 变更与发布顺序合规

**严重级别**: 🟢 Suggestion

**检查要点**:
- [ ] 发布顺序遵循"服务端先于调用方、先扩展后收缩"
- [ ] 破坏性变更走灰度双跑，新旧并存一个迭代周期
- [ ] 同一次变更未混合新增 + 删除且未拆分发布
- [ ] PR 描述标注本次接口变更的兼容性影响

**对应规则**: GO-RPC-009

---

## RPC-COMPAT-007: 变更触发策略（Diff 模式）

**严重级别**: 🟡 Suggestion

当变更包含以下任意路径时，应自动触发 RPC 兼容性专项扫描：
- `**/*.proto`
- `**/*.pb.go`
- `**/rpc/**`
- RPC 服务端 `**/*logic.go`（go-zero logic 层）

---

## 报告输出模板

```markdown
### 🔴 RPC 接口破坏性变更

- 文件: `order/rpc/pb/order.proto:12`
- 变更类型: 字段编号修改（channel_tag: 2 → 3）
- 旧版定义: `string channel_tag = 2;`
- 新版定义: `string channel_tag = 3;`
- 风险: 跨版本反序列化错位，旧调用方/存量数据字段串值，可能引发下游 panic
- 违反规则: GO-RPC-001 / RPC-COMPAT-001
- 修复建议: 还原编号为 2；如需新增字段使用未占用的新编号

