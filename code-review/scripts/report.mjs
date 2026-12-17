#!/usr/bin/env node
/**
 * report.mjs — ocr review/scan result.json → myt 格式报告渲染器
 * 剔除 thinking（占原始 JSON 60~70%）、分级映射、覆盖率核算，Agent 只读渲染产物。
 * 用法：node report.mjs <result.json路径> [--mode inline|report]
 * 退出码：0=渲染成功（有无可疑项不代表失败），2=文件错误
 */
import { readFileSync } from 'node:fs';
import { argv, exit } from 'node:process';

const args = argv.slice(2);
const file = args.find(a => !a.startsWith('--'));
const mode = args.includes('--mode') ? args[args.indexOf('--mode') + 1] : 'inline';
if (!file) {
  console.error('用法: node report.mjs <result.json> [--mode inline|report]');
  exit(2);
}

let d;
try {
  d = JSON.parse(readFileSync(file, 'utf8'));
} catch (e) {
  console.error(`读取/解析失败: ${e.message}`);
  exit(2);
}

const comments = d.comments || [];
const s = d.summary || {};

// 分级映射：critical/high → 🔴 Critical；medium → 🟡 Warning；low → 🟢（过滤琐碎）
const SEV = {
  critical: { mark: '🔴', label: 'Critical' },
  high: { mark: '🔴', label: 'Critical' },
  medium: { mark: '🟡', label: 'Warning' },
  low: { mark: '🟢', label: 'Suggestion' },
};
// low 级中明显琐碎的类别直接丢弃（不进入报告，也不计数）
const LOW_DROP_CATEGORIES = new Set(['style']);

const kept = comments.filter(c => {
  const sev = c.severity || 'low';
  if (sev === 'low' && LOW_DROP_CATEGORIES.has(c.category)) return false;
  return true;
});

const order = { critical: 0, high: 1, medium: 2, low: 3 };
kept.sort((a, b) => (order[a.severity] ?? 9) - (order[b.severity] ?? 9));

/** content 首段为现象描述；后续"修复建议："段为修复 */
function splitContent(content) {
  const text = (content || '').trim();
  const fixIdx = text.search(/修复建议[：:]/);
  if (fixIdx > 0) {
    return { fact: text.slice(0, fixIdx).trim(), fix: text.slice(fixIdx).replace(/^修复建议[：:]\s*/, '').trim() };
  }
  return { fact: text, fix: '' };
}

const lines = [];
lines.push(`# 代码审查报告（${d.llm ? d.llm.model : 'ocr'}）`);
lines.push('');
lines.push(`- 审查文件：${s.files_reviewed ?? '?'} 个 ｜ 发现：${kept.length} 条（critical/high ${kept.filter(c => ['critical', 'high'].includes(c.severity)).length} / medium ${kept.filter(c => c.severity === 'medium').length} / low ${kept.filter(c => c.severity === 'low').length}）`);
lines.push(`- 原始发现 ${comments.length} 条，渲染丢弃 low/style ${comments.length - kept.length} 条`);
if (s.elapsed) lines.push(`- 审查耗时：${s.elapsed} ｜ LLM tokens：${s.total_tokens ?? '?'}`);

for (const c of kept) {
  const sev = SEV[c.severity] || SEV.low;
  const { fact, fix } = splitContent(c.content);
  const loc = `${c.path}:${c.start_line ?? '?'}`;
  lines.push('');
  lines.push(`${sev.mark} ${sev.label} | ${loc}${c.category ? ` [${c.category}]` : ''}`);
  lines.push(`现象：${fact || '(见 existing_code)'}`);
  if (c.existing_code) lines.push(`代码：\`${String(c.existing_code).slice(0, 120).replace(/\n/g, ' ')}\``);
  lines.push(`风险：${c.severity === 'critical' || c.severity === 'high' ? '高危，需立即确认' : '特定条件下可复现'}`);
  const fixText = fix || (c.suggestion_code ? `改用：\`${String(c.suggestion_code).slice(0, 120).replace(/\n/g, ' ')}\`` : '见审查报告正文');
  lines.push(`修复：${fixText}`);
}

lines.push('');
lines.push('---');
lines.push(`覆盖率：${s.files_reviewed ?? '?'} 文件已审；本报告由 report.mjs 渲染（thinking 已剔除）。`);
lines.push('Agent 待办：① 逐条核实 Critical/High 真实性（只删被 diff 证明错误的）② 抽查行号与实际代码对齐 ③ 按用户关注维度过滤呈现。');

const out = lines.join('\n');
console.log(out);
console.error(`--- 渲染统计：原始 ${JSON.stringify(d).length} chars → 报告 ${out.length} chars（${(out.length / JSON.stringify(d).length * 100).toFixed(0)}%）`);
