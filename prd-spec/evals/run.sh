#!/usr/bin/env bash
# prd-spec 评估 runner：lint 自测 + 产品视角样例 / 模板 / 格式 / 旧模式拒绝 + 行为用例配置与死链检查。
# 用法：bash evals/run.sh （在 skill 根目录执行；需 python3）
set -u
cd "$(dirname "$0")/.."
S=scripts/prd_lint.py
r=0

t() { # t <名称> <期望: 0|1> <实际退出码>
  if [ "$2" = "$3" ]; then echo "[PASS] $1（exit=$3）"; else echo "[FAIL] $1 期望 exit=$2 实际 exit=$3"; r=1; fi
}

python3 "$S" --selftest > /dev/null 2>&1; t "selftest（内置样例全部通过）" 0 $?

# 用例1~3：产品视角样例与模板示例都应通过；删掉一张图的图注行后应报 P2（图片没迁全）
python3 "$S" evals/fixtures/product-prd-sample.md --profile product > /dev/null 2>&1; t "用例1 产品视角样例 product PASS（exit 0）" 0 $?
python3 "$S" templates/prd-template.md --profile product > /dev/null 2>&1; t "用例2 模板示例（填好的例子）product PASS（exit 0）" 0 $?
_e7tmp="$(mktemp "${TMPDIR:-/tmp}/prd-e7-check.XXXXXX" 2>/dev/null)" || _e7tmp="./prd-e7-check.$$.md"
python3 - "$_e7tmp" <<'PY'
import re,sys
s=open('evals/fixtures/product-prd-sample.md',encoding='utf-8').read()
s=re.sub(r"!\[IMG-01[^\n]*\n", "", s, count=1)
open(sys.argv[1],'w',encoding='utf-8').write(s)
PY
python3 "$S" "$_e7tmp" --profile product > /dev/null 2>&1; _rc=$?
case $_rc in 1) echo "[PASS] 用例3 删掉一张图后 product FAIL（图片没迁全，exit 1）";; *) echo "[FAIL] 用例3 期望 exit 1，实际 exit $_rc"; r=1;; esac
rm -f "$_e7tmp"

# 用例4：--format human 输出中文规则名、查什么与怎么改（贴评审附录用）——注入一条缺「什么时候要」的 OQ，必须判不通过并点名 OQ-99
_e4tmp="$(mktemp "${TMPDIR:-/tmp}/prd-e4-check.XXXXXX" 2>/dev/null)" || _e4tmp="./prd-e4-check.$$.md"
python3 - "$_e4tmp" <<'PY'
import sys
s = open('evals/fixtures/product-prd-sample.md', encoding='utf-8').read()
s = s.replace('## 4. 待定决策&风险\n', '## 4. 待定决策&风险\n\n- **OQ-99 — 示例未写时间：** 产品负责人定，阻断开发。\n', 1)
open(sys.argv[1], 'w', encoding='utf-8').write(s)
PY
_h=$(python3 "$S" "$_e4tmp" --format human 2>/dev/null); _hrc=$?; rm -f "$_e4tmp"
if [ "$_hrc" = "1" ] && echo "$_h" | grep -q "查什么" && echo "$_h" | grep -q "怎么改" && echo "$_h" | grep -q "不通过" && echo "$_h" | grep -q "OQ-99"; then
  echo "[PASS] 用例4 --format human 输出中文规则名、查什么与怎么改，并点名 OQ-99（exit 1）"; else echo "[FAIL] 用例4 期望 exit 1 且 human 输出含规则名/查什么/怎么改/不通过/OQ-99，实际 exit $_hrc"; r=1; fi

# 用例5：旧检查模式已移除，必须以 exit 2 拒绝并给出提示
python3 "$S" evals/fixtures/product-prd-sample.md --profile unified > /tmp/prd-lint-legacy.$$.txt 2>&1; _rc=$?
if [ "$_rc" = "2" ] && grep -q "已移除" /tmp/prd-lint-legacy.$$.txt; then echo "[PASS] 用例5 旧模式 unified 被拒绝（exit 2，提示重写）"; else echo "[FAIL] 用例5 期望 exit 2 且提示已移除，实际 exit $_rc"; r=1; fi
rm -f /tmp/prd-lint-legacy.$$.txt

# 用例6：行为用例清单一一对应，Markdown 本地链接/图片与表格内引用的资产文件不得悬空。
python3 - <<'PY'
import json, pathlib, re, sys
root = pathlib.Path.cwd()
prompts = {x['id'] for x in json.loads((root / 'test-prompts.json').read_text())['prompts']}
case_files = sorted((root / 'evals/cases').glob('*.yaml'))
case_ids = {re.search(r'^id:\s*(\S+)', p.read_text(), re.M).group(1) for p in case_files}
listed = set(re.findall(r'^\s*-\s*(evals/cases/\S+\.yaml)', (root / 'evals/eval.yaml').read_text(), re.M))
actual = {str(p.relative_to(root)) for p in case_files}
missing = []
FILE_REF = re.compile(r'images/[\w\u4e00-\u9fff./-]+?\.(?:drawio\.xml|png|jpe?g|gif|webp|svg|xml|puml|mmd)(?![\w.])')
for doc in root.rglob('*.md'):
    raw = doc.read_text()
    content = re.sub(r'```.*?```', '', raw, flags=re.S)
    content = re.sub(r'`[^`\n]*`', '', content)
    for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', content):
        target = target.split('#', 1)[0].strip()
        if not target or '<' in target or re.match(r'^[a-z]+://', target):
            continue
        if not (doc.parent / target).exists():
            missing.append(f'{doc.relative_to(root)} -> {target}')
    # 表格单元格、正文里写的资产路径（盘点表「文件」列最常见）不算 Markdown 链接，单独查
    for ref in set(FILE_REF.findall(raw)):
        if 'NN-' in ref or '...' in ref:  # 文档里写的占位文件名
            continue
        if not (doc.parent / ref).exists():
            missing.append(f'{doc.relative_to(root)} -> {ref}')
errors = []
if prompts != case_ids:
    errors.append(f'prompt/case ID 不一致: only_prompts={sorted(prompts-case_ids)}, only_cases={sorted(case_ids-prompts)}')
if listed != actual:
    errors.append(f'eval.yaml 清单不一致: only_yaml={sorted(listed-actual)}, only_files={sorted(actual-listed)}')
if missing:
    errors.append('本地死链: ' + '; '.join(missing))
if errors:
    print('[FAIL] 用例6 配置与死链检查\n  ' + '\n  '.join(errors))
    sys.exit(1)
print(f'[PASS] 用例6 {len(case_ids)} 个行为用例对齐，Markdown 本地链接与资产文件路径完整')
PY
t "用例6 行为用例配置与 Markdown 死链检查" 0 $?

# 用例7：前端视角——模板示例不传 --profile 也应按文档标记自动识别为 frontend 并通过；注释全删、只剩文档结构时也应识别为 frontend；
# 小节和页面清单对不上应报 F2；元素没写「操作 → 反馈」应报 F3；文案没写成具体的字应报 F4
python3 - <<'PY'
import pathlib, re, subprocess, sys, tempfile
S = 'scripts/prd_lint.py'
src = pathlib.Path('templates/prd-template-frontend.md').read_text(encoding='utf-8')


def run(text):
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.md', delete=False) as f:
        f.write(text)
        name = f.name
    p = subprocess.run([sys.executable, S, name], capture_output=True, text=True)
    pathlib.Path(name).unlink()
    return p.returncode, p.stdout


r = 0
for name, text, want_rc, want in (
        ('用例7a 前端模板示例自动识别为 frontend 并通过', src, 0, None),
        ('用例7a2 注释全部删掉后仍按文档结构识别为 frontend 并通过', re.sub(r'<!--.*?-->\n?', '', src), 0, None),
        ('用例7b 小节和页面清单对不上时 FAIL（F2）', src.replace('### 批量导出弹窗（PC）', '### 导出设置弹窗（PC）'), 1, 'F2'),
        ('用例7c 元素没写点了之后怎样时 FAIL（F3）', src.replace('| *点击 → 打开批量导出弹窗；鼠标移到置灰的按钮上 → 按钮下方出现提示* |', '| *—* |'), 1, 'F3'),
        ('用例7d 文案没写成具体的字时 FAIL（F4）', src.replace('*「导出任务已创建」*', '*导出成功的提示*'), 1, 'F4')):
    rc, out = run(text)
    ok = rc == want_rc and '前端视角 frontend' in out and (want is None or re.search(r'\| %s \|' % want, out))
    if not ok:
        r = 1
    print('[PASS]' if ok else '[FAIL]', name + ('' if ok else '（exit=%s）' % rc))
PY
t "用例7 前端视角模板示例与 F2 / F3 / F4 反例" 0 $?

[ "$r" = 0 ] && echo "EVAL RUN PASS" || echo "EVAL RUN FAIL"
exit $r

