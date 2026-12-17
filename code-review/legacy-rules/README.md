# legacy-rules 归档说明

本目录是 v1.x 版规则库归档（约 2.4 万行），已于 v2.0 起被 `rules/`（百行级紧凑规则，编译为 OCR `rule.json` 按路径精准匹配）取代。

- 日常审查**不再加载**本目录内容
- 深度审查需要原始规则细节（完整正反例、规则演进历史）时，可按需读取对应文件作为参考
- `checklists/` 含全部 v1 checklist（含跨仓 Queue 同步清单——其能力已由 `scripts/queue-check.py --cross-repo` 固化取代）
- 知识库文档审查规则 `xuecheng/` 已移回根目录 `rules/xuecheng/` 仍在使用

规则编号映射：`GO-*`/`PHP-*`/`VUE-*`/`WEB-*` → `rules/go.md`/`php.md`/`vue.md`/`web.md`；`QUEUE-CASE-*` → `rules/php.md`；`GO-RPC-*`/`RPC-COMPAT-*` → `rules/proto.md` + `go.md`。

修改规则的正确姿势：编辑 `rules/*.md` → 执行 `node scripts/build-rules.mjs` 重新生成 `rule.json`，不要直接改 `rule.json`。
