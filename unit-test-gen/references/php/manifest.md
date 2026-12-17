---
lang: php
display: PHP（Yaf + QFramework / 通用 PHP）
detect_dirs: [application, conf]
detect_files: [composer.json]
levels: [unit, integration, api]
level_files:
  unit: [unit.md]
  integration: [integration.md]
  api: [api.md]
templates: templates/php/
scripts: scripts/php/
runner: 以项目知识包 env 分组为准；缺失时按各层级文件占位形态生成并标注需人工确认
---

# PHP 语言包能力声明

> 字段 schema 与信号语义见 `references/common/language-manifest.md`（唯一规范）。

- **层级能力**：`unit` + `integration` + `api` 三层全覆盖，各层机制文件见 `level_files`（`core.md` 为语言路由入口与框架机制速查，始终加载）
- **检测信号**：`application/` + `conf/` 目录特征（Yaf，优先）或 `composer.json`（通用 PHP）；Yaf 与否的进一步区分由 `core.md` 层级路由承担
- **runner**：PHP 运行强依赖项目环境（容器/bootstrap），命令来源规则统一见 `common/knowledge-integration.md` §3
