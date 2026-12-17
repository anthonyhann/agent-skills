# code-review

团队代码审查工具 v2.1：基于 [open-code-review (OCR)](https://github.com/alibaba/open-code-review) 确定性工程 × Agent 混合驱动，支持 PHP / Golang / 前端（Vue/JS/HTML/CSS）项目的深度质量分析、安全排查、逻辑漏洞与性能问题检测，含 go-zero/QFramework 框架专项、Queue 事故规则、RPC 接口向下兼容性审查、Standards/Spec 双轴审查与知识库上线文档审查。

> 本 README 仅作入口索引。全部流程、初始化、双执行模式、检查点、分级与输出格式均以 [SKILL.md](SKILL.md) 为唯一维护处，不在此重复。

## 快速开始

```text
/cr                                    # 审查工作区变更
/cr --from release --to feat/x         # 分支范围审查
/cr -c abc123                          # 单 commit 审查
/cr service/api/handler/user.go        # 指定文件/目录全量扫描
请审查这个知识库上线文档 https://kb.example.com/collabpage/xxx   # 知识库文档审查（Agent 原生）
对比 app_saas 和 saas 的 queue 配置一致性                     # 跨仓对比（确定性脚本）
```

首次使用会自动引导初始化（ocr CLI 安装 + LLM 配置），详见 SKILL.md「初始化步骤」。

## v2 架构（确定性工程 × Agent 混合驱动）

- **确定性工程**：ocr CLI 六道闸门文件筛选、`rule.json` 按路径精准匹配规则、事实核查、行号定位；`queue-check.py` Queue 专项（零 LLM）；`report.mjs` 报告渲染（thinking 剔除，接管体积降 78~85%）
- **Agent 负责**：结果接管、分级 triage、Critical 核实、报告输出；知识库文档审查保持 Agent 原生流程
- **双执行模式**：模式 A（`ocr review/scan` 全流程驱动）/ 模式 B（`ocr delegate` 降级，Agent 自审）
- **双轴审查**（v2.1+）：Standards 轴（OCR 管线）+ Spec 轴（Agent 原生需求忠实度对照）分区报告
- **评测结论**（`test/bench/RESULTS.md`）：准确性持平 v1.7（P/R/F1 = 1.0），上下文消耗 **8.1× ↓**

## 文件结构

```text
code-review/
├── SKILL.md            # 唯一指令源（Agent 读取入口）⭐
├── README.md           # 本文件（入口索引）
├── USAGE.md            # 使用技巧索引
├── rules/          # 紧凑规则源文件（proto/go/php/vue/web）
├── rule.json           # OCR 规则编译产物 ⭐
├── scripts/            # build-rules / setup-ocr / queue-check / report
├── rules/xuecheng/     # 知识库上线文档审查规则
├── legacy-rules/       # v1.x 规则归档（日常不加载）
├── test/bench/         # 评测基准（种子缺陷仓库 + ground-truth + RESULTS.md）
├── evals/              # skill-up 评测配置
└── test-prompts.json   # 评测测试用例
```

## 规则维护（唯一维护处）

```bash
# 1. 编辑 rules/<语言>.md（保持紧凑风格：触发条件 + 判定链 + 反例排除）
# 2. 重新编译
node scripts/build-rules.mjs
# 3. 验证规则匹配
ocr rules check --rule rule.json <任意目标文件路径>
# 4. 回归（规则变更后必跑）：按 test/bench/run.md 执行，对照 RESULTS.md 确认不回退
```

> 不要直接编辑 `rule.json`（编译产物）。Queue 检查器与报告渲染器的用法：`python3 scripts/queue-check.py -h` / `node scripts/report.mjs <result.json>`。

## 版本摘要

| 版本 | 日期 | 要点 |
|------|------|------|
| **v2.1.0** | 2026-09-20 | **双轴审查 + 坏味道基线**：Standards/Spec 双轴（需求忠实度对照四类发现）、Fowler 12 条 smell 基线编译入 rule.json（仓库规范覆盖基线）、skill-up 评测 case 物化 |
| **v2.0.0** | 2026-09-20 | **OCR 混合驱动重构**：四模式+断点恢复、双执行模式、规则蒸馏 2.4 万行→5 文件百行级（token 8.1×↓，准确性持平）、Queue 专项脚本化（零 LLM）、报告渲染器、种子缺陷评测基准 |
| v1.7.0 | 2026-09-10 | 文档层薄 harness 重构：SSOT 收敛至 SKILL.md |
| v1.6.0 | 2026-05-31 | 新增 Go RPC 接口向下兼容性审查（GO-RPC-001~009） |
| v1.5.x | 2026-04~05 | 并发覆写防护（GO-CONC-008 / PHP-CORE-018）、知识库监控门禁（XUE-OPS-005/006） |
| v1.4.x | 2026-03 | Queue 一致性专项、静态绑定、知识库文档审查 |
| v1.0~1.3 | 2026-02~03 | 双语言初始版本、逻辑漏洞/性能检测 |
