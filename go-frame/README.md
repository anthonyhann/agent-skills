# go-frame

## 简介

go-zero 工程脚手架 Skill，面向 REST API、RPC、Model 与存量接口扩展。调用入口：`/go-frame` 或 `/mgf`。

本 README 只做导航；规范、工作流与验证信息统一查阅 [SKILL.md](SKILL.md)。

## 快速开始

在支持 Skill 的 IDE 中输入 `/go-frame`，提供目标项目、契约和需求；执行路径见以下主入口。

## 主入口

- [范围与证据](SKILL.md#范围与证据)
- [工程规则](SKILL.md#工程规则)
- [工作流路由](SKILL.md#工作流路由)
- [执行闭环](SKILL.md#执行闭环)
- [安全约束](SKILL.md#安全约束)
- [按需资源](SKILL.md#按需资源)
- [安装与依赖](SKILL.md#安装与依赖)
- [验证结果](SKILL.md#验证结果)

## 使用场景与模板导航

| 场景 | 示例与速查 |
|------|-----------|
| 接口契约 | [REST .api](templates/api-spec.md)、[RPC .proto](templates/proto-spec.md)、[Entity](templates/entity.md) |
| 请求链路 | [Handler / Logic](templates/handler.md)、[错误处理](templates/errors.md) |
| 数据访问 | [Model 双文件协作](templates/model.md) |
| 配置与依赖注入 | [Config](templates/config.md)、[YAML](templates/etc-yaml.md)、[ServiceContext](templates/svc-context.md) |
| 缓存与认证 | [Redis 场景](templates/redis.md)、[JWT 生命周期](templates/jwt.md) |
| 测试与交付 | [测试](templates/testing.md)、[服务文档](templates/documentation.md) |
| 命名与惯用法 | [团队命名规范](templates/naming.md)（含缩写基线、存量豁免与 golang-patterns 吸收结论） |
| 工具与排障 | [mcp-zero（Claude Desktop）](templates/mcp-zero-guide.md)、[常见问题](templates/troubleshooting.md) |

## 脚本与评测导航

- [scripts/](scripts/)：工程辅助脚本与本地测试
  - [go_frame.py](scripts/go_frame.py)、[test_go_frame.py](scripts/test_go_frame.py)、[test_templates.py](scripts/test_templates.py)
- [evals/](evals/)：[评测配置](evals/eval.yaml)、[场景用例](evals/cases/)
- [test-prompts.json](test-prompts.json)：测试提示词资源
- [doc/](doc/)：修改版 goctl 模板归档；使用说明见主入口的安装与依赖

## 目录导航

```text
go-frame/
├── SKILL.md          # 主入口
├── README.md         # 导航
├── templates/        # 示例与参数速查（含 entity / redis / jwt / naming）
├── scripts/          # 工程辅助脚本与本地测试
├── evals/            # 评测配置与用例
├── doc/              # goctl 模板归档
└── test-prompts.json # 测试提示词资源
```

## 外部参考

- 团队 goctl 文档（内部文档，未公开）
- [go-zero 官方文档](https://go-zero.dev)
- [zero-skills](https://github.com/zeromicro/zero-skills)
- [ai-context](https://github.com/zeromicro/ai-context)

## License

MIT
