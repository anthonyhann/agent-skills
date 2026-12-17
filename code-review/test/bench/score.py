#!/usr/bin/env python3
"""模式 A 结果自动评分：/tmp/ocr-{c1..c7}.json vs ground-truth.json
匹配策略：①path 一致且行号差 ≤5 优先；②否则关键词任一命中；③已匹配的 comment 不重复消费"""
import json, os

BENCH = os.path.dirname(os.path.abspath(__file__))
gt = json.load(open(f'{BENCH}/ground-truth.json'))

tp = fp = fn = 0
detail = []
extra = []
for case in gt['cases']:
    cid = case['id'].split('-')[0]
    f = f'/tmp/ocr-{cid}.json'
    if not os.path.exists(f):
        detail.append(f'{case["id"]}: 结果文件缺失，跳过')
        continue
    d = json.load(open(f))
    comments = d.get('comments', [])
    s = d.get('summary', {})
    matched = [False] * len(comments)

    def find(exp, use_line):
        for i, c in enumerate(comments):
            if matched[i] or c.get('path') != exp['path']:
                continue
            if use_line and abs((c.get('start_line') or -999) - exp['line']) <= 5:
                return i
            if not use_line:
                text = (c.get('content', '') + ' ' + str(c.get('existing_code', '')) + ' ' + str(c.get('suggestion_code', ''))).lower()
                if any(k.lower() in text for k in exp['any_keywords']):
                    return i
        return -1

    hit = 0
    for exp in case['expected_findings']:
        i = find(exp, True)   # 先按行号
        if i < 0:
            i = find(exp, False)  # 再按关键词
        if i >= 0:
            matched[i] = True
            hit += 1
            tp += 1
        else:
            fn += 1
    unmatched = [(i, c) for i, c in enumerate(comments) if not matched[i]]
    for i, c in unmatched:
        if c.get('severity') in ('critical', 'high'):
            fp += 1
        extra.append(f'{cid}: [{c.get("severity")}/{c.get("category")}] {c.get("path")}:L{c.get("start_line")} {c.get("content", "")[:70]}')
    detail.append(f'{case["id"]}: {hit}/{len(case["expected_findings"])} 命中 | 额外 {len(unmatched)} 条 | tokens={s.get("total_tokens", "?")} 耗时={s.get("elapsed", "?")}')

p = tp / (tp + fp) if tp + fp else 0
r = tp / (tp + fn) if tp + fn else 0
f1 = 2 * p * r / (p + r) if p + r else 0
print('\n'.join(detail))
print('-' * 60)
print(f'TP={tp} FP={fp} FN={fn}  precision={p:.2f} recall={r:.2f} F1={f1:.2f}')
if extra:
    print(f'未匹配发现（需人工核实是否重复视角/真实问题）: {len(extra)}')
    for e in extra:
        print(' -', e)
