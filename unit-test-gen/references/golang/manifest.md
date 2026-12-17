---
lang: golang
display: Go（1.25）
detect_dirs: []
detect_files: [go.mod]
levels: [unit]
level_files:
  unit: []
templates: templates/golang/
scripts: scripts/golang/
runner: go test ./... -v -race
---

# Go 语言包能力声明

> 字段 schema 与信号语义见 `references/common/language-manifest.md`（唯一规范）。

- **层级能力**：仅 `unit`（Go 机制集中于 `core.md`：table-driven / mockery / -race / Benchmark / 覆盖率门槛）。指定 `integration` / `api` 时由主流程交集算法处理（部分交集裁剪标注，空集停止追问）
- **集成/API 层暂无机制文件**：如项目出现 Go 集成测试需求（如 testcontainers / dockertest 方案成熟），新增 `integration.md` 并把 `levels` 扩为 `[unit, integration]`、`level_files` 登记即可，主流程无需改动
- **runner**：知识包 env 分组缺失时的默认命令；覆盖率门槛脚本 `scripts/golang/check-coverage.sh`
