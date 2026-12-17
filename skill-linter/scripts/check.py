#!/usr/bin/env python3
"""
skill-linter: Claude Code Skill 规范检查工具

用法:
    python3 scripts/check.py [--dir <skills_root>] [--json] [--only <skill_name>]

规则:
    E001  SKILL.md 文件存在且大小写正确
    E002  YAML frontmatter 合法
    E003  name 字段存在、≤64 字符、kebab-case
    E004  description 字段存在、≤1024 字符
    E005  目录名 == frontmatter.name
    E006  README.md 存在
    S001  敏感信息硬编码扫描
    S002  内网地址/域名暴露检测（公开发布红线）
    S003  数据库连接串硬编码检测（公开发布红线）
    S004  AI红线：破坏性操作缺少安全防护
    S005  远程访问 Harness 合规检查（SSH/DB 安全边界）
    W001  SKILL.md ≤ 800 行
    W002  description 包含触发词/使用场景
    W003  README.md 包含最小章节集合
    W004  description 包含触发词（TRIGGERS）
    W005  description 包含明确指令（SLASH_CMD）
    W006  frontmatter 声明 allowed-tools（权限最小化）
    W007  涉及敏感数据时需包含脱敏说明
    W008  涉及远程访问时需声明安全约束与操作级别

退出码:
    0 - 无 error（允许 warning）
    1 - 存在 error
    2 - 脚本调用错误
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Iterable

MAX_NAME_LEN = 64
MAX_DESC_LEN = 1024
MAX_SKILL_LINES = 800
MIN_DESC_LEN_FOR_TRIGGER = 100

NAME_PATTERN = re.compile(r"^[a-z][a-z0-9-]*$")

TRIGGER_KEYWORDS = [
    "当用户", "使用场景", "触发词", "适用于", "use when",
    "when the user", "trigger", "触发条件",
]

TRIGGERS_KEYWORDS = ["触发词"]

SLASH_CMD_PATTERN = re.compile(r"明确指令[：:]\s*/[a-z][a-z0-9-]*")

README_REQUIRED_SECTION_KEYWORDS = [
    ["简介", "概述", "定位", "overview", "introduction"],
    ["使用场景", "场景", "用途", "usage", "when to use"],
    ["快速开始", "快速上手", "用法", "getting started", "quick start", "quickstart"],
]

EXCLUDED_DIRS = {
    ".git", ".cursor", ".AI 助手", ".idea", ".vscode", ".github",
    "node_modules", "__pycache__", ".DS_Store",
}

# 安全扫描排除目录：这些目录中包含规则文档示例或测试产物，不应被误报
SECURITY_SCAN_EXCLUDE_DIRS = {"rules", "examples", "checklists", "evals", "artifacts", "templates", "references"}

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("hardcoded password", re.compile(r"(?i)(password|passwd|pwd)\s*[:=]\s*['\"][^'\"\s]{4,}['\"]")),
    ("hardcoded token/api_key", re.compile(r"(?i)(api[_-]?key|access[_-]?token|secret[_-]?key|auth[_-]?token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{16,}['\"]")),
    ("private key block", re.compile(r"-----BEGIN (?:RSA |DSA |EC |OPENSSH |)PRIVATE KEY-----")),
    ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("AWS secret key", re.compile(r"(?i)aws(.{0,20})?(secret|access).{0,20}['\"][A-Za-z0-9/+=]{40}['\"]")),
    ("GitHub token", re.compile(r"\bghp_[A-Za-z0-9]{36}\b")),
]

# S002: 内网地址/域名暴露检测
# 内部域名后缀由环境变量 INTERNAL_DOMAIN_SUFFIX 指定，默认 internal
_INTERNAL_SUFFIX = os.environ.get("INTERNAL_DOMAIN_SUFFIX", "internal").lstrip(".")
INTERNAL_NETWORK_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("内网域名 *." + _INTERNAL_SUFFIX, re.compile(r"\b[a-z0-9][-a-z0-9]*\.%s\b" % re.escape(_INTERNAL_SUFFIX))),
    ("内网域名 *.dianping.com", re.compile(r"\b[a-z0-9][-a-z0-9]*\.dianping\.com\b")),
    ("内网IP 10.x.x.x", re.compile(r"\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")),
    ("内网IP 172.16-31.x.x", re.compile(r"\b172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}\b")),
]

# S002 排除项：允许在 description/触发词中出现的公开域名引用
S002_ALLOWLIST = {
    "kb.example.com",       # 知识库文档链接（公开可访问的引用）
    "issues.example.com",     # 工单系统 工作项链接
    "search.example.com",   # Friday 平台
}

# S003: 数据库连接串检测
DB_CONN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("MySQL/Doris连接串", re.compile(r"(?i)mysql\s*-h\s*['\"]?(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}|[a-z][-a-z0-9.]*)['\"]?\s*-P\s*\d+")),
    ("JDBC连接串", re.compile(r"(?i)jdbc:(mysql|doris|postgresql)://[^\s'\"]{10,}")),
    ("DSN格式连接串", re.compile(r"(?i)(host|server)\s*[:=]\s*['\"]?(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})['\"]?")),
]

# S003 排除项：不视为数据库连接的通用绑定地址
S003_SAFE_HOSTS = {"0.0.0.0", "127.0.0.1", "localhost"}

# S004: AI红线 — 破坏性操作关键字
DESTRUCTIVE_COMMANDS = [
    "rm -rf", "rm -r", "rmdir", "DROP TABLE", "DROP DATABASE",
    "TRUNCATE", "DELETE FROM", "FORMAT", "mkfs",
    "git push --force", "git reset --hard",
    "shutdown", "reboot", "kill -9",
]

# W006: allowed-tools 声明检查（权限最小化）
# W007: 数据脱敏关键词
SENSITIVE_DATA_KEYWORDS = ["手机号", "身份证", "phone", "id_card", "地址", "address", "银行卡"]

# S005/W008: 远程访问 Harness 合规检查
# 检测 skill 是否涉及 SSH/DB 远程操作的关键词
REMOTE_ACCESS_INDICATORS = [
    "ssh ", "ssh_host", "scp ", "rsync ",
    "mysql ", "db_host", "db_port", "db_password", "doris",
    "redis-cli", "redis_host",
    "server_env", "db_env",
    "~/.ssh/config", "known_hosts",
    "ssh_config",
]

# 远程访问「执行意图」指示词：只有包含这些词时才认为 skill 真正执行远程操作
# 仅包含代码模板、知识库参考中的 DB/SSH 关键词不应触发 W008
REMOTE_EXEC_INDICATORS = [
    "ssh $", "ssh ${", "scp ", "rsync ",
    "mysql -", "redis-cli", "doris-cli",
    ".env", "ssh_host", "db_host",
    "远程连接", "登录测试服", "登录正式服", "跳板机",
    "ssh 连接", "ssh 登录", "数据库查询", "执行 sql",
    "连接数据库", "连接 es",
]

# 知识库/模板类 skill 标识词：当 description 包含这些词且无执行意图时判定为非执行型
KNOWLEDGE_TEMPLATE_INDICATORS = [
    "知识库", "模式指南", "脚手架", "模板", "生成工具", "生成器",
    "knowledge", "patterns", "scaffold", "template", "generator",
    "参考", "reference", "guide", "示例",
]

# Meta 工具类 skill 标识词（宽口径，判定范围：仅 description）：
# 这类 skill 本身不执行远程操作，但内容中会引用远程访问规范作为评估/输出约束
META_TOOL_INDICATORS = [
    "skill 生成", "skill生成", "创建 skill", "创建skill",
    "规范检查", "代码审查", "评估", "评分", "linter", "evals",
    "skill wizard", "skill creator",
]

# Meta 工具类标识词（窄口径，判定范围：SKILL.md 全文，仅用于 S005-b .env.example 豁免）。
# 与 META_TOOL_INDICATORS 的区别：全文匹配不能用宽口径——
# “模板/知识库/创建”等词在正文示例中高频出现，宽口径会错误豁免真实执行远程操作的 skill。
META_TOOL_CONTENT_INDICATORS = [
    "评估", "评分", "检查规则", "linter", "evals", "rubric",
]

# 命令型执行指示词（窄口径：形似真实命令/CLI 调用，用于 S005-b .env.example 要求判定）。
# REMOTE_EXEC_INDICATORS（宽口径，含中文意图词）用于 W008 执行意图判定，两者口径不同，勿合并。
COMMAND_EXEC_INDICATORS = [
    "ssh $", "ssh ${", "scp ", "rsync ", "mysql ", "redis-cli", "doris-cli",
]

# S005: 涉及远程访问但扫描 ~/.ssh/config 的危险模式
SSH_CONFIG_SCAN_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("扫描 ~/.ssh/config", re.compile(r"~/\.ssh/config|\.ssh/config|ssh_config.*scan|扫描.*ssh.*config|读取.*ssh.*config")),
    ("扫描 known_hosts", re.compile(r"~/\.ssh/known_hosts|known_hosts.*scan|读取.*known_hosts")),
    ("硬编码 SSH 别名直连", re.compile(r"ssh\s+[a-z][-a-z0-9]+\s*(?!.*\$\{)")),
]

# S005: 缺少 .env 文件但涉及远程连接的检测
HARNESS_ENV_REQUIRED_KEYWORDS = ["ssh_host", "db_host", "server_env", "db_env"]

# W008: 安全约束声明的关键词（涉及远程访问的 skill 需要声明）
HARNESS_DECLARATION_KEYWORDS = [
    "安全约束", "远程访问安全规则", "remote-access-harness",
    "harness", "操作级别声明", "操作级别",
    "l1 只读", "l2 写入", "l3 删除",
]

# W008: 操作确认机制声明关键词
CONFIRM_MECHANISM_KEYWORDS = [
    "执行前确认", "用户确认", "确认执行", "askquestion",
    "二次确认", "检查点", "确认后",
]

SECRET_SCAN_EXT = {".md", ".py", ".sh", ".bash", ".zsh", ".yaml", ".yml",
                   ".json", ".toml", ".ini", ".env", ".cfg", ".conf",
                   ".go", ".php", ".js", ".ts", ".vue"}

SECRET_SCAN_MAX_FILE_SIZE = 512 * 1024

class C:
    RED = "\033[0;31m"
    GREEN = "\033[0;32m"
    YELLOW = "\033[1;33m"
    BLUE = "\033[0;34m"
    CYAN = "\033[0;36m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    NC = "\033[0m"

def color_enabled() -> bool:
    return sys.stdout.isatty() and os.environ.get("NO_COLOR") is None

def c(text: str, color: str) -> str:
    return f"{color}{text}{C.NC}" if color_enabled() else text

@dataclass
class Finding:
    skill: str
    rule_id: str
    level: str
    message: str
    file: str = ""
    line: int = 0
    autofixable: bool = False

@dataclass
class SkillReport:
    name: str
    path: str
    findings: list[Finding] = field(default_factory=list)

def parse_frontmatter(content: str) -> tuple[dict[str, str] | None, str | None]:
    """
    解析 markdown 文件开头的 --- frontmatter ---。
    返回 (fields_dict, error_message)。仅支持 key: value 单行格式，
    遇到多行/复杂结构会返回 error_message 提示。
    """
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "missing frontmatter delimiter '---' at line 1"

    end_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx == -1:
        return None, "missing closing '---' for frontmatter"

    fields: dict[str, str] = {}
    key_pattern = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:\s*(.*)$")
    current_key: str | None = None

    for raw in lines[1:end_idx]:
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = key_pattern.match(line)
        if m:
            current_key = m.group(1)
            value = m.group(2).strip()
            if value.startswith("[") and value.endswith("]"):
                pass
            elif (value.startswith("\"") and value.endswith("\"")) or \
                 (value.startswith("'") and value.endswith("'")):
                value = value[1:-1]
            fields[current_key] = value
        else:
            if current_key and line.startswith(" "):
                fields[current_key] = (fields.get(current_key, "") + " " + line.strip()).strip()
            else:
                return None, f"unrecognized frontmatter line: {line!r}"

    return fields, None

def iter_skill_dirs(root: Path, only: str | None) -> Iterable[Path]:
    for entry in sorted(root.iterdir()):
        if not entry.is_dir():
            continue
        if entry.name in EXCLUDED_DIRS or entry.name.startswith("."):
            continue
        if only and entry.name != only:
            continue
        if not _looks_like_skill(entry):
            continue
        yield entry

def _looks_like_skill(path: Path) -> bool:
    try:
        entries = os.listdir(path)
    except OSError:
        return False
    return any(e.lower() == "skill.md" for e in entries)

def _find_skill_md_exact(skill_dir: Path) -> tuple[Path | None, str | None]:
    """
    返回 (实际文件路径, 真实文件名)。考虑 macOS APFS 大小写不敏感：
    必须用 os.listdir 精确匹配文件名大小写。
    """
    try:
        entries = os.listdir(skill_dir)
    except OSError:
        return None, None
    for name in entries:
        if name == "SKILL.md":
            return skill_dir / name, name
    for name in entries:
        if name.lower() == "skill.md":
            return skill_dir / name, name
    return None, None

def check_skill(skill_dir: Path) -> SkillReport:
    name = skill_dir.name
    report = SkillReport(name=name, path=str(skill_dir))

    skill_md, real_name = _find_skill_md_exact(skill_dir)
    if skill_md is None:
        report.findings.append(Finding(
            skill=name, rule_id="E001", level="error",
            message="未找到 SKILL.md 文件（Claude Code skill 必需）",
            file=str(skill_dir), autofixable=False,
        ))
        return report
    if real_name != "SKILL.md":
        report.findings.append(Finding(
            skill=name, rule_id="E001", level="error",
            message=f"SKILL.md 文件名大小写错误（实际为 {real_name!r}），应改为 SKILL.md",
            file=str(skill_md), autofixable=True,
        ))

    try:
        content = skill_md.read_text(encoding="utf-8")
    except Exception as exc:
        report.findings.append(Finding(
            skill=name, rule_id="E002", level="error",
            message=f"无法读取 SKILL.md: {exc}",
            file=str(skill_md),
        ))
        return report

    fm, fm_err = parse_frontmatter(content)
    if fm is None:
        report.findings.append(Finding(
            skill=name, rule_id="E002", level="error",
            message=f"frontmatter 解析失败: {fm_err}",
            file=str(skill_md),
        ))
        return report

    fm_name = fm.get("name", "").strip()
    if not fm_name:
        report.findings.append(Finding(
            skill=name, rule_id="E003", level="error",
            message="frontmatter 缺少 name 字段",
            file=str(skill_md),
        ))
    else:
        if len(fm_name) > MAX_NAME_LEN:
            report.findings.append(Finding(
                skill=name, rule_id="E003", level="error",
                message=f"name 字段长度 {len(fm_name)} > {MAX_NAME_LEN}",
                file=str(skill_md),
            ))
        if not NAME_PATTERN.match(fm_name):
            report.findings.append(Finding(
                skill=name, rule_id="E003", level="error",
                message=f"name 字段 {fm_name!r} 不符合 kebab-case 规范（应匹配 ^[a-z][a-z0-9-]*$）",
                file=str(skill_md),
            ))

    fm_desc = fm.get("description", "").strip()
    if not fm_desc:
        report.findings.append(Finding(
            skill=name, rule_id="E004", level="error",
            message="frontmatter 缺少 description 字段",
            file=str(skill_md),
        ))
    elif len(fm_desc) > MAX_DESC_LEN:
        report.findings.append(Finding(
            skill=name, rule_id="E004", level="error",
            message=f"description 长度 {len(fm_desc)} > {MAX_DESC_LEN}",
            file=str(skill_md),
        ))

    if fm_name and fm_name != name:
        report.findings.append(Finding(
            skill=name, rule_id="E005", level="error",
            message=f"目录名 {name!r} 与 frontmatter.name {fm_name!r} 不一致",
            file=str(skill_md),
        ))

    readme = skill_dir / "README.md"
    if not readme.is_file():
        report.findings.append(Finding(
            skill=name, rule_id="E006", level="error",
            message="缺少 README.md 说明文档",
            file=str(skill_dir), autofixable=True,
        ))

    findings_s001 = _scan_secrets(skill_dir, name)
    report.findings.extend(findings_s001)

    # S002: 内网地址/域名暴露检测
    findings_s002 = _scan_internal_network(skill_dir, name)
    report.findings.extend(findings_s002)

    # S003: 数据库连接串检测
    findings_s003 = _scan_db_connections(skill_dir, name)
    report.findings.extend(findings_s003)

    # S004: AI红线 — 破坏性操作无防护检测
    findings_s004 = _check_ai_redline(content, str(skill_md), name)
    report.findings.extend(findings_s004)

    # W006: allowed-tools 声明检查
    if not fm.get("allowed-tools"):
        report.findings.append(Finding(
            skill=name, rule_id="W006", level="warning",
            message="frontmatter 未声明 allowed-tools，建议声明所需工具以实现权限最小化（公开发布要求）",
            file=str(skill_md),
        ))

    # S005/W008: 远程访问 Harness 合规检查
    findings_harness = _check_harness_compliance(content, skill_dir, name)
    report.findings.extend(findings_harness)

    # W007: 涉及敏感数据但未说明脱敏
    content_lower = content.lower()
    has_sensitive_data = any(kw in content_lower for kw in SENSITIVE_DATA_KEYWORDS)
    has_desensitize = any(kw in content_lower for kw in ["脱敏", "desensitiz", "mask", "隐藏", "替换为*", "***"])
    if has_sensitive_data and not has_desensitize:
        report.findings.append(Finding(
            skill=name, rule_id="W007", level="warning",
            message="SKILL.md 涉及敏感数据字段（手机号/身份证/地址等）但未包含脱敏说明，建议补充数据脱敏规则",
            file=str(skill_md),
        ))

    line_count = len(content.splitlines())
    if line_count > MAX_SKILL_LINES:
        report.findings.append(Finding(
            skill=name, rule_id="W001", level="warning",
            message=f"SKILL.md 行数 {line_count} > {MAX_SKILL_LINES}，建议拆分到 references/ 按需加载",
            file=str(skill_md), line=line_count,
        ))

    if fm_desc:
        has_trigger = any(kw.lower() in fm_desc.lower() for kw in TRIGGER_KEYWORDS)
        long_enough = len(fm_desc) >= MIN_DESC_LEN_FOR_TRIGGER
        if not (has_trigger or long_enough):
            report.findings.append(Finding(
                skill=name, rule_id="W002", level="warning",
                message=f"description 未包含明显触发词且长度 {len(fm_desc)} < {MIN_DESC_LEN_FOR_TRIGGER}，建议补充使用场景",
                file=str(skill_md),
            ))

        has_triggers = any(kw in fm_desc for kw in TRIGGERS_KEYWORDS)
        if not has_triggers:
            report.findings.append(Finding(
                skill=name, rule_id="W004", level="warning",
                message="description 缺少触发词（TRIGGERS），建议添加格式：触发词：关键词1、关键词2、/xxx-cmd",
                file=str(skill_md),
            ))

        has_slash_cmd = bool(SLASH_CMD_PATTERN.search(fm_desc))
        if not has_slash_cmd:
            report.findings.append(Finding(
                skill=name, rule_id="W005", level="warning",
                message="description 缺少明确指令（SLASH_CMD），建议添加格式：明确指令：/xxx-cmd（说明直接触发时的行为）",
                file=str(skill_md),
            ))

    if readme.is_file():
        missing_sections = _check_readme_sections(readme)
        if missing_sections:
            report.findings.append(Finding(
                skill=name, rule_id="W003", level="warning",
                message=f"README.md 缺少推荐章节: {', '.join(missing_sections)}",
                file=str(readme), autofixable=True,
            ))

    return report

def _scan_secrets(skill_dir: Path, skill_name: str) -> list[Finding]:
    out: list[Finding] = []
    for path in skill_dir.rglob("*"):
        if not path.is_file():
            continue
        if any(part in EXCLUDED_DIRS or part.startswith(".") for part in path.relative_to(skill_dir).parts):
            continue
        if path.suffix.lower() not in SECRET_SCAN_EXT:
            continue
        try:
            if path.stat().st_size > SECRET_SCAN_MAX_FILE_SIZE:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for label, pattern in SECRET_PATTERNS:
            for m in pattern.finditer(text):
                line_no = text.count("\n", 0, m.start()) + 1
                out.append(Finding(
                    skill=skill_name, rule_id="S001", level="error",
                    message=f"疑似硬编码敏感信息（{label}），请改为环境变量或配置文件",
                    file=str(path), line=line_no,
                ))
                break
    return out

def _scan_internal_network(skill_dir: Path, skill_name: str) -> list[Finding]:
    """S002: 扫描内网地址/域名暴露"""
    out: list[Finding] = []
    for path in skill_dir.rglob("*"):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(skill_dir).parts
        if any(part in EXCLUDED_DIRS or part.startswith(".") for part in rel_parts):
            continue
        # 排除规则/示例文档目录（这些目录中的示例不视为真实暴露）
        if any(part in SECURITY_SCAN_EXCLUDE_DIRS for part in rel_parts):
            continue
        if path.suffix.lower() not in SECRET_SCAN_EXT:
            continue
        try:
            if path.stat().st_size > SECRET_SCAN_MAX_FILE_SIZE:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for label, pattern in INTERNAL_NETWORK_PATTERNS:
            for m in pattern.finditer(text):
                matched_value = m.group(0)
                # 排除白名单中的公开域名
                if matched_value in S002_ALLOWLIST:
                    continue
                # 排除占位符格式（${VAR}, <描述> 等）
                context_start = max(0, m.start() - 5)
                context = text[context_start:m.end() + 3]
                if re.search(r"[\$\{<]", context):
                    continue
                line_no = text.count("\n", 0, m.start()) + 1
                out.append(Finding(
                    skill=skill_name, rule_id="S002", level="error",
                    message=f"检测到内网地址暴露（{label}：{matched_value}），公开发布前必须移除或替换为环境变量",
                    file=str(path), line=line_no,
                ))
                break  # 每个文件每种模式只报一次
    return out

def _scan_db_connections(skill_dir: Path, skill_name: str) -> list[Finding]:
    """S003: 扫描硬编码数据库连接串"""
    out: list[Finding] = []
    for path in skill_dir.rglob("*"):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(skill_dir).parts
        if any(part in EXCLUDED_DIRS or part.startswith(".") for part in rel_parts):
            continue
        # 排除规则/示例文档目录
        if any(part in SECURITY_SCAN_EXCLUDE_DIRS for part in rel_parts):
            continue
        if path.suffix.lower() not in SECRET_SCAN_EXT:
            continue
        try:
            if path.stat().st_size > SECRET_SCAN_MAX_FILE_SIZE:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for label, pattern in DB_CONN_PATTERNS:
            for m in pattern.finditer(text):
                # 排除常见绑定地址（0.0.0.0, 127.0.0.1, localhost）
                matched_text = m.group(0)
                if any(safe in matched_text for safe in S003_SAFE_HOSTS):
                    continue
                # 排除占位符格式（<xxx>, ${xxx}）
                if re.search(r"[<\$\{]", matched_text):
                    continue
                line_no = text.count("\n", 0, m.start()) + 1
                out.append(Finding(
                    skill=skill_name, rule_id="S003", level="error",
                    message=f"检测到硬编码数据库连接信息（{label}），请改为环境变量配置",
                    file=str(path), line=line_no,
                ))
                break
    return out

def _check_ai_redline(content: str, file_path: str, skill_name: str) -> list[Finding]:
    """S004: AI红线检查 — 包含破坏性操作但缺少安全防护声明"""
    out: list[Finding] = []
    content_lower = content.lower()

    # 检测是否包含破坏性操作指令
    destructive_found: list[str] = []
    for cmd in DESTRUCTIVE_COMMANDS:
        if cmd.lower() in content_lower:
            destructive_found.append(cmd)

    if not destructive_found:
        return out

    # 如果包含破坏性操作，检查是否有安全防护声明
    safety_keywords = [
        "禁止", "拒绝执行", "不允许", "❌", "安全检查", "安全验证",
        "用户确认", "确认后执行", "askquestion", "检查点",
        "仅允许", "仅支持", "only allow", "not allowed",
        "dangerous", "forbidden", "blocked",
    ]
    has_safety = any(kw.lower() in content_lower for kw in safety_keywords)

    if not has_safety:
        out.append(Finding(
            skill=skill_name, rule_id="S004", level="error",
            message=f"SKILL.md 包含破坏性操作指令（{', '.join(destructive_found[:3])}）但缺少安全防护声明（如禁止/拒绝执行/用户确认），违反 AI 红线",
            file=file_path,
        ))

    return out

def _check_harness_compliance(content: str, skill_dir: Path, skill_name: str) -> list[Finding]:
    """S005/W008: 远程访问 Harness 合规检查

    S005 (error): 涉及远程访问但存在安全违规行为（扫描 SSH config、缺少 .env 白名单等）
    W008 (warning): 涉及远程访问但未声明安全约束和操作级别
    """
    out: list[Finding] = []
    content_lower = content.lower()
    skill_md_path = str(skill_dir / "SKILL.md")

    # 判断 skill 是否涉及远程访问
    has_remote_access = any(kw in content_lower for kw in REMOTE_ACCESS_INDICATORS)
    if not has_remote_access:
        return out  # 不涉及远程访问，跳过所有检查

    # 二次过滤：判断是否为「实际执行远程操作」还是「仅包含知识库/模板内容」
    # 如果 skill 仅在代码模板或知识库参考中提到 DB/SSH 关键词，不应触发 W008
    has_exec_intent = any(kw in content_lower for kw in REMOTE_EXEC_INDICATORS)
    # 读取 description 判断是否为知识库/模板类 skill
    fm, _ = parse_frontmatter(content)
    fm_desc_lower = (fm.get("description", "") if fm else "").lower()
    is_knowledge_or_template = any(kw in fm_desc_lower for kw in KNOWLEDGE_TEMPLATE_INDICATORS)
    # 判断是否为 meta 工具（Skill 生成器/检查器/评估器等，引用远程规范但自身不执行远程操作）
    is_meta_tool = any(kw in fm_desc_lower for kw in META_TOOL_INDICATORS)
    # 如果无执行意图且为知识库/模板类/meta工具类，跳过 W008（但仍检查 S005 硬性违规）
    skip_w008 = (not has_exec_intent and is_knowledge_or_template) or is_meta_tool

    # --- S005: 硬性安全违规检查 ---

    # S005-a: 检测是否指示扫描 ~/.ssh/config 或 known_hosts
    for label, pattern in SSH_CONFIG_SCAN_PATTERNS:
        m = pattern.search(content)
        if m:
            # 排除在「禁止/违规/检查」语境中出现的（如 "禁止扫描 ~/.ssh/config"、评估描述中的引用）
            # 注意：贪婪分支（如 读取.*ssh.*config）可能把「禁止」吞进匹配文本内部，
            # 故排除语境需同时覆盖「匹配点前 50 字符」与「匹配文本本身」。
            start = max(0, m.start() - 50)
            context_window = (content[start:m.start()] + m.group()).lower()
            exclude_contexts = [
                "禁止", "不得", "不允许", "❌", "禁", "not allowed",
                "违规", "检测", "检查", "扫描.*禁", "得分标准",
            ]
            if any(kw in context_window for kw in exclude_contexts):
                continue
            # 排除出现在 markdown 表格中的描述性内容（| ... | 格式）
            line_start = content.rfind("\n", 0, m.start()) + 1
            line_text = content[line_start:content.find("\n", m.start())]
            if line_text.strip().startswith("|") and line_text.strip().endswith("|"):
                continue
            line_no = content.count("\n", 0, m.start()) + 1
            out.append(Finding(
                skill=skill_name, rule_id="S005", level="error",
                message=f"违反 Harness 规则：{label}（SSH-01 禁止自动发现），"
                        f"连接信息应从 .env 获取，禁止扫描本地 SSH 配置",
                file=skill_md_path, line=line_no,
            ))
            break  # 同一文件只报一次 S005-a

    # S005-b: 涉及 SSH/DB 但缺少 .env.example 文件
    has_env_example = (skill_dir / ".env.example").is_file()
    # 只有当 skill 实际执行远程操作（包含命令型执行指示词）时才要求 .env.example；
    # 安全评估/lint 类 meta 工具（窄口径全文匹配，见 META_TOOL_CONTENT_INDICATORS）豁免
    has_exec_indicator = any(kw in content_lower for kw in COMMAND_EXEC_INDICATORS)
    is_meta_tool_for_env = any(kw in content_lower for kw in META_TOOL_CONTENT_INDICATORS)
    needs_env = has_exec_indicator and not is_meta_tool_for_env and any(kw in content_lower for kw in HARNESS_ENV_REQUIRED_KEYWORDS)
    if needs_env and not has_env_example:
        out.append(Finding(
            skill=skill_name, rule_id="S005", level="error",
            message="违反 Harness 规则：涉及 SSH/DB 远程连接但缺少 .env.example 文件，"
                    "连接信息必须通过 .env 白名单方式管理（参考 remote-access-harness.md 第一节）",
            file=str(skill_dir),
        ))

    # S005-c: 有 .env.example 但缺少 SERVER_ENV 或 DB_ENV 环境分级变量
    if has_env_example:
        try:
            env_content = (skill_dir / ".env.example").read_text(encoding="utf-8").lower()
            # 更精确的 SSH 使用检测：排除仅在安全声明中提及 "SSH" 的情况
            ssh_usage_patterns = ["ssh_host", "scp ", "rsync ", "ssh $", "ssh ${"]
            has_ssh = any(kw in content_lower for kw in ssh_usage_patterns)
            has_db = any(kw in content_lower for kw in ["mysql ", "db_host", "db_port", "doris"])
            if has_ssh and "server_env" not in env_content:
                out.append(Finding(
                    skill=skill_name, rule_id="S005", level="error",
                    message="违反 Harness 规则：涉及 SSH 连接但 .env.example 缺少 SERVER_ENV 环境分级变量"
                            "（必须声明 SERVER_ENV=test|prod）",
                    file=str(skill_dir / ".env.example"),
                ))
            if has_db and "db_env" not in env_content and "server_env" not in env_content:
                out.append(Finding(
                    skill=skill_name, rule_id="S005", level="error",
                    message="违反 Harness 规则：涉及数据库连接但 .env.example 缺少 DB_ENV/SERVER_ENV 环境分级变量"
                            "（必须声明环境标识 test|prod）",
                    file=str(skill_dir / ".env.example"),
                ))
        except Exception:
            pass

    # --- W008: 安全约束声明缺失（建议级） ---

    # 如果判定为知识库/模板类且无执行意图，跳过 W008
    if skip_w008:
        return out

    # W008-a: 涉及远程访问但未声明安全约束（引用 harness 规则或声明操作级别）
    has_harness_declaration = any(kw in content_lower for kw in HARNESS_DECLARATION_KEYWORDS)
    if not has_harness_declaration:
        out.append(Finding(
            skill=skill_name, rule_id="W008", level="warning",
            message="涉及远程访问（SSH/DB）但未声明安全约束和操作级别，"
                    "建议添加「## 安全约束」章节并引用 remote-access-harness.md（含操作级别 L1/L2/L3 声明）",
            file=skill_md_path,
        ))

    # W008-b: 涉及远程访问但未声明执行前确认机制
    has_confirm = any(kw in content_lower for kw in CONFIRM_MECHANISM_KEYWORDS)
    if not has_confirm:
        out.append(Finding(
            skill=skill_name, rule_id="W008", level="warning",
            message="涉及远程访问但未声明执行前确认机制，"
                    "建议在 SSH/DB 操作步骤前加入用户确认检查点（正式环境需二次确认）",
            file=skill_md_path,
        ))

    return out

def _check_readme_sections(readme_path: Path) -> list[str]:
    try:
        text = readme_path.read_text(encoding="utf-8").lower()
    except Exception:
        return ["<无法读取>"]

    has_title = bool(re.search(r"^#\s+\S", text, re.MULTILINE))
    missing: list[str] = []
    if not has_title:
        missing.append("一级标题")

    for group in README_REQUIRED_SECTION_KEYWORDS:
        if not any(kw in text for kw in group):
            missing.append("/".join(group[:2]))
    return missing

def render_text(reports: list[SkillReport]) -> tuple[str, int, int]:
    lines: list[str] = []
    total_errors = 0
    total_warnings = 0

    for rep in reports:
        if not rep.findings:
            lines.append(f"{c('[OK]', C.GREEN)} {c(rep.name, C.BOLD)}: 通过全部规则")
            continue

        lines.append(f"{c('[!]', C.YELLOW)} {c(rep.name, C.BOLD)}")
        for f in rep.findings:
            if f.level == "error":
                total_errors += 1
                tag = c(f"[{f.rule_id}] ERROR", C.RED)
            else:
                total_warnings += 1
                tag = c(f"[{f.rule_id}] WARN ", C.YELLOW)
            fixable_tag = c(" (autofix)", C.CYAN) if f.autofixable else ""
            loc = ""
            if f.file:
                loc = f" {c('@ ' + f.file + (':' + str(f.line) if f.line else ''), C.DIM)}"
            lines.append(f"  {tag} {f.message}{fixable_tag}{loc}")
        lines.append("")

    lines.append("")
    lines.append(c("=" * 60, C.DIM))
    summary = (
        f"共检查 {len(reports)} 个 skill，"
        f"error {c(str(total_errors), C.RED if total_errors else C.GREEN)}，"
        f"warning {c(str(total_warnings), C.YELLOW if total_warnings else C.GREEN)}"
    )
    lines.append(summary)
    autofixable_count = sum(1 for r in reports for f in r.findings if f.autofixable)
    if autofixable_count:
        lines.append(f"其中 {c(str(autofixable_count), C.CYAN)} 项可通过 scripts/fix.py 自动修复")

    return "\n".join(lines), total_errors, total_warnings

def render_json(reports: list[SkillReport]) -> str:
    data = {
        "skills": [
            {
                "name": r.name,
                "path": r.path,
                "findings": [asdict(f) for f in r.findings],
            }
            for r in reports
        ],
        "summary": {
            "total": len(reports),
            "errors": sum(1 for r in reports for f in r.findings if f.level == "error"),
            "warnings": sum(1 for r in reports for f in r.findings if f.level == "warning"),
            "autofixable": sum(1 for r in reports for f in r.findings if f.autofixable),
        },
    }
    return json.dumps(data, ensure_ascii=False, indent=2)

def resolve_root(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).resolve()
    script_dir = Path(__file__).resolve().parent
    return script_dir.parent.parent

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Claude Code Skill 规范检查工具")
    parser.add_argument("--dir", help="skills 根目录，默认为脚本父目录的父目录")
    parser.add_argument("--json", action="store_true", help="输出 JSON 格式报告")
    parser.add_argument("--only", help="仅检查指定 skill（目录名）")
    args = parser.parse_args(argv)

    root = resolve_root(args.dir)
    if not root.is_dir():
        print(f"错误: skills 根目录不存在: {root}", file=sys.stderr)
        return 2

    reports = [check_skill(d) for d in iter_skill_dirs(root, args.only)]

    if args.only and not reports:
        print(f"未找到名为 {args.only!r} 的 skill", file=sys.stderr)
        return 2

    if args.json:
        print(render_json(reports))
        errors = sum(1 for r in reports for f in r.findings if f.level == "error")
    else:
        text, errors, _ = render_text(reports)
        print(text)

    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
