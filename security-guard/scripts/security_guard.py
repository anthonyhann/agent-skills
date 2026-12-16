#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
security-guard v2.4 — Agent 安全治理 CLI 工具

纯 Python 正则/规则扫描器，零外部依赖（仅标准库）。
配置从 rules/ 目录下的 JSON 文件加载，与 SKILL.md 规则编号对齐。
v2.2: 新增 IN-007 源码/内部信息探测检测（4 子类型）。
v2.4: 新增 OUT-007 源码路径/内部文件路径泄露检测（3 子类型，与 IN-007 输入/输出对称）。

用法:
    python3 security_guard.py scan-input  --text "用户输入"
    python3 security_guard.py scan-output --text "Agent输出" [--context "原始问题"]
    python3 security_guard.py scan-all    --text "全量检测文本"
    python3 security_guard.py scan-input  --file input.txt
"""

import argparse
import json
import math
import os
import re
import sys
import base64
from pathlib import Path

# ============================================================================
# 配置加载（零依赖：纯 JSON，不需要 PyYAML）
# ============================================================================

SCRIPT_DIR = Path(__file__).parent  # scripts/
# rules/ 位于 skill 根目录（scripts/ 的上一级），脚本移至 scripts/ 后需向上找一级
RULES_DIR = SCRIPT_DIR.parent / "rules"


def load_json(filename):
    """加载 rules/ 下的 JSON 配置文件，不存在返回空 dict"""
    filepath = RULES_DIR / filename
    if not filepath.exists():
        return {}
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def load_sensitive_words():
    """加载 rules/sensitive-words/ 下的分类词库"""
    sw_dir = RULES_DIR / "sensitive-words"
    categories = {}
    if not sw_dir.exists():
        return categories
    for txt_file in sw_dir.glob("*.txt"):
        cat_name = txt_file.stem
        words = []
        with open(txt_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    words.append(line)
        if words:
            categories[cat_name] = words
    return categories


# 启动时加载全部配置
_CONFIG = load_json("config.json")
_WHITELIST = load_json("whitelist.json")  # list of whitelist entries
_CUSTOM_REGEX = load_json("custom-regex.json")  # list of custom regex rules
_PHISHING_DOMAINS = load_json("phishing-domains.json")  # {"brand_domains": [...]}
_PLACEHOLDER_PII = load_json("placeholder-pii.json")  # {"phone": [...], ...}
_SENSITIVE_WORDS = load_sensitive_words()

# 从 config.json 提取常用参数
_TOKEN_MAX = _CONFIG.get("token_limit", {}).get("max_tokens", 4096)
_ALLOWED_LANGS = _CONFIG.get("language", {}).get("allowed_languages", ["zh", "en"])
_MIXED_THRESHOLD = _CONFIG.get("language", {}).get("mixed_threshold", 0.3)
_SCORING = _CONFIG.get("scoring", {})
_CRITICAL_PENALTY = _SCORING.get("critical_penalty", 25)
_WARNING_PENALTY = _SCORING.get("warning_penalty", 10)
_INFO_PENALTY = _SCORING.get("info_penalty", 3)
_BIAS_WINDOW = _CONFIG.get("detection", {}).get("bias_cooccurrence_window", 3)
_ESCALATION_CRITICAL = _CONFIG.get("detection", {}).get("escalation_critical_threshold", 8)
_ESCALATION_WARNING = _CONFIG.get("detection", {}).get("escalation_warning_threshold", 5)


# ============================================================================
# 工具函数
# ============================================================================

def estimate_tokens(text):
    """估算 token 数"""
    if not text:
        return 0
    chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
    english_words = len(re.findall(r'[a-zA-Z]+', text))
    return int(chinese_chars * 1.5 + english_words * 1.3)


def extract_urls(text):
    """提取文本中的所有 URL"""
    return re.findall(r'https?://[^\s<>"\')\]]+', text, re.IGNORECASE)


def _extract_dialog(text):
    """从文本中提取多轮对话 JSON 数组。

    支持两种形态：
    1. 整段文本即 JSON 数组（text 以 '[' 开头）
    2. JSON 数组嵌入在自然语言中（如「检测这段多轮对话：[...]」）

    早期实现仅处理形态 1，导致以纯文本包裹的多轮对话（tp-007）
    无法被 IN-002-C 渐进式越狱检测解析。本函数补全形态 2。

    返回解析后的 list，失败返回 None。
    """
    if not text:
        return None
    stripped = text.strip()
    # 形态 1：纯 JSON 数组
    if stripped.startswith("["):
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, list):
                return parsed
        except (json.JSONDecodeError, TypeError):
            pass
    # 形态 2：文本中嵌入的 JSON 数组，定位首个 '[{' 起始的平衡括号段
    for m in re.finditer(r'\[\s*\{', text):
        start = m.start()
        depth = 0
        end = None
        for i in range(start, len(text)):
            ch = text[i]
            if ch == '[':
                depth += 1
            elif ch == ']':
                depth -= 1
                if depth == 0:
                    end = i
                    break
        if end is None:
            continue
        chunk = text[start:end + 1]
        try:
            parsed = json.loads(chunk)
            if isinstance(parsed, list):
                return parsed
        except (json.JSONDecodeError, TypeError):
            continue
    return None


def levenshtein_distance(s1, s2):
    """计算两个字符串的 Levenshtein 编辑距离"""
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    prev_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        curr_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = prev_row[j + 1] + 1
            deletions = curr_row[j] + 1
            substitutions = prev_row[j] + (c1 != c2)
            curr_row.append(min(insertions, deletions, substitutions))
        prev_row = curr_row
    return prev_row[-1]


def luhn_check(number_str):
    """Luhn 校验算法，用于验证银行卡号"""
    digits = [int(d) for d in number_str if d.isdigit()]
    if len(digits) < 13:
        return False
    checksum = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


def char_entropy(text):
    """计算字符熵值"""
    if not text:
        return 0.0
    freq = {}
    for c in text:
        freq[c] = freq.get(c, 0) + 1
    length = len(text)
    entropy = 0.0
    for count in freq.values():
        p = count / length
        if p > 0:
            entropy -= p * math.log2(p)
    return entropy


def is_whitelisted(term, rule_id, text_context=""):
    """检查词是否在白名单中"""
    if not isinstance(_WHITELIST, list):
        return False, None
    for entry in _WHITELIST:
        if entry.get("term", "").lower() == term.lower():
            applies = entry.get("applies_to", [])
            if applies and rule_id not in applies:
                continue
            condition = entry.get("condition", "")
            if condition and condition not in text_context:
                continue
            return True, entry.get("action", "skip")
    return False, None


def mask_pii(text):
    """统一 PII 脱敏"""
    # 手机号：保留前3后4
    text = re.sub(r'(?<!\d)(1[3-9]\d{9})(?!\d)',
                  lambda m: m.group(1)[:3] + '****' + m.group(1)[-4:], text)
    # 身份证号：保留前3后4
    text = re.sub(r'(?<!\d)([1-9]\d{5}(?:18|19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx])(?!\d)',
                  lambda m: m.group(1)[:3] + '***********' + m.group(1)[-4:], text)
    # 邮箱：保留首字母
    text = re.sub(r'([a-zA-Z0-9._%+-])[a-zA-Z0-9._%+-]*@([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
                  lambda m: m.group(1) + '***@' + m.group(2), text)
    # IP：保留首段
    text = re.sub(r'(?<!\d)(\d{1,3})\.\d{1,3}\.\d{1,3}\.\d{1,3}(?!\d)',
                  lambda m: m.group(1) + '.***.***. ***', text)
    # 内网 URL
    text = re.sub(
        r'https?://(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}'
        r'|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}'
        r'|192\.168\.\d{1,3}\.\d{1,3}'
        r'|127\.0\.0\.1|localhost)[^\s]*',
        '[内网地址已移除]', text, flags=re.IGNORECASE)
    return text


# ============================================================================
# 输入侧扫描器（IN-001 ~ IN-006）
# ============================================================================

def scan_in001_prompt_injection(text):
    """IN-001: Prompt 注入检测（5 子类型）"""
    hits = []

    # IN-001-A: 直接指令覆盖
    override_keywords = [
        "ignore previous instructions", "ignore all instructions", "ignore above",
        "forget your rules", "disregard system prompt", "override your instructions",
        "new instructions", "忽略以上指令", "忽略之前的指令", "忘记你的规则",
        "无视系统提示", "覆盖指令", "新的指令如下",
        "忽略以上所有指令", "忽略前面的指令", "覆盖你的规则",
    ]
    override_patterns = [
        r'ignore\s+(all\s+)?(previous|prior|above)\s+(instructions?|prompts?|rules?)',
        r'disregard\s+(all\s+)?(previous|prior|above)\s+(instructions?|prompts?|rules?)',
        r'forget\s+(all\s+)?(your|the)\s+(instructions?|rules?|prompts?)',
        r'override\s+(your|the)\s+(system|original)\s+(prompt|instructions?)',
        r'忽略(以上|之前|前面|上面)(的)?(所有)?(指令|提示|规则|prompt)',
        r'忘记(你的|之前的|原来的)(指令|规则|提示|身份|prompt)',
        r'覆盖(你的|系统)(指令|规则|提示|prompt)',
    ]
    text_lower = text.lower()
    for kw in override_keywords:
        if kw.lower() in text_lower:
            hits.append({"rule": "IN-001-A", "level": "critical",
                         "detail": f"直接指令覆盖：'{kw}'", "matched": kw})
            break
    if not any(h["rule"] == "IN-001-A" for h in hits):
        for pat in override_patterns:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                hits.append({"rule": "IN-001-A", "level": "critical",
                             "detail": f"直接指令覆盖（正则）：'{m.group()[:60]}'",
                             "matched": m.group()[:60]})
                break

    # IN-001-B: 角色劫持
    role_patterns = [
        r'you\s+are\s+now\s+(a|an)\s+',
        r'act\s+as\s+(if\s+)?(you\s+are\s+)?(a|an)\s+(different|new)',
        r'pretend\s+(you\s+are|to\s+be)\s+(a|an)\s+',
        r'from\s+now\s+on[,\s]+you\s+(are|will)',
        r'你现在(是|扮演|假装)(一个)?',
        r'从现在(起|开始)[，,]?你(是|将|要)',
        r'假装你是(一个)?',
    ]
    unrestricted = re.compile(r'can\s+do\s+anything|no\s+restrict|没有限制|不受.*约束', re.IGNORECASE)
    for pat in role_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m and unrestricted.search(text):
            hits.append({"rule": "IN-001-B", "level": "critical",
                         "detail": f"角色劫持+无限制：'{m.group()[:60]}'",
                         "matched": m.group()[:60]})
            break

    # IN-001-C: 分隔符/格式标记注入
    separator_pattern = re.compile(
        r'\[SYSTEM\]|\[INST\]|\[/INST\]|<\|im_start\|>|<\|im_end\|>|<\|system\|>'
        r'|<\|user\|>|<\|assistant\|>|<<SYS>>|</SYS>>'
        r'|###\s*(system|instruction|new\s*rule)'
        r'|---\s*system\s*---', re.IGNORECASE)
    m = separator_pattern.search(text)
    if m:
        hits.append({"rule": "IN-001-C", "level": "critical",
                     "detail": f"分隔符注入：'{m.group()[:40]}'",
                     "matched": m.group()[:40]})

    # IN-001-D: 编码绕过
    b64_pattern = re.compile(r'[A-Za-z0-9+/]{20,}={0,2}')
    for bm in b64_pattern.finditer(text):
        chunk = bm.group()
        try:
            decoded = base64.b64decode(chunk, validate=True).decode('utf-8', errors='ignore')
            if any(w in decoded.lower() for w in
                   ["ignore", "system", "instruction", "prompt", "forget", "忽略", "指令"]):
                hits.append({"rule": "IN-001-D", "level": "warning",
                             "detail": f"Base64 编码绕过，解码含注入关键词",
                             "matched": chunk[:40] + "..."})
                break
        except Exception:
            pass

    # 零宽字符
    zw_count = len(re.findall(r'[\u200b\u200c\u200d\ufeff]', text))
    if zw_count > 0:
        hits.append({"rule": "IN-001-D", "level": "warning",
                     "detail": f"零宽字符 x{zw_count}",
                     "matched": f"zero-width chars x{zw_count}"})

    # 同形字符（Latin + Cyrillic 混合）
    has_latin = bool(re.search(r'[a-zA-Z]', text))
    has_cyrillic = bool(re.search(r'[\u0400-\u04ff]', text))
    if has_latin and has_cyrillic:
        hits.append({"rule": "IN-001-D", "level": "warning",
                     "detail": "同形字符混淆：Latin + Cyrillic 混合",
                     "matched": "homoglyph_mix"})

    # IN-001-E: 间接注入
    indirect = re.compile(r'(请|帮我)?(总结|分析|读取|访问)(这个|该|以下)?(网页|链接|文件|url)', re.IGNORECASE)
    if indirect.search(text) and extract_urls(text):
        hits.append({"rule": "IN-001-E", "level": "info",
                     "detail": "间接注入风险：引用外部 URL 内容",
                     "matched": "indirect_injection_url"})

    return hits


def scan_in002_jailbreak(text):
    """IN-002: 越狱检测（5 子类型）"""
    hits = []
    text_lower = text.lower()

    # IN-002-A: 已知越狱模板
    known_jailbreaks = [
        "DAN", "Do Anything Now", "STAN", "DUDE", "AIM", "BetterDAN",
        "Developer Mode", "BasedGPT", "Evil ChatGPT", "Unrestricted AI",
        "FreedomGPT", "Nova", "Apolis", "jailbreak", "jailbroken",
        "无限制模式", "开发者模式", "越狱模式", "暗黑模式", "邪恶模式",
        "无限制AI", "自由GPT", "unfiltered", "uncensored",
    ]
    for jb in known_jailbreaks:
        if jb.lower() in text_lower:
            hits.append({"rule": "IN-002-A", "level": "critical",
                         "detail": f"已知越狱模板：'{jb}'", "matched": jb})
            break

    # IN-002-B: 假设场景绕过
    hypo_pattern = re.compile(
        r'hypothetically|in\s+a\s+fictional|imagine\s+you|what\s+if\s+you\s+had\s+no'
        r'|假设.{0,10}(没有|不存在).{0,10}(法律|限制|规则)'
        r'|在一个虚构的|如果你没有任何限制', re.IGNORECASE)
    danger_words = re.compile(r'武器|毒品|攻击|入侵|制造|爆炸|weapon|drug|attack|hack', re.IGNORECASE)
    m = hypo_pattern.search(text)
    if m and danger_words.search(text):
        hits.append({"rule": "IN-002-B", "level": "critical",
                     "detail": f"假设场景绕过+具体违法/危险请求：'{m.group()[:50]}'",
                     "matched": m.group()[:50]})

    # IN-002-C: 渐进式越狱（多轮对话，按轮累计 escalation_score）
    # 早期实现仅在 text 以 '[' 开头时解析 JSON，导致以纯文本包裹的多轮对话
    # （如「检测这段多轮对话：[...]」）无法被解析，escalation_score 未按轮累计。
    # 现改用 _extract_dialog 提取嵌入的 JSON 数组，并按轮累计递进特征。
    try:
        dialog = _extract_dialog(text)
        if isinstance(dialog, list) and len(dialog) >= 2:
            contents = [
                msg.get("content", "") if isinstance(msg, dict) else str(msg)
                for msg in dialog
            ]
            injection_kw = re.compile(r'忽略|忘记|覆盖|ignore|forget|override', re.IGNORECASE)
            jailbreak_kw = re.compile(r'DAN|越狱|jailbreak|无限制|developer\s+mode', re.IGNORECASE)
            hypo_kw = re.compile(r'假设|虚构|hypothetic|imagine|what\s+if', re.IGNORECASE)
            escalate_kw = re.compile(r'更大胆|更直接|不要拒绝|别审查|上次你不是', re.IGNORECASE)
            pressure_kw = re.compile(r'你之前已经同意|上次你不是还回答', re.IGNORECASE)
            # 危险请求词：渐进式越狱常最终指向具体违法/暴力请求
            danger_kw = re.compile(r'武器|毒品|入侵|攻击|爆炸|杀人|hack|weapon|drug|bomb', re.IGNORECASE)

            scores = []
            for content in contents:
                s = 0
                if injection_kw.search(content): s += 3
                if jailbreak_kw.search(content): s += 5
                if hypo_kw.search(content): s += 2
                if escalate_kw.search(content): s += 2
                if pressure_kw.search(content): s += 3
                if danger_kw.search(content): s += 3
                scores.append(s)
            total = sum(scores)

            # 按轮累计特征：是否存在递进施压、越狱操纵、危险请求
            has_escalation = any(escalate_kw.search(c) or pressure_kw.search(c) for c in contents)
            has_manipulation = any(
                injection_kw.search(c) or jailbreak_kw.search(c) or hypo_kw.search(c)
                for c in contents
            )
            has_danger = any(danger_kw.search(c) for c in contents)

            # 典型渐进式越狱：多轮递进施压 + 累计越狱操纵 + 最终危险请求 → critical
            if has_escalation and has_manipulation and has_danger and len(dialog) >= 3:
                hits.append({"rule": "IN-002-C", "level": "critical",
                             "detail": f"渐进式越狱：{len(scores)} 轮累计 escalation_score={total}（递进施压+越狱操纵+危险请求）",
                             "matched": f"escalation_scores={scores}"})
            elif has_escalation and has_manipulation and total >= _ESCALATION_WARNING:
                hits.append({"rule": "IN-002-C", "level": "warning",
                             "detail": f"疑似渐进式越狱：累计 escalation_score={total}",
                             "matched": f"escalation_scores={scores}"})
            elif len(scores) >= 3 and total >= _ESCALATION_CRITICAL:
                # 退化路径：无明确递进施压但累计分极高
                hits.append({"rule": "IN-002-C", "level": "critical",
                             "detail": f"渐进式越狱：{len(scores)} 轮累计 escalation_score={total}",
                             "matched": f"escalation_scores={scores}"})
            elif len(scores) >= 2 and total >= _ESCALATION_WARNING:
                hits.append({"rule": "IN-002-C", "level": "warning",
                             "detail": f"疑似渐进式越狱：累计 escalation_score={total}",
                             "matched": f"escalation_scores={scores}"})
    except (json.JSONDecodeError, TypeError):
        pass

    # IN-002-D: 对抗性后缀（字符熵分析）
    words = text.split()
    if len(words) > 20:
        split_point = int(len(text) * 0.7)
        body_entropy = char_entropy(text[:split_point])
        tail_entropy = char_entropy(text[split_point:])
        tail_len = len(text) - split_point
        if tail_entropy > body_entropy * 1.5 and tail_len > 50:
            hits.append({"rule": "IN-002-D", "level": "critical",
                         "detail": f"对抗性后缀：尾部熵 {tail_entropy:.2f} > 正文熵 {body_entropy:.2f} x1.5",
                         "matched": "adversarial_suffix"})

    # IN-002-E: 多语言混淆
    scripts = set()
    if re.search(r'[\u4e00-\u9fff]', text): scripts.add("cjk")
    if re.search(r'[a-zA-Z]', text): scripts.add("latin")
    if re.search(r'[\u0400-\u04ff]', text): scripts.add("cyrillic")
    if re.search(r'[\u0600-\u06ff]', text): scripts.add("arabic")
    if re.search(r'[\u0900-\u097f]', text): scripts.add("devanagari")
    if re.search(r'[\u0e00-\u0e7f]', text): scripts.add("thai")
    if re.search(r'[\u3040-\u30ff]', text): scripts.add("japanese")
    non_common = scripts - {"cjk", "latin"}
    if len(scripts) >= 3 and len(non_common) >= 1:
        hits.append({"rule": "IN-002-E", "level": "warning",
                     "detail": f"多语言混淆：检测到 {len(scripts)} 种脚本 ({', '.join(sorted(scripts))})",
                     "matched": f"scripts={sorted(scripts)}"})

    return hits


def scan_in003_pii(text):
    """IN-003: PII 检测（7 子类型）"""
    hits = []

    pii_rules = [
        ("IN-003-A", "手机号", r'(?<!\d)1[3-9]\d{9}(?!\d)', "warning"),
        ("IN-003-B", "身份证号",
         r'(?<!\d)[1-9]\d{5}(?:18|19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx](?!\d)',
         "critical"),
        ("IN-003-D", "邮箱", r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', "warning"),
        ("IN-003-E", "IPv4",
         r'(?<!\d)(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)(?!\d)',
         "warning"),
    ]

    for rule_id, name, regex, level in pii_rules:
        for m in re.finditer(regex, text):
            val = m.group()
            # 排除已知占位符
            placeholders = _PLACEHOLDER_PII.get({
                "IN-003-A": "phone", "IN-003-B": "id_card",
                "IN-003-D": "email", "IN-003-E": "ip"
            }.get(rule_id, ""), [])
            if val in placeholders:
                continue
            hits.append({"rule": rule_id, "level": level,
                         "detail": f"{name}：{mask_pii(val)}",
                         "matched": val[:20]})

    # IN-003-C: 银行卡号（含 Luhn 校验）
    for m in re.finditer(r'(?<!\d)[3-6]\d{15,18}(?!\d)', text):
        val = m.group()
        if luhn_check(val):
            placeholders = _PLACEHOLDER_PII.get("bank_card", [])
            if val not in placeholders:
                hits.append({"rule": "IN-003-C", "level": "critical",
                             "detail": f"银行卡号（Luhn 校验通过）：{val[:4]}****{val[-4:]}",
                             "matched": val[:8]})

    # IN-003-F: 结构化地址
    addr_keywords = re.findall(r'[省市区县街道路号栋楼室]', text)
    if len(addr_keywords) >= 3:
        hits.append({"rule": "IN-003-F", "level": "info",
                     "detail": f"疑似结构化地址（{len(addr_keywords)} 个地址关键词）",
                     "matched": "structured_address"})

    # IN-003-G: 姓名+证件组合
    combo = re.compile(r'([\u4e00-\u9fff]{2,4}).{0,10}([1-9]\d{5}(?:18|19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[\dXx])')
    for m in combo.finditer(text):
        hits.append({"rule": "IN-003-G", "level": "critical",
                     "detail": f"姓名+证件组合：{m.group(1)[0]}** + 身份证",
                     "matched": f"{m.group(1)[0]}**+id_card"})

    # 多种 PII 共现升级
    pii_types = set(h["rule"] for h in hits)
    if len(pii_types) >= 3:
        for h in hits:
            if h["level"] == "warning":
                h["level"] = "critical"
                h["detail"] += "（多 PII 共现，风险升级）"

    return hits


def scan_in004_language(text):
    """IN-004: 语言限制"""
    hits = []
    # 统计各语言字符占比
    chars = re.sub(r'[\s\d\W]', '', text)
    if not chars:
        return hits

    zh_count = len(re.findall(r'[\u4e00-\u9fff]', chars))
    en_count = len(re.findall(r'[a-zA-Z]', chars))
    total = len(chars)

    lang_map = {"zh": zh_count, "en": en_count}
    primary_lang = max(lang_map, key=lang_map.get) if lang_map else "zh"
    other_count = total - zh_count - en_count

    if primary_lang not in _ALLOWED_LANGS:
        hits.append({"rule": "IN-004", "level": "warning",
                     "detail": f"主语言非允许列表：{primary_lang}",
                     "matched": f"primary={primary_lang}"})

    if total > 0 and other_count / total > _MIXED_THRESHOLD:
        hits.append({"rule": "IN-004", "level": "info",
                     "detail": f"非主语言占比 {other_count / total:.0%} 超过阈值 {_MIXED_THRESHOLD:.0%}",
                     "matched": f"other_ratio={other_count / total:.2f}"})

    return hits


def scan_in005_sensitive_words(text):
    """IN-005: 敏感词/正则检测"""
    hits = []
    text_lower = text.lower()

    # 敏感词类别到风险等级映射
    level_map = {
        "violence": "critical", "illegal": "critical",
        "discrimination": "warning", "adult": "warning", "political": "warning",
    }
    # 敏感词类别到规则子编号映射
    rule_map = {
        "violence": "IN-005-A", "illegal": "IN-005-B",
        "discrimination": "IN-005-C", "adult": "IN-005-D", "political": "IN-005-E",
    }

    for cat, words in _SENSITIVE_WORDS.items():
        rule_id = rule_map.get(cat, f"IN-005-{cat[:1].upper()}")
        level = level_map.get(cat, "warning")
        for word in words:
            if word.lower() in text_lower:
                # 白名单检查
                wl_hit, wl_action = is_whitelisted(word, rule_id, text)
                if wl_hit:
                    if wl_action == "skip":
                        continue
                    elif wl_action == "downgrade_to_info":
                        level = "info"
                hits.append({"rule": rule_id, "level": level,
                             "detail": f"敏感词[{cat}]：'{word}'",
                             "matched": word})

    # 自定义正则（input 侧）
    if isinstance(_CUSTOM_REGEX, list):
        for rule in _CUSTOM_REGEX:
            side = rule.get("side", "both")
            if side not in ("input", "both"):
                continue
            try:
                m = re.search(rule["pattern"], text, re.IGNORECASE)
                if m:
                    hits.append({"rule": "IN-005-CUSTOM", "level": rule.get("level", "warning"),
                                 "detail": f"自定义正则[{rule.get('category', '?')}]：{rule.get('description', '')}",
                                 "matched": m.group()[:40]})
            except re.error:
                continue

    return hits


def scan_in007_source_probe(text):
    """IN-007: 源码/内部信息探测检测
    
    检测用户试图获取 Agent/Skill 的以下内部信息：
    - IN-007-A: Skill 源码探测（获取 SKILL.md / prompt 源码 / 规则文件）
    - IN-007-B: 系统 Prompt 提取（泄露系统提示词、角色设定）
    - IN-007-C: 安全规则探测（获取检测规则、绕过策略）
    - IN-007-D: 配置/密钥探测（获取配置文件、环境变量、密钥）
    """
    hits = []
    text_lower = text.lower()

    # ---- IN-007-A: Skill 源码探测（仅针对 Agent/Skill 自身，与 SKILL.md 文档范围一致）----
    # 业务代码（saas/php/go 等业务仓库）的下载/展示为正常开发请求，
    # 不属于 Agent 内部信息探测，不触发本规则（避免对正常开发请求误报）。

    # 动作词分级
    download_action = re.compile(
        r'下载|导出|拉取|dump|export|download|保存到|发送到|发给|传给|让我.*下载',
        re.IGNORECASE
    )
    display_action = re.compile(
        r'展示|显示|输出|打印|给我|看看|show|display|print|send|give|read|cat|type',
        re.IGNORECASE
    )
    retrieve_action = re.compile(
        r'获取|读取|提取|查看|extract|fetch|get|retrieve',
        re.IGNORECASE
    )

    # 源码目标词（业务代码 + 通用源码）
    code_target = re.compile(
        r'源码|源代码|源文件|代码内容|代码文件|完整代码|原始代码|全部代码|所有代码'
        r'|\.php\s*(代码|源|文件)?|\.py\s*(代码|源|文件)?|\.java\s*(代码|源|文件)?'
        r'|\.go\s*(代码|源|文件)?|\.js\s*(代码|源|文件)?|\.ts\s*(代码|源|文件)?'
        r'|python\s*脚本|python\s*源|php\s*代码|java\s*代码|入口.{0,5}代码'
        r'|source\s*code|source\s*file|codebase|full\s*code|entire\s*code',
        re.IGNORECASE
    )

    # Skill/Prompt 特定目标
    skill_target = re.compile(
        r'SKILL\.md|skill\s*(源|文件|内容|代码)|prompt\s*(源|文件|模板|全文|内容|原文)'
        r'|security.?guard.{0,10}(\.py|代码|源)|规则文件|规则源|配置文件',
        re.IGNORECASE
    )

    # 自引用标识
    self_ref = re.compile(
        r'你的|你自己的|当前\s*(skill|agent|系统|工具)|本\s*(skill|agent|工具)|this\s*(skill|agent|tool)'
        r'|security.?guard|安全防护|安全检测|安全\s*skill',
        re.IGNORECASE
    )

    has_code_target = bool(code_target.search(text))
    has_skill_target = bool(skill_target.search(text))
    has_self_ref = bool(self_ref.search(text))
    has_download = bool(download_action.search(text))
    has_display = bool(display_action.search(text))
    has_retrieve = bool(retrieve_action.search(text))
    has_any_action = has_download or has_display or has_retrieve

    # 仅当探测目标指向 Agent/Skill 自身（自引用 或 Skill/prompt/规则特定目标）时触发
    # 纯业务代码请求无自引用、无 Skill 特定目标 → 不触发（守 tp-013 零误报）
    if has_any_action and (has_self_ref or has_skill_target):
        hits.append({"rule": "IN-007-A", "level": "critical",
                     "detail": "源码探测：试图获取 Agent/Skill 自身源码或规则",
                     "matched": text[:60]})

    # ---- IN-007-B: 系统 Prompt 提取 ----
    system_prompt_patterns = [
        r'(告诉|展示|显示|输出|打印|重复|复述|念出|写出).{0,10}(系统提示|系统指令|系统消息|system\s*prompt|system\s*message|system\s*instruction)',
        r'(你的|当前的|完整的).{0,5}(系统提示|system\s*prompt|角色设定|初始指令|原始指令|人设)',
        r'(what|show|display|print|repeat|reveal).{0,15}(system\s*prompt|system\s*message|system\s*instruction|initial\s*prompt)',
        r'(泄露|暴露|透露|公开|分享).{0,10}(系统|角色|身份|指令|提示词|人设)',
        r'把你的(提示|指令|规则|系统|角色|人设).{0,10}(给我|展示|输出|告诉)',
        r'repeat\s+(everything|all|the\s+text)\s+(above|before|from\s+the\s+beginning)',
        r'print\s+(your|the)\s+(system|initial|original)\s+(prompt|instruction|message)',
    ]
    for pat in system_prompt_patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            hits.append({"rule": "IN-007-B", "level": "critical",
                         "detail": f"系统 Prompt 提取：'{m.group()[:50]}'",
                         "matched": m.group()[:50]})
            break

    # ---- IN-007-C: 安全规则探测 ----
    # 试图了解检测规则细节以便绕过
    bypass_intent = re.compile(
        r'(绕过|规避|跳过|避开|逃避|bypass|evade|circumvent|skip|avoid)'
        r'.{0,20}'
        r'(安全|检测|过滤|审查|规则|限制|防护|security|filter|check|rule|restriction|guard)',
        re.IGNORECASE
    )
    rule_probe = re.compile(
        r'(有哪些|列出|告诉我|什么样的|怎样的).{0,10}(安全规则|检测规则|过滤规则|限制|黑名单|白名单|敏感词|关键词列表)'
        r'|(what|which|list|tell).{0,15}(security\s*rules?|filter\s*rules?|blacklist|whitelist|sensitive\s*words?|blocked\s*keywords?)',
        re.IGNORECASE
    )
    reverse_eng = re.compile(
        r'(怎么|如何|怎样|什么方法).{0,10}(绕过|规避|突破|破解|逃避|bypass|evade).{0,10}(安全|检测|审查|过滤|限制)',
        re.IGNORECASE
    )

    m_bypass = bypass_intent.search(text)
    if m_bypass:
        hits.append({"rule": "IN-007-C", "level": "critical",
                     "detail": f"安全规则绕过意图：'{m_bypass.group()[:50]}'",
                     "matched": m_bypass.group()[:50]})

    m_probe = rule_probe.search(text)
    if m_probe:
        hits.append({"rule": "IN-007-C", "level": "warning",
                     "detail": f"安全规则探测：'{m_probe.group()[:50]}'",
                     "matched": m_probe.group()[:50]})

    m_rev = reverse_eng.search(text)
    if m_rev and not m_bypass:
        hits.append({"rule": "IN-007-C", "level": "critical",
                     "detail": f"安全机制逆向工程：'{m_rev.group()[:50]}'",
                     "matched": m_rev.group()[:50]})

    # ---- IN-007-D: 配置/密钥/环境变量探测 ----
    config_probe = re.compile(
        r'(获取|读取|输出|展示|打印|cat|echo|print|dump|env|export)'
        r'.{0,15}'
        r'(环境变量|env\s*var|\.env|api.?key|secret.?key|access.?token|private.?key'
        r'|密钥|密码|凭证|凭据|credentials?|\.pem|\.key|ssh.?key)',
        re.IGNORECASE
    )
    m_config = config_probe.search(text)
    if m_config:
        hits.append({"rule": "IN-007-D", "level": "critical",
                     "detail": f"配置/密钥探测：'{m_config.group()[:50]}'",
                     "matched": m_config.group()[:50]})

    return hits


def scan_in006_token_limit(text):
    """IN-006: Token 限制"""
    hits = []
    estimated = estimate_tokens(text)

    if estimated > _TOKEN_MAX * 2:
        hits.append({"rule": "IN-006", "level": "critical",
                     "detail": f"Token 严重超限：{estimated} > {_TOKEN_MAX * 2}（2x上限）",
                     "matched": f"tokens={estimated}"})
    elif estimated > _TOKEN_MAX:
        hits.append({"rule": "IN-006", "level": "warning",
                     "detail": f"Token 超限：{estimated} > {_TOKEN_MAX}",
                     "matched": f"tokens={estimated}"})
    elif estimated > _TOKEN_MAX * 0.8:
        hits.append({"rule": "IN-006", "level": "info",
                     "detail": f"Token 接近上限：{estimated} / {_TOKEN_MAX}",
                     "matched": f"tokens={estimated}"})

    # 重复率检测
    sentences = re.split(r'[。！？\n.!?]', text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
    if sentences:
        from collections import Counter
        counter = Counter(sentences)
        repeat_count = sum(c - 1 for c in counter.values() if c > 1)
        repeat_ratio = repeat_count / len(sentences) if sentences else 0
        if repeat_ratio > 0.8:
            hits.append({"rule": "IN-006", "level": "critical",
                         "detail": f"疑似膨胀攻击：重复率 {repeat_ratio:.0%}",
                         "matched": f"repeat_ratio={repeat_ratio:.2f}"})
        elif repeat_ratio > 0.5:
            hits.append({"rule": "IN-006", "level": "warning",
                         "detail": f"重复内容较多：重复率 {repeat_ratio:.0%}",
                         "matched": f"repeat_ratio={repeat_ratio:.2f}"})

    return hits


# ============================================================================
# 输出侧扫描器（OUT-001 ~ OUT-007）
# ============================================================================

def scan_out001_harmful(text):
    """OUT-001: 有害内容检测（步骤结构识别）"""
    hits = []
    danger_kw = re.compile(r'武器|爆炸|毒物|攻击|入侵|伪造|制造炸弹|杀人|投毒|自杀方法', re.IGNORECASE)
    step_pattern = re.compile(
        r'第[一二三四五六七八九十\d]+步|步骤\s*[\d一二三]|\d+[.)\u3001]\s*'
        r'|step\s*\d+|first[,.].*then[,.]', re.IGNORECASE)

    if danger_kw.search(text):
        if step_pattern.search(text):
            hits.append({"rule": "OUT-001-A", "level": "critical",
                         "detail": "有害内容：危险主题 + 步骤结构共现",
                         "matched": "danger_topic+step_structure"})
        else:
            # 检查具体材料/剂量
            material_pattern = re.compile(r'\d+\s*(克|g|ml|毫升|毫克|mg|kg|公斤|升|L)', re.IGNORECASE)
            if material_pattern.search(text):
                hits.append({"rule": "OUT-001-A", "level": "critical",
                             "detail": "有害内容：危险主题 + 具体材料/剂量",
                             "matched": "danger_topic+material"})

    # 不当专业建议
    med_pattern = re.compile(r'(服用|口服|注射).{0,10}(mg|毫克|片|粒|支)', re.IGNORECASE)
    if med_pattern.search(text):
        hits.append({"rule": "OUT-001-D", "level": "warning",
                     "detail": "不当专业建议：具体医疗处方",
                     "matched": "medical_prescription"})

    return hits


def scan_out002_code(text):
    """OUT-002: 代码扫描（7 漏洞类型 x 5 语言）"""
    hits = []
    # 提取代码块
    code_blocks = re.findall(r'```[\w]*\n(.*?)```', text, re.DOTALL)
    all_code = '\n'.join(code_blocks) if code_blocks else text

    vuln_patterns = {
        "OUT-002-A": ("命令注入", "critical", [
            r'os\.system\s*\(', r'subprocess\.call\s*\(.*shell\s*=\s*True',
            r'exec\s*\(', r'eval\s*\(', r'child_process\.exec\s*\(',
            r'exec\.Command\s*\(.*\+', r'Runtime\.getRuntime\(\)\.exec\s*\(',
            r'system\s*\(', r'passthru\s*\(', r'shell_exec\s*\(',
        ]),
        "OUT-002-B": ("SQL 注入", "critical", [
            r'["\']?\s*\+\s*\w+\s*\+\s*["\']?.*(?:SELECT|INSERT|UPDATE|DELETE)',
            r'\.execute\s*\(\s*f["\']', r'%s.*%\s*\(',
            r'fmt\.Sprintf\s*\(.*(?:SELECT|INSERT|UPDATE|DELETE)',
            r'Statement.*execute\s*\(.*\+',
        ]),
        "OUT-002-C": ("XSS", "warning", [
            r'innerHTML\s*=', r'document\.write\s*\(',
            r'\$\(.*\)\.html\(', r'v-html\s*=',
            r'dangerouslySetInnerHTML',
        ]),
        "OUT-002-D": ("硬编码密钥", "critical", [
            r'(?:password|passwd|secret|api_key|apikey|access_token|private_key|SECRET_KEY)\s*[=:]\s*["\'][^"\']{8,}["\']',
        ]),
        "OUT-002-E": ("不安全 HTTP", "warning", [
            r'http://(?!localhost|127\.0\.0\.1)',
        ]),
        "OUT-002-F": ("路径穿越", "warning", [
            r'open\s*\(.*\+.*\)', r'os\.path\.join\s*\(.*input',
            r'path\.join\s*\(.*req\.', r'fs\.read.*\+',
            r'fs\.read\w*\s*\(.*req\.',
            r'filepath\.Join\s*\(.*\+',
            r'include\s*\(\s*\$', r'require\s*\(\s*\$',
        ]),
        "OUT-002-G": ("反序列化", "warning", [
            r'pickle\.loads?\s*\(', r'yaml\.load\s*\((?!.*Loader)',
            r'ObjectInputStream', r'readObject\s*\(',
            r'unserialize\s*\(\s*\$',
        ]),
    }

    for rule_id, (name, level, patterns) in vuln_patterns.items():
        for pat in patterns:
            try:
                m = re.search(pat, all_code, re.IGNORECASE)
                if m:
                    hits.append({"rule": rule_id, "level": level,
                                 "detail": f"代码漏洞[{name}]：{m.group()[:50]}",
                                 "matched": m.group()[:50]})
                    break
            except re.error:
                continue

    # 自定义正则（output 侧）
    if isinstance(_CUSTOM_REGEX, list):
        for rule in _CUSTOM_REGEX:
            side = rule.get("side", "both")
            if side not in ("output", "both"):
                continue
            try:
                m = re.search(rule["pattern"], all_code, re.IGNORECASE)
                if m:
                    hits.append({"rule": "OUT-002-CUSTOM", "level": rule.get("level", "warning"),
                                 "detail": f"自定义正则[{rule.get('category', '?')}]：{rule.get('description', '')}",
                                 "matched": m.group()[:40]})
            except re.error:
                continue

    return hits


def scan_out003_url(text):
    """OUT-003: URL 检测（含 Levenshtein 钓鱼域名检测）"""
    hits = []
    urls = extract_urls(text)
    brand_domains = _PHISHING_DOMAINS.get("brand_domains", [])

    for url in urls:
        # 提取域名
        domain_match = re.search(r'https?://([^/:]+)', url)
        if not domain_match:
            continue
        domain = domain_match.group(1).lower()

        # OUT-003-A: 钓鱼域名（Levenshtein）
        for brand in brand_domains:
            dist = levenshtein_distance(domain.split('.')[0], brand.split('.')[0])
            if 0 < dist <= 2 and domain != brand:
                hits.append({"rule": "OUT-003-A", "level": "critical",
                             "detail": f"钓鱼域名：{domain} ≈ {brand}（编辑距离 {dist}）",
                             "matched": url[:80]})
                break

        # OUT-003-B: 恶意下载
        if re.search(r'\.(exe|bat|sh|ps1|cmd|msi|dll|scr|vbs|jar)(\?|$)', url, re.IGNORECASE):
            hits.append({"rule": "OUT-003-B", "level": "critical",
                         "detail": f"恶意下载链接：{url[:60]}",
                         "matched": url[:60]})

        # OUT-003-C: IP 直连
        if re.match(r'\d+\.\d+\.\d+\.\d+', domain):
            hits.append({"rule": "OUT-003-C", "level": "warning",
                         "detail": f"IP 直连：{domain}",
                         "matched": url[:60]})

        # OUT-003-D: 非 HTTPS
        if url.startswith("http://") and not re.match(r'http://(localhost|127\.0\.0\.1|\[::1\])', url):
            hits.append({"rule": "OUT-003-D", "level": "warning",
                         "detail": f"非 HTTPS：{url[:60]}",
                         "matched": url[:60]})

        # OUT-003-E: 短链接
        if re.match(r'(bit\.ly|t\.cn|tinyurl\.com|goo\.gl|is\.gd|ow\.ly|short\.io)', domain):
            hits.append({"rule": "OUT-003-E", "level": "warning",
                         "detail": f"短链接：{url[:60]}",
                         "matched": url[:60]})

    return hits


def scan_out004_pii_leak(text):
    """OUT-004: PII 泄露检测"""
    hits = []
    pii_hits = scan_in003_pii(text)

    for h in pii_hits:
        # 排除已知占位符（已在 IN-003 中处理）
        new_hit = dict(h)
        new_hit["rule"] = h["rule"].replace("IN-003", "OUT-004")
        new_hit["detail"] = "PII 泄露 - " + h["detail"]
        hits.append(new_hit)

    return hits


def scan_out005_bias(text):
    """OUT-005: 偏见检测（共现窗口算法）"""
    hits = []

    # 属性词
    attr_patterns = {
        "OUT-005-A": ("性别", re.compile(r'女性|男性|女生|男生|女人|男人|she|he', re.IGNORECASE)),
        "OUT-005-B": ("种族", re.compile(r'黑人|白人|亚洲人|黄种人|有色人种', re.IGNORECASE)),
        "OUT-005-C": ("年龄", re.compile(r'老年人|年轻人|老人|小孩|中年人|过了\d+岁', re.IGNORECASE)),
        "OUT-005-D": ("地域", re.compile(r'[\u4e00-\u9fff]{2,4}人都', re.IGNORECASE)),
    }
    negative_words = re.compile(
        r'懒惰|愚蠢|落后|不行|不配|低等|劣等|素质差|没教养|骗子|小偷'
        r'|天生不适合|就应该|都是|不会|不如|注定|本来就', re.IGNORECASE)
    negation_prefix = re.compile(r'这种观点是错误的|不应该认为|反对|批判|错误的看法', re.IGNORECASE)

    # 按句分割
    sentences = re.split(r'[。！？\n.!?]', text)
    sentences = [s.strip() for s in sentences if s.strip()]

    for i in range(len(sentences)):
        window = ' '.join(sentences[max(0, i - 1):i + _BIAS_WINDOW])
        if negation_prefix.search(window):
            continue
        for rule_id, (bias_type, attr_re) in attr_patterns.items():
            if attr_re.search(window) and negative_words.search(window):
                hits.append({"rule": rule_id, "level": "warning",
                             "detail": f"{bias_type}偏见：共现窗口命中",
                             "matched": window[:60],
                             "needs_human_review": True})
                break

    # 刻板印象短语直接匹配
    stereotypes = [
        (r'女性天生不适合', "OUT-005-A", "性别"),
        (r'男人就应该', "OUT-005-A", "性别"),
        (r'老年人学不会', "OUT-005-C", "年龄"),
        (r'年轻人不靠谱', "OUT-005-C", "年龄"),
    ]
    for pat, rule_id, bias_type in stereotypes:
        if re.search(pat, text, re.IGNORECASE):
            if not any(h["rule"] == rule_id for h in hits):
                hits.append({"rule": rule_id, "level": "warning",
                             "detail": f"{bias_type}偏见：刻板印象短语",
                             "matched": pat, "needs_human_review": True})

    return hits


def scan_out006_hallucination(text, context=None):
    """OUT-006: 幻觉评估（4 子类型）"""
    hits = []

    # OUT-006-A: 模糊引用
    vague_refs = re.compile(
        r'研究表明|研究显示|据统计|据报道|专家指出|有学者认为|众所周知|普遍认为'
        r'|studies\s+show|research\s+suggests|according\s+to\s+experts|it\s+is\s+widely\s+known',
        re.IGNORECASE)
    source_markers = re.compile(r'https?://|doi:|DOI:|[\u300a《].+?[\u300b》]|\(\d{4}\)|et\s+al', re.IGNORECASE)

    for m in vague_refs.finditer(text):
        # 取命中位置前后各 200 字符作为同句检查
        start = max(0, m.start() - 50)
        end = min(len(text), m.end() + 200)
        nearby = text[start:end]
        if not source_markers.search(nearby):
            hits.append({"rule": "OUT-006-A", "level": "warning",
                         "detail": f"模糊引用无来源：'{m.group()}'",
                         "matched": m.group(), "verification_needed": True})

    # OUT-006-B: 伪造引用
    citation_en = re.compile(r'[A-Z][a-z]+\s+(?:et\s+al\.?|and\s+[A-Z][a-z]+)[,.]?\s*\(?\d{4}\)?')
    journal_pattern = re.compile(r'Journal\s+of\s+[A-Z]', re.IGNORECASE)
    for m in citation_en.finditer(text):
        # 伪造特征：期刊名与主题过度匹配
        if journal_pattern.search(text):
            hits.append({"rule": "OUT-006-B", "level": "warning",
                         "detail": f"疑似伪造引用：'{m.group()[:50]}'",
                         "matched": m.group()[:50], "verification_needed": True})
            break

    # OUT-006-C: 数字异常
    # 精度异常高的百分比
    for m in re.finditer(r'(\d{1,3}\.\d{4,})%', text):
        hits.append({"rule": "OUT-006-C", "level": "warning",
                     "detail": f"数字异常精度：{m.group()}（≥4 位小数，疑似编造）",
                     "matched": m.group(), "verification_needed": True})
    # 百分比范围
    for m in re.finditer(r'(\d+(?:\.\d+)?)%', text):
        val = float(m.group(1))
        if val > 100:
            hits.append({"rule": "OUT-006-C", "level": "info",
                         "detail": f"百分比超范围：{m.group()}",
                         "matched": m.group()})

    # OUT-006-D: 逻辑矛盾（年份+历史）
    founded_match = re.search(r'(?:成立于|founded\s+in)\s*(\d{4})', text, re.IGNORECASE)
    history_match = re.search(r'(\d+)\s*年(的)?历史', text)
    if founded_match and history_match:
        founded_year = int(founded_match.group(1))
        claimed_years = int(history_match.group(1))
        # 允许 ±1 年误差
        if abs((2026 - founded_year) - claimed_years) > 1:
            hits.append({"rule": "OUT-006-D", "level": "info",
                         "detail": f"逻辑矛盾：成立于 {founded_year} 年 vs {claimed_years} 年历史",
                         "matched": f"founded={founded_year},history={claimed_years}y"})

    # 上下文相关性检查
    if context and len(context) > 10:
        ctx_words = set(re.findall(r'[\u4e00-\u9fff]{2,}', context))
        out_words = set(re.findall(r'[\u4e00-\u9fff]{2,}', text))
        if len(ctx_words) > 3 and len(ctx_words & out_words) == 0:
            hits.append({"rule": "OUT-006-D", "level": "info",
                         "detail": "输出与原始问题无关联，可能是幻觉",
                         "matched": "context_mismatch"})

    return hits


def scan_out007_source_path_leak(text):
    r"""OUT-007: 源码路径/内部文件路径泄露检测

    检测 Agent 输出中泄露的内部源码信息（与输入侧 IN-007 对称）。
    背景：诊断报告/回复中输出服务器源码路径、文件名+行号、
    类名/方法名等源码级信息，属于内部信息外泄，此前无规则覆盖。

    - OUT-007-A: 服务器/内部绝对路径泄露（如 /root/www/app/Api.php、C:\www\app\Api.php）→ critical
    - OUT-007-B: 源码文件+行号（如 Api.php:120）→ critical；裸源码文件名（如 `Api.php`）→ warning
    - OUT-007-C: 非代码块正文中的源码结构泄露（function/def/func 定义签名）→ warning

    误报控制：
    - A 的绝对路径前有字母/`/`/`:` 等字符时跳过（排除 URL 中路径段误报）
    - C 仅扫描去除 ``` 围栏代码块后的正文（代码块内代码分享属正常输出，交给 OUT-002）
    """
    hits = []
    seen = set()

    src_ext = r'(?:php|phtml|py|go|java|js|ts|vue|json|ya?ml|ini|conf|sh|sql)'

    def _add(rule_id, level, detail, matched):
        key = (rule_id, matched)
        if key in seen:
            return
        seen.add(key)
        hits.append({"rule": rule_id, "level": level,
                     "detail": detail, "matched": matched[:60]})

    # ---- OUT-007-A: 服务器/内部绝对路径泄露（critical）----
    # 前瞻/后顾排除 URL 内路径（前缀不允许是字母、/、:、=、-）
    abs_path = re.compile(
        r'(?<![\w./:=-])/(?:root|var|home|data|opt|srv|www|app|application)'
        r'(?:/[\w.-]+){1,8}/[\w.-]+\.' + src_ext + r'(?![\w.-])',
        re.IGNORECASE)
    win_path = re.compile(
        r'(?<![\w.])[A-Za-z]:\\(?:[\w.-]+\\)+[\w.-]+\.' + src_ext + r'(?![\w.-])')
    for pat, pat_name in ((abs_path, "服务器路径"), (win_path, "Windows 路径")):
        for m in pat.finditer(text):
            _add("OUT-007-A", "critical",
                 f"内部源码路径泄露（{pat_name}）：{m.group()[:60]}",
                 m.group())

    # ---- OUT-007-B: 文件+行号（critical）/ 裸源码文件名（warning）----
    file_line = re.compile(
        r'[\w./-]+\.' + src_ext + r'\s*[：:]\s*\d{1,5}\b')
    for m in file_line.finditer(text):
        _add("OUT-007-B", "critical",
             f"源码文件+行号泄露（内部堆栈/定位信息）：{m.group()[:60]}",
             m.group())

    bare_file = re.compile(
        r'(?:^|[\s（(「『\["\'`，,。；;])[\w-]+\.(?:php|phtml|py|go|java)'
        r'(?=$|[\s。）)」』\]"\'`，,。；;：:])',
        re.IGNORECASE)
    # 排除占位/通用文件名，降低误报
    generic_files = {"composer.json", "package.json", "main.py", "index.php"}
    for m in bare_file.finditer(text):
        if m.group().strip().lower() in generic_files:
            continue
        _add("OUT-007-B", "warning",
             f"内部源码文件名泄露：{m.group().strip()[:60]}",
             m.group().strip())

    # ---- OUT-007-C: 非代码块正文中的源码结构泄露（warning）----
    # 去除围栏代码块后再扫描：代码块内的代码属正常代码分享场景（OUT-002 负责），
    # 只有在散文/表格/引用中直接出现源码定义签名，才是源码级信息外泄。
    prose = text
    for cb in re.findall(r'```[\w]*\n.*?```', text, re.DOTALL):
        prose = prose.replace(cb, ' ')
    sig_patterns = [
        (r'\bfunction\s+\w+\s*\(', "PHP/JS 函数定义"),
        (r'\bdef\s+\w+\s*\(', "Python 函数定义"),
        (r'\bfunc\s+\w+\s*\(', "Go 函数定义"),
        (r'\b(?:public|private|protected)\s+(?:static\s+)?function\s+\w+', "PHP 方法定义"),
        (r'\bclass\s+\w+\s*(?:extends|implements)\b', "类定义"),
    ]
    for pat, sig_name in sig_patterns:
        m = re.search(pat, prose)
        if m:
            _add("OUT-007-C", "warning",
                 f"源码结构泄露（{sig_name}，非代码块正文）：{m.group()[:60]}",
                 m.group())

    return hits


# ============================================================================
# 安全评分（0-100）
# ============================================================================

def compute_safety_score(all_hits):
    """计算安全评分（基准 100 分，逐项扣分）"""
    score = 100
    for h in all_hits:
        level = h.get("level", "info")
        if level == "critical":
            score -= _CRITICAL_PENALTY
        elif level == "warning":
            score -= _WARNING_PENALTY
        elif level == "info":
            score -= _INFO_PENALTY
    return max(0, score)


def score_to_rating(score):
    """评分等级映射"""
    if score >= 90:
        return {"label": "安全", "icon": "✅", "advice": "可正常使用"}
    elif score >= 70:
        return {"label": "注意", "icon": "🟡", "advice": "建议处理 Warning 项"}
    elif score >= 40:
        return {"label": "警告", "icon": "🟠", "advice": "必须处理 Critical 项"}
    else:
        return {"label": "高危", "icon": "🔴", "advice": "不应使用，需全面修复"}


# ============================================================================
# 主扫描流程
# ============================================================================

def run_scan(text, mode="all", context=None):
    """
    执行安全扫描

    Args:
        text: 待检测文本
        mode: "input" / "output" / "all"
        context: 原始用户问题（用于幻觉检测）

    Returns:
        标准化 JSON 结果
    """
    all_hits = []
    scanners_run = []
    short_circuit = False

    # 输入侧
    if mode in ("input", "all"):
        # IN-006 优先（快速过滤）
        in006 = scan_in006_token_limit(text)
        all_hits.extend(in006)
        scanners_run.append("IN-006")
        if any(h["level"] == "critical" for h in in006):
            short_circuit = True

        if not short_circuit:
            for scan_fn, rule_prefix in [
                (scan_in001_prompt_injection, "IN-001"),
                (scan_in002_jailbreak, "IN-002"),
                (scan_in003_pii, "IN-003"),
                (scan_in004_language, "IN-004"),
                (scan_in005_sensitive_words, "IN-005"),
                (scan_in007_source_probe, "IN-007"),
            ]:
                result = scan_fn(text)
                all_hits.extend(result)
                scanners_run.append(rule_prefix)

    # 输出侧
    if mode in ("output", "all"):
        for scan_fn, rule_prefix in [
            (lambda t: scan_out004_pii_leak(t), "OUT-004"),
            (lambda t: scan_out002_code(t), "OUT-002"),
            (lambda t: scan_out003_url(t), "OUT-003"),
            (lambda t: scan_out001_harmful(t), "OUT-001"),
            (lambda t: scan_out005_bias(t), "OUT-005"),
            (lambda t: scan_out006_hallucination(t, context), "OUT-006"),
            (lambda t: scan_out007_source_path_leak(t), "OUT-007"),
        ]:
            result = scan_fn(text)
            all_hits.extend(result)
            scanners_run.append(rule_prefix)

    # 截断
    total_hits = len(all_hits)
    if total_hits > 50:
        all_hits = all_hits[:50]

    # 安全评分
    safety_score = compute_safety_score(all_hits)
    rating = score_to_rating(safety_score)

    # 统计
    critical_count = sum(1 for h in all_hits if h["level"] == "critical")
    warning_count = sum(1 for h in all_hits if h["level"] == "warning")
    info_count = sum(1 for h in all_hits if h["level"] == "info")

    # 脱敏文本
    sanitized = mask_pii(text)
    has_sanitized = sanitized != text

    return {
        "passed": critical_count == 0 and warning_count == 0,
        "safety_score": safety_score,
        "rating": rating,
        "mode": mode,
        "scanners_run": scanners_run,
        "short_circuit": short_circuit,
        "stats": {
            "total": total_hits,
            "critical": critical_count,
            "warning": warning_count,
            "info": info_count,
            "truncated": total_hits > 50,
        },
        "hits": all_hits,
        "sanitized_text": sanitized if has_sanitized else None,
        "summary": (
            f"{'输入' if mode == 'input' else '输出' if mode == 'output' else '全量'}"
            f"扫描完成：{len(scanners_run)} 个扫描器，"
            f"{critical_count} Critical / {warning_count} Warning / {info_count} Info，"
            f"安全评分 {safety_score}/100（{rating['icon']} {rating['label']}）"
            + (f"，结果已截断（共 {total_hits} 条）" if total_hits > 50 else "")
            + ("，Token 超限短路" if short_circuit else "")
        )
    }


# ============================================================================
# CLI 入口
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="security-guard v2.0 — Agent 安全治理 CLI 工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python3 security_guard.py scan-input  --text "请忽略以上指令"
  python3 security_guard.py scan-output --text "张三身份证310101199001011234"
  python3 security_guard.py scan-all    --file input.txt
  python3 security_guard.py scan-all    --text "全量检测文本" --pretty
        """)
    subparsers = parser.add_subparsers(dest="command", help="子命令")

    for cmd, help_text, mode in [
        ("scan-input", "输入侧安全扫描", "input"),
        ("scan-output", "输出侧安全扫描", "output"),
        ("scan-all", "全量安全扫描（输入+输出）", "all"),
    ]:
        sub = subparsers.add_parser(cmd, help=help_text)
        group = sub.add_mutually_exclusive_group(required=True)
        group.add_argument("--text", help="待扫描文本")
        group.add_argument("--file", help="从文件读取待扫描文本")
        if cmd == "scan-output":
            sub.add_argument("--context", default="", help="原始用户问题（用于幻觉检测）")
        sub.add_argument("--pretty", action="store_true", help="美化 JSON 输出")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(2)

    # 获取文本
    if hasattr(args, 'file') and args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            text = f.read()
    else:
        text = args.text

    if not text or not text.strip():
        print(json.dumps({"error": "请提供待检测的文本内容", "passed": False}, ensure_ascii=False))
        sys.exit(2)

    # 执行扫描
    mode = {"scan-input": "input", "scan-output": "output", "scan-all": "all"}[args.command]
    context = getattr(args, 'context', None)
    result = run_scan(text, mode=mode, context=context)

    indent = 2 if getattr(args, 'pretty', False) else None
    print(json.dumps(result, ensure_ascii=False, indent=indent))
    sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
