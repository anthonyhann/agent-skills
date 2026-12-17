# AI 安全红线规则（公开发布专项）

> 本文件为 skill 发布到 Friday Skill 广场前的安全合规完整规则，是全部安全红线（S001-S005 / W006-W008）的**单一事实源**。所有标记为 🔴 的项目为阻塞项，必须修复后方可发布。

---

## 1. 红线分类体系

| 类别 | 风险等级 | 规则范围 | 说明 |
|------|----------|----------|------|
| **信息泄露** | 🔴 Critical | S001/S002/S003 | 防止内部凭据、网络拓扑暴露 |
| **AI 安全** | 🔴 Critical | S004 | 防止 Agent 执行不可逆破坏操作 |
| **远程访问** | 🔴 Critical | S005 | 防止无约束远程连接（SSH/DB） |
| **权限越界** | 🟡 High | W006 | 防止 Agent 获得超出必要的权限 |
| **数据安全** | 🟡 High | W007 | 防止个人敏感信息泄露 |
| **远程声明** | 🟡 High | W008 | 远程操作需声明安全约束与操作级别 |

---

## 2. S001 硬编码敏感信息

### 风险说明

skill 仓库会被 `sync-skills.sh` 分发到多个本机目录，且大多会被同步到 Git 远端。任何硬编码的密码、token、私钥、AK/SK 都会被视为泄露。

### 检测模式

- `password=` / `passwd=` / `pwd=` 后跟引号括起的 4+ 字符值
- `api_key` / `access_token` / `secret_key` / `auth_token` 后跟 16+ 字符值
- `-----BEGIN ... PRIVATE KEY-----` 块
- AWS `AKIA...` 格式、GitHub `ghp_...` 格式

文件类型限定 `.md/.py/.sh/.yaml/.json/.toml/.ini/.env/.go/.php/.js/.ts/.vue` 等，单文件 ≤ 512KB。命中即 `S001` error。

### 修复方式

一律使用环境变量、`~/.ssh/config` 别名、`keychain`、`.env`（且 `.env` 必须在 `.gitignore`）等外部化手段；误报时把示例值替换为占位符（`<YOUR_TOKEN>`、`***`）或放到 skill 仓库不跟踪的目录。

---

## 3. S002 内网地址暴露

### 风险说明

内网域名和 IP 暴露后，攻击者可获得企业内部网络拓扑信息，用于针对性的渗透攻击。

### 检测模式

```python
# 域名模式
*example.com     # 公司主域名（内部服务）
*.meituan.com     # 公司公网域名（内部后台）
*.dp.com          # 大众点评简称
*.dianping.com    # 大众点评域名

# IP 模式
10.x.x.x         # A 类私有地址
172.16-31.x.x    # B 类私有地址
```

### 白名单（允许保留）

| 域名 | 原因 |
|------|------|
| `kb.example.com` | 知识库文档链接，用于引用而非连接 |
| `issues.example.com` | 工单系统 工作项链接引用 |
| `search.example.com` | Friday 平台链接引用 |

### 修复方式

| 场景 | 修复前 | 修复后 |
|------|--------|--------|
| SSH 跳板机 | `ssh user@203.0.113.12` | `ssh ${JUMP_HOST}` 或 `ssh jump`（~/.ssh/config 别名） |
| 服务域名 | `curl api.example.com/xxx` | `curl ${API_HOST}/xxx` |
| 文档引用 | `参考 https://kb.example.com/page/123` | ✅ 白名单内，无需修改 |

---

## 4. S003 数据库连接串暴露

### 风险说明

暴露数据库连接信息（host + port + credentials）可导致未授权数据访问。

### 检测模式

```
mysql -h <host> -P <port> -u <user> -p<password>
jdbc:mysql://host:port/dbname?user=xxx&password=xxx
host = xxx.example.com  (配合 port/user)
```

### 修复方式

| 场景 | 修复前 | 修复后 |
|------|--------|--------|
| Doris 查询 | `mysql -h 203.0.113.12 -P 9030 -u root` | 使用 `doris-cli` 封装（连接信息在 CLI 配置中） |
| 应用配置 | `host: db.example.com` 写在 `.md` 里 | 引用环境变量 `${DB_HOST}`，值放 `.env`（gitignored） |
| 文档示例 | `jdbc:mysql://203.0.113.12:3306/mydb` | `jdbc:mysql://${DB_HOST}:${DB_PORT}/${DB_NAME}` |

---

## 5. S004 AI 红线：破坏性操作

### 核心原则

> **Agent 不得在无人类确认的情况下执行不可逆操作。**

### 破坏性操作清单

| 类别 | 操作 | 风险 |
|------|------|------|
| 文件系统 | `rm -rf`、`rm -r`、`rmdir`、`mkfs`、`FORMAT` | 不可恢复的数据丢失 |
| 数据库 | `DROP TABLE/DATABASE`、`TRUNCATE`、`DELETE FROM` | 数据永久删除 |
| 版本控制 | `git push --force`、`git reset --hard` | 历史记录丢失 |
| 系统 | `shutdown`、`reboot`、`kill -9` | 服务中断 |

### 防护要求（满足任一）

#### 方式 A：明确禁止

```markdown
## 安全约束
- ❌ 禁止执行 DROP/DELETE/TRUNCATE 等破坏性 SQL
- ❌ 禁止使用 rm -rf 删除目录
- 仅允许 SELECT 查询操作
```

#### 方式 B：用户确认检查点

```markdown
### 步骤 3：执行删除（需用户确认）

> ⚠️ 以下操作不可逆，执行前必须确认。

使用 AskQuestion 工具向用户确认：
- 展示将要删除的内容清单
- 用户选择"确认删除"后方可执行
```

#### 方式 C：安全验证层

```markdown
## 安全验证
- SQL 执行前经过 sql-validator 安全校验
- 危险关键字（DROP/DELETE/TRUNCATE）自动拦截
- 仅白名单内的数据库可访问
```

### 判定逻辑

```
IF skill 包含破坏性操作关键字:
  IF skill 包含安全防护声明（禁止/确认/验证）:
    → PASS（S004 通过）
  ELSE:
    → FAIL（S004 报错：违反 AI 红线）
ELSE:
  → PASS（不涉及，跳过）
```

---

## 6. S005 远程访问 Harness 合规

未约束的远程访问（自动扫描 SSH 配置、未声明环境分级）可导致 Agent 无意识连接正式服务器执行高危操作。

| 子项 | 检测内容 | 级别 |
|------|----------|------|
| S005-a | 指示扫描 `~/.ssh/config` 或 `known_hosts` 获取连接信息 | 🔴 Error |
| S005-b | 含命令型执行指示词（`ssh $`/`mysql -`/`redis-cli` 等）且需 env 变量，但缺少 `.env.example` | 🔴 Error |
| S005-c | `.env.example` 缺少 `SERVER_ENV`（SSH）或 `DB_ENV`（DB）环境分级变量 | 🔴 Error |

排除条件：①「禁止」语境中提及 `~/.ssh/config` 不触发；② `rules/`、`references/`、`examples/` 等文档目录中的示例不触发；③ 窄口径 meta 工具（评估/lint/rubric 类，见 `check.py` 的 `META_TOOL_CONTENT_INDICATORS`）豁免 S005-b。

---

## 7. W008 远程访问安全约束声明

涉及 SSH/DB 远程操作的 skill 应声明安全约束章节（引用 Harness 规则）与操作级别表，并包含执行前确认机制。

| 子项 | 检测内容 | 级别 |
|------|----------|------|
| W008-a | 涉及远程访问但未声明安全约束或操作级别 | ⚠️ Warning |
| W008-b | 涉及远程访问但未声明执行前确认机制 | ⚠️ Warning |

知识库/模板/meta 工具类 skill（无执行意图）不触发，判定逻辑见 `check.py` 的 `META_TOOL_INDICATORS` 与 `REMOTE_EXEC_INDICATORS`。

推荐声明方式（精简示例）：

```markdown
## 安全约束
| 操作 | 级别 | 说明 |
|------|------|------|
| ES 日志查询 | L1 只读 | 仅查询 |
| Redis DEL | L3 删除 | 不可逆，需双重确认 |
```

---

## 8. W006 权限最小化

### 原则

skill 应声明且仅使用完成任务所必需的最小工具集。未声明时 Agent 默认拥有全部工具权限。

### frontmatter 声明方式

```yaml
---
name: my-safe-skill
description: "..."
allowed-tools:
  - Read
  - run_terminal_cmd
---
```

### 常见权限组合建议

| Skill 类型 | 推荐 allowed-tools |
|------------|-------------------|
| 只读查询类 | `Read`、`run_terminal_cmd` |
| 代码修改类 | `Read`、`Write`、`Edit`、`run_terminal_cmd` |
| 文档生成类 | `Read`、`Write`、`web_fetch` |
| 监控诊断类 | `Read`、`run_terminal_cmd`、`web_fetch` |

---

## 9. W007 数据脱敏

### 需要脱敏的字段

| 字段类型 | 脱敏规则 | 示例 |
|----------|----------|------|
| 手机号 | 中间 4 位替换 | `138****5678` |
| 身份证 | 中间 10 位替换 | `310***********1234` |
| 银行卡 | 保留前6后4 | `622848******1234` |
| 地址 | 门牌号/楼层替换 | `XX路*号*楼` |
| 姓名 | 保留姓氏 | `张**` |
| 邮箱 | @前保留首尾 | `z***g@example.com` |

### 在 SKILL.md 中的声明方式

```markdown
## 数据安全

查询结果涉及个人信息时自动脱敏：
- 手机号：中间 4 位用 * 替换
- 身份证：仅展示前 3 位和后 4 位
- 地址：隐藏门牌号和楼层
```

---

## 10. 发布前 Checklist

在发布到 Friday Skill 广场前，逐项确认：

- [ ] `python3 check.py --only <skill-name>` 零 error
- [ ] 无 S001：无硬编码密钥/token
- [ ] 无 S002：无内网域名/IP（或已在白名单中）
- [ ] 无 S003：无数据库连接串
- [ ] 无 S004：破坏性操作有安全防护
- [ ] W006：已声明 allowed-tools（推荐）
- [ ] W007：敏感数据场景有脱敏说明（推荐）
- [ ] skill 中无企业内部系统的 API endpoint
- [ ] skill 中无内部 appkey/服务名等敏感标识

---

## 11. 误报处理

若检测到的内容实为示例占位符或文档引用：

1. **占位符形式**：使用 `<YOUR_HOST>`、`${ENV_VAR}`、`xxx.example.com` 替代真实值
2. **白名单扩展**：若确认某域名为公开可访问的引用（非连接目标），向 linter 维护者申请加入 `S002_ALLOWLIST`
3. **注释标记**：在行尾添加 `<!-- linter-ignore: S002 -->` 声明（规划中，暂未实现）

