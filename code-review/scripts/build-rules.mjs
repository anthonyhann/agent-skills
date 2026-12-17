#!/usr/bin/env node
/**
 * build-rules.mjs — 将 rules/*.md 编译为 OCR rule.json
 * 规则变更后手动执行：node scripts/build-rules.mjs
 * 匹配语义：按声明顺序取第一个命中 glob 的规则（大小写不敏感），
 * 命中的规则会整体替换 OCR 内置系统规则，因此每个规则文件必须自包含。
 * 编译时将 rules/smells-baseline.md（Fowler 坏味道基线）追加到每条规则末尾，
 * 保证任一路径命中都能拿到 smell 基线，且基线只有这一份源文件（SSOT）。
 */
import {readFileSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');

// glob → 规则文件映射（顺序即优先级，第一个命中生效）
const MAPPING = [
  { path: '**/*.proto', file: 'proto.md' },
  { path: '**/*.go', file: 'go.md' },
  { path: '**/*.php', file: 'php.md' },
  { path: '**/*.phtml', file: 'php.md' },
  { path: '**/*.vue', file: 'vue.md' },
  { path: '**/*.{js,jsx,mjs,cjs}', file: 'web.md' },
  { path: '**/*.{ts,tsx}', file: 'web.md' },
  { path: '**/*.html', file: 'web.md' },
  { path: '**/*.css', file: 'web.md' },
  { path: '**/*.scss', file: 'web.md' },
];

const smells = readFileSync(join(root, 'rules', 'smells-baseline.md'), 'utf8').trim();

const rules = MAPPING.map(({ path, file }) => {
  const rule = readFileSync(join(root, 'rules', file), 'utf8').trim();
  const combined = `${rule}\n\n${smells}`;
  console.error(`✓ ${file} (${rule.length} chars) + smells (${smells.length} chars) → ${path}`);
  return { path, rule: combined };
});

const out = { rules };
writeFileSync(join(root, 'rule.json'), JSON.stringify(out, null, 2) + '\n');
console.error(`✓ 生成 rule.json（${rules.length} 条路径规则，每条已追加 smell 基线）`);
