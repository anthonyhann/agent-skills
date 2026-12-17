# 第二阶段输出格式（交付报告）

```
✅ 测试文件已生成：

测试层级：{第一层-单元测试 | 第二层-集成测试 | 第三层-API HTTP测试}

{源文件} → {测试文件}
  - 正常场景用例：{n} 条
  - 边际场景用例：{n} 条（A×n B×n C×n D×n E×n F×n G×n H×n）
  - 认证场景（API HTTP 层）：正常登录 + 未登录
  - Mock 文件/配置：{mocks/MockXxx.go | 项目 Mock 工厂已有 | 已扩展}

运行测试：
  {运行命令逐字取自项目测试知识包 env 分组（.knowledge/tests/ 中 test_kind=env 文档）；
   知识包未注入时，按语言规范默认命令生成并标注「需人工确认」：
   - Go: go test ./... -v -race
   - PHP: {runner} --bootstrap {bootstrap_path} {测试文件路径} --verbose}

运行结果：{OK (n tests, n assertions) | FAIL — 见下方错误}

⚠️ 未注入项目测试知识时追加：
  本轮生成基于语言通用规范（references/{lang}/），项目级约定（错误码/数据阈值/运行环境）
  需人工确认。建议：/knowledge-wiki in <测试规范文档> 录入后重新生成。
```
