# 贡献指南

感谢你愿意一起把这套 skill 做得更好。

## 三种参与方式

| 你想做什么 | 怎么做 |
| --- | --- |
| 补充规则或评测用例 | 提 PR。规则用 JSON 或 Markdown 写，评测用例放在对应 skill 的 `evals/cases/` |
| 报告误报、漏报或错误 | 用「Bug 反馈」议题模板，附上能复现的文字或文件 |
| 提出新想法 | 用「功能建议」议题模板，说明使用场景 |

## 本地开发

检查脚本只用 Python 标准库，不需要安装任何依赖。

```bash
python3 prd-spec/scripts/prd_lint.py --selftest     # prd-spec 检查脚本自检
bash prd-spec/evals/run.sh                          # prd-spec 回归
python3 security-guard/scripts/security_guard.py --help
```

## 提交改动

提交之前运行上面的检查，确认全部通过。PR 模板里有一份清单，照着勾选就可以。

对新增内容的要求：

- **规则要写清出处或理由**：来自公开资料、测试结果或你的使用经验都可以。
- **只针对写法或行为**：规则描述的是某种写法或行为，不针对使用它的人或群体。
- **不要写入内部信息**：内部系统的名称、地址、真实账号、客户名称和个人路径都不要出现在仓库里，示例数据请使用虚构内容。

## 目录约定

每个 skill 的目录结构保持一致：`SKILL.md` 放规则，`references/` 放参考文档，`templates/` 放输出模板，`evals/` 放评测用例。新增 skill 时沿用这个结构，并在根目录的 README 里补充说明。
