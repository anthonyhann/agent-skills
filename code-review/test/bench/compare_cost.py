#!/usr/bin/env python3
"""对比新旧流程各 case 的上下文加载成本（bytes / 估算 tokens）"""
import os, json

L = 'legacy-rules'
SKILL = os.path.dirname(os.path.abspath(__file__)) + '/../..'
os.chdir(SKILL)

def b(p):
    return os.path.getsize(p)

# 旧版 v1.7 按语言矩阵 + 场景加载（见 legacy SKILL.md 加载矩阵）
old_sets = {
    'c1(Go+RPC)':  ['golang/core.md', 'golang/security.md', 'golang/error-handling.md', 'golang/concurrency.md', 'golang/rpc-compatibility.md'],
    'c2(proto)':   ['golang/rpc-compatibility.md'],
    'c3(Go)':      ['golang/core.md', 'golang/security.md', 'golang/error-handling.md', 'golang/concurrency.md'],
    'c4(PHP+Queue)': ['php/core.md', 'php/security.md', 'php/saas.md'],
    'c5(PHP)':     ['php/core.md', 'php/security.md', 'php/saas.md'],
    'c6(Vue)':     ['vue/core.md', 'vue/component.md', 'vue/security.md'],
    'c7(Go)':      ['golang/core.md', 'golang/security.md', 'golang/error-handling.md', 'golang/concurrency.md'],
}
checklist = {'c1(Go+RPC)': 'checklists/rpc-compatibility.md', 'c2(proto)': 'checklists/rpc-compatibility.md', 'c4(PHP+Queue)': 'checklists/queue-consistency.md'}

# 新版 v2.0：ocr preview JSON(~600B) + rule.json 命中规则 + diff
new_rule = json.load(open('rule.json'))
rule_by_pat = {r['path']: len(r['rule'].encode()) for r in new_rule['rules']}
new_sets = {'c1(Go+RPC)': '**/*.go', 'c2(proto)': '**/*.proto', 'c3(Go)': '**/*.go',
            'c4(PHP+Queue)': '**/*.php', 'c5(PHP)': '**/*.php', 'c6(Vue)': '**/*.vue', 'c7(Go)': '**/*.go'}
diffs = {'c1(Go+RPC)': 1080, 'c2(proto)': 330, 'c3(Go)': 520, 'c4(PHP+Queue)': 1500,
         'c5(PHP)': 700, 'c6(Vue)': 250, 'c7(Go)': 700}

print(f'{"case":16} {"旧版规则bytes":>12} {"新版bytes":>10}  压缩比')
ot = nt = 0
for c in old_sets:
    ob = sum(b(f'{L}/{p}') for p in old_sets[c])
    if checklist.get(c):
        ob += b(f'{L}/{checklist[c]}')
    nb = rule_by_pat[new_sets[c]] + diffs[c] + 600
    ot += ob
    nt += nb
    print(f'{c:16} {ob:>12} {nb:>10}  {ob/nb:.1f}x')
print('-' * 50)
print(f'{"合计":16} {ot:>12} {nt:>10}  {ot/nt:.1f}x')
print(f'估算 tokens（bytes/3）: 旧 ≈{ot//3:,} vs 新 ≈{nt//3:,}，单 case 平均 {ot//3//7:,} → {nt//3//7:,}')
