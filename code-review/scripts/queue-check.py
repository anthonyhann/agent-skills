#!/usr/bin/env python3
"""queue-check.py — 团队 Queue 一致性确定性检查器（零 LLM）

固化自 legacy-rules/checklists/queue-consistency.md + queue-cross-repo-sync.md 的团队事故规则：
  QUEUE-CASE-001  topic → Worker 类名推导闭环（固定算法）
  QUEUE-CASE-002  Worker 文件名大小写敏感比对（用 os.listdir 取磁盘真实文件名）
  QUEUE-CASE-003  常量定义 → conf/*Queue.php 注册 → Worker 文件 三段链路闭环
  QUEUE-CASE-005  add() $ttl 与 conf type 的 TYPE_DELAY 一致性矩阵
  PHP-CORE-016    QueueTopic 常量名值对应 / 调用点禁用字符串字面量
  CLIENT-MODULE   Client::instance() 无参但存在 module 上下文（事故 664c49b01c 模式）
  CROSS-QUEUE     --cross-repo 两仓 Queue 关键文件比对

用法：
  python3 queue-check.py <repo根目录> [--cross-repo <对照仓>] [--format json]
退出码：0=无违规，1=发现违规，2=用法/路径错误
"""
import argparse
import json
import os
import re
import sys

QUEUE_FILES = [
    'service/Queue/Client.php',
    'service/Queue/Worker.php',
    'application/library/QueueTopic.php',
]
CONF_GLOB_DIR = 'conf'

def php_ucwords(s, delimiters):
    """复刻 PHP ucwords(s, delimiters)：按分隔符首字母大写"""
    out, cap = [], True
    for ch in s:
        if cap:
            out.append(ch.upper())
            cap = False
        else:
            out.append(ch)
        if ch in delimiters:
            cap = True
    return ''.join(out)

def derive_worker_class(topic):
    """QUEUE-CASE-001 固定推导算法（与 PHP 逐字一致）：
    strtr(str_replace('_','',ucwords($topic,':_')), ':', '\\\\')"""
    w = php_ucwords(topic, ':_')
    w = w.replace('_', '')
    w = w.replace(':', '\\')
    return w  # 如 delivery:atshop_over_time_tag -> Delivery\AtshopOverTimeTag

def read(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return f.read()
    except OSError:
        return None

def find_class_def(src, class_name):
    """返回 (行号, 实际类名)；class_name 需出现在 class 声明处"""
    for i, line in enumerate(src.splitlines(), 1):
        m = re.search(r'\bclass\s+(\w+)', line)
        if m and m.group(1) == class_name:
            return i, m.group(1)
    return None, None

def find_first_class(src):
    for i, line in enumerate(src.splitlines(), 1):
        m = re.search(r'\bclass\s+(\w+)', line)
        if m:
            return i, m.group(1)
    return None, None

def list_dir_real_case(dirpath):
    """返回目录下真实文件名列表（保留磁盘大小写；目录不存在返回 None）"""
    if not os.path.isdir(dirpath):
        return None
    return os.listdir(dirpath)

def parse_queue_topics(repo):
    """解析 QueueTopic.php：返回 [(常量名, 值, 行号)]"""
    src = read(os.path.join(repo, 'application/library/QueueTopic.php'))
    if src is None:
        return None
    topics = []
    for i, line in enumerate(src.splitlines(), 1):
        m = re.search(r"const\s+(\w+)\s*=\s*'([^']+)'", line)
        if m:
            topics.append((m.group(1), m.group(2), i))
    return topics

def parse_conf_topics(repo):
    """扫描 conf/*Queue.php：返回 {topic值: (type, 文件, 行号)}"""
    result = {}
    conf_dir = os.path.join(repo, CONF_GLOB_DIR)
    if not os.path.isdir(conf_dir):
        return result
    for fn in sorted(os.listdir(conf_dir)):
        if not fn.endswith('Queue.php'):
            continue
        path = os.path.join(conf_dir, fn)
        src = read(path) or ''
        # 提取 use 别名（QueueTopic / Queue 的引入）
        use_map = {}
        for um in re.finditer(r"use\s+([\w\\\\]+)(?:\s+as\s+(\w+))?\s*;", src):
            full, alias = um.group(1), um.group(2)
            use_map[alias or full.rsplit('\\', 1)[-1]] = full
        topic_ref = r"(?:QueueTopic::(\w+)|'([\w:]+)')"
        for m in re.finditer(topic_ref + r"\s*=>\s*\[", src):
            line_no = src[:m.start()].count('\n') + 1
            topic_val = m.group(2) or '__CONST__'
            const_name = m.group(1)
            # 取该条目块
            block_start = m.end()
            nxt = re.search(r"\],?\s*\n\s*(?:" + topic_ref + r"\s*=>|\]\s*\);)", src[block_start:])
            block = src[block_start:block_start + (nxt.start() if nxt else len(src))]
            tm = re.search(r"['\"]?type['\"]?\s*=>\s*(?:Queue\s*::\s*|\\\\?Service\\\\Queue\\\\Queue\s*::\s*)?(\w+)", block)
            result[(const_name or topic_val)] = (tm.group(1) if tm else None, f'{CONF_GLOB_DIR}/{fn}', line_no, const_name)
    return result  # key: 常量名或字面量值

def const_value(topics, key):
    """key 可能是常量名或字面量值，统一解析为值"""
    for name, val, _ in topics or []:
        if name == key or val == key:
            return val, name
    return None, None

def check(repo, cross=None, changed=None):
    v = []  # violations: dict(rule, file, line, level, desc, fix)

    # 增量模式：非核心文件变更时，只保留与变更相关的违规
    changed_norm = {os.path.normpath(p) for p in changed} if changed else None
    core_changed = changed_norm is not None and any(
        p.endswith('QueueTopic.php') or
        (p.replace(os.sep, '/').startswith('conf/') and p.endswith('Queue.php')) or
        p.replace(os.sep, '/') in ('service/Queue/Client.php', 'service/Queue/Worker.php')
        for p in changed_norm)
    changed_str = {p.replace(os.sep, '/') for p in changed_norm} if changed_norm else None

    topics = parse_queue_topics(repo)
    if topics is None:
        v.append(dict(rule='QUEUE-CASE-003', file='application/library/QueueTopic.php', line=0,
                      level='Warning', desc='QueueTopic.php 不存在，跳过 Queue 专项',
                      fix='确认路径或本仓库无 Queue'))
        return v

    conf = parse_conf_topics(repo)
    topics_by_val = {val: (name, ln) for name, val, ln in topics}

    # 预扫描全仓 PHP 源码（供调用点检查 + 增量模式下 add 调用点提取）
    all_php = []
    for top in ('service', 'application', 'library'):
        top_dir = os.path.join(repo, top)
        if os.path.isdir(top_dir):
            for root, _, files in os.walk(top_dir):
                all_php += [os.path.join(root, fn) for fn in files if fn.endswith('.php')]

    # 增量模式：提取变更文件中 add() 调用涉及的 topic 常量（这些常量相关违规必须报）
    changed_topics = set()
    if changed_str and not core_changed:
        add_ref = re.compile(r"add\s*\(\s*(?:\\?Application\\Library\\)?QueueTopic\s*::\s*(\w+)")
        for p in all_php:
            rp = os.path.relpath(p, repo).replace(os.sep, '/')
            if rp not in changed_str:
                continue
            src = read(p) or ''
            for am in add_ref.finditer(src):
                changed_topics.add(am.group(1))

    def keep(rule, const_name, vfile):
        """增量模式过滤：核心变更全保留；否则只留变更文件本身或变更 add 调用涉及的常量"""
        if changed_str is None or core_changed:
            return True
        if vfile.replace(os.sep, '/') in changed_str:
            return True
        return const_name is not None and const_name in changed_topics

    def has_call_site(const_name):
        """常量在非注释行中存在引用（排除定义文件）"""
        needle = f'QueueTopic::{const_name}'
        for p in all_php:
            if os.path.normpath(p) == os.path.normpath(os.path.join(repo, 'application/library/QueueTopic.php')):
                continue
            try:
                with open(p, encoding='utf-8', errors='replace') as f:
                    for line in f:
                        ls = line.strip()
                        if ls.startswith(('//', '*', '/*', '#')):
                            continue
                        if needle in line:
                            return True
            except OSError:
                continue
        return False

    # PHP-CORE-016: 常量名值对应（UPPER_SNAKE <-> module:topic_name）
    for name, val, ln in topics:
        m = re.match(r'^([a-z][a-z0-9]*(?:_[a-z0-9]+)*):([a-z][a-z0-9]*(?:_[a-z0-9]+)*)$', val)
        if not m or val == 'default':
            continue  # action 常量等非 topic
        module, tname = m.group(1), m.group(2)
        expected_const = (module + '_' + tname).upper()
        if name != expected_const:
            v.append(dict(rule='PHP-CORE-016', file='application/library/QueueTopic.php', line=ln,
                          level='Critical', desc=f"常量名 {name} 与值 '{val}' 不对应（期望 {expected_const}）",
                          fix=f"重命名为 {expected_const} 或调整值"))

    # QUEUE-CASE-001/002/003: 推导 + 大小写 + 链路闭环
    for name, val, ln in topics:
        m = re.match(r'^([a-z][a-z0-9]*(?:_[a-z0-9]+)*):([a-z][a-z0-9]*(?:_[a-z0-9]+)*)$', val)
        if not m:
            continue
        worker_cls = derive_worker_class(val)  # 如 Delivery\AtshopOverTimeTag
        rel_parts = ['service', 'Queue', 'Worker'] + worker_cls.split('\\')
        expect_file = '/'.join(rel_parts[:-1]) + '/' + rel_parts[-1] + '.php'
        worker_dir = os.path.join(repo, *rel_parts[:-1])
        base_cls = rel_parts[-1]

        # 003: conf 注册（无调用点则降级为疑似废弃）
        reg = conf.get(name) or conf.get(val)
        if not reg and keep('QUEUE-CASE-003', name, 'application/library/QueueTopic.php'):
            if has_call_site(name):
                v.append(dict(rule='QUEUE-CASE-003', file='application/library/QueueTopic.php', line=ln,
                              level='Critical', desc=f"topic '{val}' 未在 conf/*Queue.php TOPICS 注册且存在调用点，消息将进 Redis 永不消费",
                              fix=f"在 conf/{m.group(1).capitalize()}Queue.php TOPICS 中注册 {name}"))
            else:
                v.append(dict(rule='QUEUE-CASE-003', file='application/library/QueueTopic.php', line=ln,
                              level='Warning', desc=f"topic '{val}' 未注册且无有效调用点，疑似废弃常量",
                              fix=f'确认后删除 {name} 或补齐注册与 Worker'))

        # 001/002: Worker 文件存在性 + 大小写（先精确后大小写不敏感）
        real = list_dir_real_case(worker_dir) or []
        exact = base_cls + '.php' in real
        ci_match = next((f for f in real if f.lower() == (base_cls + '.php').lower()), None) if not exact else None
        if exact:
            # 类名核对（文件名对但类名可能不一致）
            src = read(os.path.join(repo, expect_file)) or ''
            ln_cls, actual_cls = find_class_def(src, base_cls)
            if ln_cls is None:
                _, actual_cls = find_first_class(src)
                if actual_cls and actual_cls != base_cls:
                    v.append(dict(rule='QUEUE-CASE-001', file=expect_file, line=1, level='Critical',
                                  desc=f"Worker 类名与推导不一致：topic '{val}' 期望 {base_cls}，实际 {actual_cls}",
                                  fix=f"类名改为 {base_cls} 或修正 topic 值"))
        elif ci_match and keep('QUEUE-CASE-002', name, expect_file):
            # 文件已存在但名字错：有消费意图，必是事故，恒 Critical
            v.append(dict(rule='QUEUE-CASE-002', file='service/Queue/Worker/' + '/'.join(worker_cls.split('\\')[:-1]) + '/' + ci_match,
                          line=1, level='Critical',
                          desc=f"Worker 文件名大小写不一致：topic '{val}' 推导期望类 {base_cls}（文件 {base_cls}.php），实际为 {ci_match}，Linux 上 class_exists 失败、Worker 无法消费",
                          fix=f"重命名为 {base_cls}.php 并同步类名/命名空间"))
        elif has_call_site(name) and keep('QUEUE-CASE-003', name, expect_file):
            v.append(dict(rule='QUEUE-CASE-003', file=expect_file, line=0, level='Critical',
                          desc=f"topic '{val}' 推导期望 Worker {worker_cls.replace(chr(92), '.')} 不存在（期望文件 {expect_file}）且存在调用点",
                          fix=f"创建 {expect_file}，类名 {base_cls}"))

    # QUEUE-CASE-005: add($ttl) vs conf type
    add_pat = re.compile(r"Client\s*::\s*instance\s*\([^)]*\)\s*(?:->\s*\w+\s*\(\s*\d*\s*\)\s*)?->\s*add\s*\(([^)]*)\)", re.S)
    client_files = []
    for root, _, files in os.walk(os.path.join(repo, 'service')):
        for fn in files:
            if fn.endswith('.php'):
                client_files.append(os.path.join(root, fn))
    for path in sorted(client_files):
        rel = os.path.relpath(path, repo).replace(os.sep, '/')
        if changed_str is not None and not core_changed and rel not in changed_str:
            continue  # 增量模式：只检查变更文件中的 add 调用
        src = read(path) or ''
        for am in add_pat.finditer(src):
            line_no = src[:am.start()].count('\n') + 1
            args = [a.strip() for a in am.group(1).split(',')]
            if len(args) < 4:
                continue
            topic_arg, ttl_arg = args[0], args[3]
            tm = re.match(r"QueueTopic\s*::\s*(\w+)", topic_arg) or re.match(r"\\?QueueTopic\s*::\s*(\w+)", topic_arg)
            if tm:
                tval, _ = const_value(topics, tm.group(1))
            else:
                tval = topic_arg.strip("'\"")
            if not tval or ':' not in str(tval):
                continue
            # ttl 判定：字面正数或变量（按最严格，变量视为 >0）
            ttl_num = re.match(r'^\d+$', ttl_arg)
            if ttl_num is None and not re.match(r'^\$?\w', ttl_arg):
                continue
            is_delay = ttl_num is not None and int(ttl_arg) > 0 or ttl_num is None
            if not is_delay:
                continue
            reg = conf.get(str(tval)) or next(((k2) for k2 in conf if const_value(topics, k2)[0] == tval), None)
            reg_info = conf.get(reg) if reg else None
            reg_type = reg_info[0] if reg_info else None
            if reg_type and reg_type != 'TYPE_DELAY':
                v.append(dict(rule='QUEUE-CASE-005', file=rel, line=line_no, level='Critical',
                              desc=f"add() 传 ttl={ttl_arg}>0 但 topic '{tval}' conf 中 type={reg_type}（{reg_info[1]}），延迟消息将不被消费、队列积压",
                              fix=f"将 {reg_info[1]} 中该 topic 的 type 改为 Queue::TYPE_DELAY，或去掉 add() 的 ttl 参数"))
            elif not reg_type and reg:
                v.append(dict(rule='QUEUE-CASE-005', file=rel, line=line_no, level='Warning',
                              desc=f"add() 传 ttl>0 但 topic '{tval}' 的 conf 注册未解析出 type，请人工确认",
                              fix='确认 conf 中该 topic 的 type 配置'))

    # CLIENT-MODULE: 仅检查 service/Queue/ 核心路径（Worker/Client 重试投递是事故高发区，业务调用方噪声大）
    queue_core = [p for p in client_files if os.sep + 'Queue' + os.sep in p]
    for path in sorted(queue_core):
        rel = os.path.relpath(path, repo).replace(os.sep, '/')
        if changed_str is not None and not core_changed and rel not in changed_str:
            continue  # 增量模式：只检查变更文件
        src = read(path) or ''
        rel = os.path.relpath(path, repo)
        has_module_ctx = re.search(r'\$_module\b|self\s*::\s*\$_module', src) is not None
        for im in re.finditer(r"Client\s*::\s*instance\s*\(\s*\)", src):
            line_no = src[:im.start()].count('\n') + 1
            level, desc = ('Critical', 'Client::instance() 无参调用，但本文件存在 $_module 上下文：将落到硬编码默认 module，多模块部署时消息投错队列（事故 664c49b01c 模式）') if has_module_ctx else ('Warning', 'Client::instance() 无参调用，若存在多 module 部署请显式传 module')
            fix = '改为 Client::instance(self::$_module)' if has_module_ctx else '确认后改为 Client::instance(<module>)'
            v.append(dict(rule='CLIENT-MODULE', file=rel, line=line_no, level=level, desc=desc, fix=fix))
            break  # 每文件报一次

    # 跨仓对比（关键文件单独报，Worker 目录内容差异聚合汇总防噪声）
    if cross:
        queue_paths = set(QUEUE_FILES)
        for repo_root in (repo, cross):
            wdir = os.path.join(repo_root, 'service/Queue/Worker')
            if os.path.isdir(wdir):
                for root, _, files in os.walk(wdir):
                    for fn in files:
                        queue_paths.add(os.path.relpath(os.path.join(root, fn), repo_root))
            cdir = os.path.join(repo_root, 'conf')
            if os.path.isdir(cdir):
                for fn in os.listdir(cdir):
                    if fn.endswith('Queue.php'):
                        queue_paths.add(f'conf/{fn}')
        worker_diffs = []
        for rel_p in sorted(queue_paths):
            a, b = read(os.path.join(repo, rel_p)), read(os.path.join(cross, rel_p))
            is_core = rel_p in QUEUE_FILES or rel_p.startswith('conf/')
            if a is None and b is not None:
                v.append(dict(rule='CROSS-QUEUE', file=rel_p, line=0, level='Critical',
                              desc=f'跨仓缺失：{os.path.basename(cross)} 侧存在，本仓缺失', fix=f'同步 {rel_p}'))
            elif b is None and a is not None:
                if is_core:
                    v.append(dict(rule='CROSS-QUEUE', file=rel_p, line=0, level='Warning',
                                  desc=f'仅本仓存在（{os.path.basename(cross)} 侧无此文件），确认是否需同步', fix='人工确认'))
            elif a is not None and a != b:
                if is_core:
                    v.append(dict(rule='CROSS-QUEUE', file=rel_p, line=0, level='Critical',
                                  desc=f'关键 Queue 文件跨仓内容不一致：与 {os.path.basename(cross)} 侧 diff', fix=f'比对本仓与 {cross} 的 {rel_p}'))
                else:
                    worker_diffs.append(rel_p)
        if worker_diffs:
            preview = '、'.join(worker_diffs[:10])
            more = f' 等 {len(worker_diffs)} 个' if len(worker_diffs) > 10 else ''
            v.append(dict(rule='CROSS-QUEUE', file='service/Queue/Worker/**', line=0, level='Warning',
                          desc=f'{len(worker_diffs)} 个 Worker 文件与 {os.path.basename(cross)} 侧内容不一致（{preview}{more}）',
                          fix='按需逐个比对，重点关注近期变更的 topic 对应 Worker'))
    return v

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('repo', help='仓库根目录')
    ap.add_argument('--cross-repo', dest='cross', help='对照仓库路径（跨仓比对）')
    ap.add_argument('--paths', nargs='*', help='增量模式：本次变更的文件列表（仅检查相关违规；核心 Queue 文件变更时自动全量）')
    ap.add_argument('--format', choices=['text', 'json'], default='text')
    args = ap.parse_args()

    if not os.path.isdir(args.repo):
        print(f'OCR_QUEUE_ERROR: 仓库路径不存在 {args.repo}', file=sys.stderr)
        sys.exit(2)
    if args.cross and not os.path.isdir(args.cross):
        print(f'OCR_QUEUE_ERROR: 对照仓库路径不存在 {args.cross}', file=sys.stderr)
        sys.exit(2)

    v = check(args.repo, args.cross, args.paths)
    if args.format == 'json':
        print(json.dumps({'violations': v, 'total': len(v)}, ensure_ascii=False, indent=1))
    else:
        if not v:
            print('Queue 一致性检查通过：0 违规')
        by_rule = {}
        for item in v:
            by_rule.setdefault(item['rule'], []).append(item)
        for rule in sorted(by_rule):
            for item in by_rule[rule]:
                print(f"[{item['level']}] {item['rule']} | {item['file']}:{item['line']}")
                print(f"  现象：{item['desc']}")
                print(f"  修复：{item['fix']}")
        print(f'共 {len(v)} 条违规（Critical {sum(1 for x in v if x["level"]=="Critical")} / Warning {sum(1 for x in v if x["level"]=="Warning")}）')
    sys.exit(1 if v else 0)

if __name__ == '__main__':
    main()
