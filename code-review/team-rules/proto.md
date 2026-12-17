#### 团队 Protobuf 审查规则（wire 兼容优先）

> 精准优先于召回：只报告你确信是真缺陷的问题，上下文不清晰时保持沉默，误报比漏报更损害信任。安全与正确性问题为阻塞级，风格建议为非阻塞。
> **比对基准必须是旧版 .proto**（可用 `git show <base>:<proto路径>` 获取基准），只看新版无法判定破坏性变更；无基准时先索取，不下兼容性结论。

#### 字段编号与 wire 兼容（GO-RPC-001~003）
- 已发布字段的编号（tag）一经上线即永久契约：禁止改号、禁止将已删除字段的编号分配给新字段、禁止使用 19000~19999 保留段编号。注意：只调整字段声明顺序但连带改了编号同样违规
- 删除或重命名字段必须同时 `reserved <编号>;` 与 `reserved "字段名";` 双占位，只占其一不完整。优先建议 `[deprecated = true]` 过渡而非物理删除
- 已发布字段禁止 wire 不兼容类型变更：数值型 ↔ string/bytes 互改、singular ↔ repeated 互改、int32 → uint32/sint32（负数语义不兼容）
- int32 ↔ int64 等取值范围安全的 varint 家族内部互转属兼容变更，勿误报
- 类型变更的正确演进姿势：新增新字段 + 旧字段标 deprecated + reserved，而非原地改类型

#### enum 契约（GO-RPC-004）
- 已有 enum 值禁止删除或修改整数值；新增值禁止复用已有整数、禁止插入到已有数值区间的中间
- proto3 首值必须为 0 值 `XXX_UNSPECIFIED`；调用方需对未知 enum 值有兜底（落 UNSPECIFIED 分支），否则新增 enum 值也会让旧调用方出错
- 在末尾追加新编号的 enum 值属兼容变更，勿报

#### service 与包契约（GO-RPC-005/006）
- RPC method 名 + request/response 类型构成调用契约：禁止删除、重命名、整体替换消息类型、unary ↔ stream 互改（旧调用方直接 method not found）。协议升级正确姿势：新增 `XxxV2` method，旧 method 标 deprecated 保留兼容窗口
- `package`、service 名、`option go_package` 变更会连锁打断路由与所有下游编译，禁止随意变更；确需重构走灰度双跑 + 调用方迁移完成后再下线

#### 生成代码一致性
- 同 PR 中 `.proto` 与 `*.pb.go` 必须同步变更；`*.pb.go` 出现手改痕迹（绕过生成器的逻辑修改）= 违规

#### 入参消费证据（GO-RPC-009）
- diff 新增 request 字段，同 PR 的 logic 必须存在消费证据（直读 `in.Xxx` / getter `in.GetXxx()` / 传入 model 且 model 实际使用）；无消费证据 = Warning「契约冗余疑似」，报字段名与所属 message
- 上游持续填充（diff 或调用方代码可证）但 logic 忽略且字段未标 `[deprecated]` = Warning；上游填空值 + 服务端不读 = 双向死字段，建议清理（删除/改字段动作归 GO-RPC-001~005 兼容性裁决，本规则只报事实不动契约）
- copier 把 Request 拷入 model 时逐字段核对同名列（联动 GO-COPY-001 死传递判定）
- 被注释掉的入参过滤逻辑（如 `// if in.SystemFlag != 0 { ... }`）= Warning：口径未收敛，要求本 PR 内裁决恢复或删除，不留悬案
- 豁免：response 字段（由下游消费）、带 `[deprecated]` 或注释说明去向的预留字段

#### 明确不报
- 纯新增字段（使用全新编号）、末尾追加 enum 值、注释与文档变更、声明处的拼写修正（兼容性维度勿报；消费证据维度归 GO-RPC-009）
