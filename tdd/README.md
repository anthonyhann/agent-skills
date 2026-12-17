# tdd

## 简介

TDD（测试驱动开发）skill：red→green 循环的纪律参照——好测试定义、seam 确认、三类反模式、循环规则与固化输出模板。输入为 AC 清单 / PRD / 技术设计接口契约（先于实现存在）。

> 本 README 仅作入口索引。触发词、路由边界、循环规则、反模式、输出模板均以 [SKILL.md](SKILL.md) 为唯一维护处，不在此重复。

## 使用场景

- 新功能开发：手握 AC 清单 / PRD / 接口契约（先于实现存在），按验收标准逐条驱动实现
- 测试纪律咨询：好/坏测试判断、seam 选择、mock 判据、反模式识别
- 不适用边界（判定规则见 SKILL.md「输入与路由」）：存量代码补测试、存量 bug 回归测试、本地 e2e 对账

## 快速开始

1. 触发：发送 `/tdd` + AC 清单（或 PRD 链接 / 接口契约）。
2. Phase 1：确认 seam 清单（SKILL.md 模板 A），未经确认的 seam 上不写测试。
3. Phase 2：逐条 AC 走 red→green——失败测试 → 最小实现 → 绿，一次一片。
4. Phase 3：收尾核对 AC 覆盖，交付接口签名清单（模板 C）。
5. 测试运行命令按语言引用 unit-test-gen 语言包 manifest（不可达时按 SKILL.md fallback 降级）。

## 结构

- [SKILL.md](SKILL.md) — 输入路由、三阶段流程、反模式、输出模板、异常处理（唯一维护处）
- [references/tests.md](references/tests.md) — 好/坏测试对照示例（按需加载）
- [references/mocking.md](references/mocking.md) — mock 判据与可 mock 性设计（按需加载）
- [scripts/run-agent.sh](scripts/run-agent.sh) — skill-up 评测用的运行脚本（默认调用 Claude Code 命令行）
- [test-prompts.json](test-prompts.json) — 评测测试用例（本地，不入库）

