# mcp-zero 使用指南

本文件只提供示例；规范以[工程规则](../SKILL.md#工程规则)为准，项目事实优先于示例。

规则引用：R1/R2/R3/R4/R10；入口见[按需资源](../SKILL.md#按需资源)。本轮不安装、不下载、不执行生成。

## MCP 调用关系

[mcp-zero 仓库](https://github.com/zeromicro/mcp-zero) 是待核实的服务端来源。本轮获取上游失败，不能证明旧模板的 v1.0.0、构建入口和 Tools 名称对应当前可用版本；以下保留能力导航，不宣称已验证该 Server 提供这些 API。

```text
MCP 客户端（如无终端的桌面环境）
    ↔ MCP 协议 / 实际 transport
    ↔ 已验证来源与版本的 Server
    → 已验证来源、路径、模板的 goctl
```

## 八类能力查询表

先通过实际客户端的 MCP `tools/list` 读取名称、描述与输入 schema，逐项对照。旧模板工具名只是检索线索，不直接调用猜测名称/参数；RPC 从已确认 proto 生成的能力另查实际列表。

| 旧模板名称（待核实） | 保留能力 | CLI 对照/核验方向 |
|---|---|---|
| CreateAPIService | 新 REST 服务 | `goctl api new`；不能替代 R1 契约确认 |
| CreateRPCService | 新 RPC 服务 | `goctl rpc new`；不能绕过已有 proto |
| GenerateAPIFromSpec | 已确认 .api 生成 | `goctl api go` |
| GenerateModel | MySQL/PG/Mongo/DDL Model | `goctl model` 子命令；本 skill 的 MySQL 修改版带缓存模式 |
| ValidateConfig | API 语法验证 | `goctl api validate`；不要仅据名称假设是 YAML 校验 |
| AnalyzeProject | 工程分析/文档辅助 | `goctl api doc` 可能写文档，先核实副作用 |
| GenerateTemplate | Docker/K8s/Compose 部署模板 | `goctl docker/kube` 等，按 Server 实际能力 |
| QueryDocs | 框架文档检索 | 版本、来源与查询 schema |

## 取得可信二进制与路径配置

原模板“空目录 go get 后 go build main.go”没有提供 main.go，不能作为构建指引。回退为：从官方仓库已核验 release/维护者取得可信 Server 二进制，记录来源、版本、启动参数与 transport。无可信产物则报告 BLOCKED；有完整上游源码与版本说明后再按其真实入口构建，不向业务工程添加 MCP 依赖。

Claude Desktop 的配置位置随平台/客户端版本核对，旧模板常见路径：

- macOS：`~/Library/Application Support/Claude/claude_desktop_config.json`
- Linux：`~/.config/Claude/claude_desktop_config.json`（确认该客户端实际支持此平台）
- Windows：`%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "go-zero": {
      "command": "/absolute/path/to/verified-server",
      "env": {
        "GOCTL_PATH": "/absolute/path/to/verified-goctl"
      }
    }
  }
}
```

这是路径配置形态；只有实际 Server 明确支持 `GOCTL_PATH` 且使用客户端支持的 transport 时才有效，所需 args 取其版本文档。不把环境变量出现当作服务已读取的证据。

## 验证与等价生成护栏

1. 客户端连接后读取 `tools/list`，核对八类能力及 RPC spec 生成入口；缺工具报告能力缺失，不凭旧名补接口。
2. 用已批准的只读验证确认 Server 调用的 goctl 路径/可信来源，以及有效模板与 SKILL machine policy 一致；仅 version 相同不证明修改版。Model 模板的 go-lib 指纹、归档有效模板核验沿用 R3 和 [执行闭环](../SKILL.md#执行闭环)。
3. 契约确认、输出目录、已有文件保护、影子生成/差异审查沿用 R1/R2/R4。Server 无保护能力时不直接向现有工程写入；先交计划/阻断信息。
4. Model 的 `-c` 与 `--style go_zero` 由主规则/实际 schema 对账；SDK 模板 `go-lib/model.BaseModel` 是修改版适配点。无法控制命令/模板时不报适配成功。
5. 生成后记录实际验证与副作用；只建立 MCP 连接不等于生成/业务完成。

| 环境 | 路线 |
|---|---|
| Cursor / AI 助手 / Claude Code 有终端 | 主 SKILL preflight/plan/apply/verify |
| Claude Desktop 或其它无终端 MCP 客户端 | 核验 Server + tools/list 后走等价确认/保护流程 |
| Server/上游资料不可用 | 保留契约/计划交付，生成 BLOCKED |

命令映射速查示例（不是本轮执行命令）：`goctl model mysql ddl -c -src="xxx.sql" -dir="./" --style="go_zero"`。实际参数与模板值以 SKILL policy 和项目事实为准，不维护第二份版本政策。
