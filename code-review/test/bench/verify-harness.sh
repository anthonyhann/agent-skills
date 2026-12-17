#!/usr/bin/env bash
# verify-harness.sh — 薄 harness 回归验证（lint/死链/语法/bench 能力）
set -uo pipefail
cd "$(dirname "$0")/../.."
FAIL=0

echo "=== 1. lint 复检 ==="
( cd .. && python3 skill-linter/scripts/check.py 2>&1 | grep -E "code-review" )

echo "=== 2. 死链复扫 ==="
python3 - <<'EOF'
import re, os
dead = []
SKIP_PREFIX = ('OCR_LLM_', 'ANTHROPIC_', 'http')
# 仅检查「疑似本 skill 相对路径」的反引号引用：含 / 或以扩展名结尾，
# 排除环境变量、URL、目标仓库内路径（.php/.go/.vue/.proto/.phtml/.js/.css）
TARGET_EXT = ('.md', '.json', '.sh', '.py', '.mjs', '.yaml')
for doc in ['SKILL.md', 'README.md', 'USAGE.md']:
    src = open(doc).read()
    for m in re.finditer(r'`([a-zA-Z][\w/.-]*?)`', src):
        p = m.group(1)
        if p.startswith(SKIP_PREFIX):
            continue
        base = p.split()[0].rstrip('/')
        if base.startswith('scripts/'):
            pass  # 保持完整相对路径
        elif re.match(r'^[\w.-]+\.(com|cn|io|org|net)(/|$)', base):
            continue  # 域名形态的 URL
        elif '/' not in base and not base.endswith(TARGET_EXT):
            continue  # 裸文件名（多为内联命令片段/仓内路径），跳过
        elif base.endswith(('.php', '.go', '.vue', '.proto', '.phtml', '.js', '.css')):
            continue  # 目标仓库内路径，非本 skill 文件
        elif '/' not in base and (os.path.exists('scripts/' + base) or os.path.exists('rules/' + base)):
            continue  # 内联命令中的裸文件名（实际在 scripts/ 或 rules/ 下）
        if not os.path.exists(base):
            dead.append((doc, p))
print('死链:', dead if dead else '无 ✅')
EOF

echo "=== 3. evals yaml 语法 ==="
python3 -c "
import yaml, os
for f in ['evals/eval.yaml'] + ['evals/cases/' + x for x in os.listdir('evals/cases')]:
    yaml.safe_load(open(f)); print('OK', f)
"

echo "=== 4. test-prompts json ==="
python3 -c "import json; json.load(open('test-prompts.json')); print('OK')"

echo "=== 5. bench 能力回归 ==="
python3 scripts/queue-check.py test/bench/repo | tail -1
node scripts/report.mjs /tmp/ocr-c1.json 2>&1 | tail -1
