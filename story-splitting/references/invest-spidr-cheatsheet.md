# SPIDR 组合拆分示例集

> 读取时机：Step 3 选维度组合时，如需更多场景参照。
> INVEST 判定标准与违规处理、SPIDR 单维度判定表均以 SKILL.md 为唯一出处，本文件只提供组合拆法示例，不重复判定规则。

## 组合示例

| 场景 | 维度组合 | 拆法 |
|------|---------|------|
| 批量导入商品 | Paths + Data | 上传→校验→入库→回执各一 Story；导入表独立 Data Story |
| 三端商品管理改造 | Interfaces + Paths | 先 API 契约 Story；再按端拆 Paths |
| 库存预警 | Rules + Spike | 预警规则独立 Story；通知通道可行性先 Spike |
| 权限分级 | Interfaces + Rules | 权限 API 先行；各级规则独立 Story |

## 组合排序要点

- 多维命中时按 `Spike > Interfaces > Data > Paths > Rules` 排序（依据与完整规则见 SKILL.md Step 3）。
- Data 与 Interfaces 无强依赖时可并行；Paths 间 blocks 串联；Rules 可被 Paths 依赖。

