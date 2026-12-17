#!/usr/bin/env python3
"""
skill-linter: Claude Code Skill 自动修复工具

用法:
    python3 scripts/fix.py [--dir <skills_root>] [--yes] [--only <skill_name>]

可自动修复项（低风险白名单）:
    E001  skill.md -> SKILL.md 改名（git mv 优先）
    E006  缺 README.md 时，基于 frontmatter 生成骨架
    W003  README.md 缺章节时，追加占位

不会自动修复: E002/E003/E004/E005/S001/W001/W002（高风险或需人工判断）。

默认 dry-run，打印修复计划；使用 --yes 才真正写盘。
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from check import (  # noqa: E402
    C, c, color_enabled,
    check_skill, iter_skill_dirs, parse_frontmatter, resolve_root,
    README_REQUIRED_SECTION_KEYWORDS, _check_readme_sections,
    _find_skill_md_exact,
)

def _is_git_repo(path: Path) -> bool:
    try:
        subprocess.run(
            ["git", "-C", str(path), "rev-parse", "--is-inside-work-tree"],
            check=True, capture_output=True, timeout=5,
        )
        return True
    except Exception:
        return False

def _git_mv(src: Path, dst: Path) -> bool:
    try:
        subprocess.run(
            ["git", "-C", str(src.parent), "mv", src.name, dst.name],
            check=True, capture_output=True, timeout=10,
        )
        return True
    except Exception:
        return False

def fix_e001(skill_dir: Path, apply: bool) -> tuple[bool, str]:
    skill_md, real_name = _find_skill_md_exact(skill_dir)
    if skill_md is None or real_name == "SKILL.md":
        return False, "E001: 无需处理"

    src = skill_dir / real_name
    dst = skill_dir / "SKILL.md"

    if not apply:
        return True, f"E001: 计划将 {src} 改名为 SKILL.md"

    if _is_git_repo(skill_dir) and _git_mv(src, dst):
        return True, f"E001: git mv 完成 {real_name} -> SKILL.md"

    tmp = skill_dir / f".__skill_md_tmp_{os.getpid()}"
    try:
        shutil.move(str(src), str(tmp))
        shutil.move(str(tmp), str(dst))
        return True, f"E001: 文件系统 rename 完成 {real_name} -> SKILL.md"
    except Exception as exc:
        if tmp.exists():
            try:
                shutil.move(str(tmp), str(src))
            except Exception:
                pass
        return False, f"E001: 改名失败 - {exc}"

def _extract_frontmatter_fields(skill_dir: Path) -> dict[str, str]:
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        skill_md = skill_dir / "skill.md"
    if not skill_md.is_file():
        return {}
    try:
        fm, _ = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
        return fm or {}
    except Exception:
        return {}

def _render_readme_skeleton(skill_dir: Path) -> str:
    fields = _extract_frontmatter_fields(skill_dir)
    name = fields.get("name", skill_dir.name).strip() or skill_dir.name
    desc = fields.get("description", "").strip()

    lines = [
        f"# {name}",
        "",
        "## 简介",
        "",
        desc if desc else "<!-- TODO: 补充 skill 简介 -->",
        "",
        "## 使用场景",
        "",
        "<!-- TODO: 描述典型使用场景、触发词、适用范围 -->",
        "",
        "## 快速开始",
        "",
        "<!-- TODO: 补充安装、运行、示例用法 -->",
        "",
        "## 相关文件",
        "",
        f"- [SKILL.md](SKILL.md): Agent 指令入口",
        "",
    ]
    return "\n".join(lines)

def fix_e006(skill_dir: Path, apply: bool) -> tuple[bool, str]:
    readme = skill_dir / "README.md"
    if readme.is_file():
        return False, "E006: 无需处理"

    if not apply:
        return True, f"E006: 计划生成 {readme} 骨架"

    content = _render_readme_skeleton(skill_dir)
    try:
        readme.write_text(content, encoding="utf-8")
        return True, f"E006: 已生成 {readme}（骨架，请补全 TODO）"
    except Exception as exc:
        return False, f"E006: 写入失败 - {exc}"

def fix_w003(skill_dir: Path, apply: bool) -> tuple[bool, str]:
    readme = skill_dir / "README.md"
    if not readme.is_file():
        return False, "W003: 无 README，跳过（由 E006 处理）"

    missing = _check_readme_sections(readme)
    if not missing:
        return False, "W003: 无需处理"

    section_map = {
        "一级标题": None,
        "简介/概述": "## 简介\n\n<!-- TODO: 补充 skill 简介 -->",
        "使用场景/场景": "## 使用场景\n\n<!-- TODO: 描述典型使用场景 -->",
        "快速开始/快速上手": "## 快速开始\n\n<!-- TODO: 补充安装、运行、示例用法 -->",
    }

    append_blocks: list[str] = []
    prepend_title: str | None = None
    for item in missing:
        if item == "一级标题":
            prepend_title = f"# {skill_dir.name}\n\n"
        else:
            block = section_map.get(item)
            if block:
                append_blocks.append(block)

    if not (prepend_title or append_blocks):
        return False, "W003: 未识别出可补全的章节"

    if not apply:
        return True, f"W003: 计划为 {readme} 补全章节: {', '.join(missing)}"

    try:
        original = readme.read_text(encoding="utf-8")
        new_content = original
        if prepend_title:
            new_content = prepend_title + new_content
        if append_blocks:
            if not new_content.endswith("\n"):
                new_content += "\n"
            new_content += "\n" + "\n\n".join(append_blocks) + "\n"
        readme.write_text(new_content, encoding="utf-8")
        return True, f"W003: 已为 {readme} 补全章节: {', '.join(missing)}"
    except Exception as exc:
        return False, f"W003: 写入失败 - {exc}"

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Claude Code Skill 规范自动修复工具")
    parser.add_argument("--dir", help="skills 根目录")
    parser.add_argument("--only", help="仅处理指定 skill（目录名）")
    parser.add_argument("--yes", action="store_true", help="真正执行修复（默认 dry-run）")
    args = parser.parse_args(argv)

    root = resolve_root(args.dir)
    if not root.is_dir():
        print(f"错误: skills 根目录不存在: {root}", file=sys.stderr)
        return 2

    mode_tag = c("[APPLY]", C.GREEN) if args.yes else c("[DRY-RUN]", C.YELLOW)
    print(f"{mode_tag} 扫描目录: {root}")
    print()

    total_changes = 0
    total_failed = 0

    for skill_dir in iter_skill_dirs(root, args.only):
        report = check_skill(skill_dir)
        autofix_rules = {f.rule_id for f in report.findings if f.autofixable}
        if not autofix_rules:
            continue

        print(c(f"[skill] {skill_dir.name}", C.BOLD))

        for rule_id in ("E001", "E006", "W003"):
            if rule_id not in autofix_rules:
                continue
            fn = {"E001": fix_e001, "E006": fix_e006, "W003": fix_w003}[rule_id]
            changed, msg = fn(skill_dir, args.yes)
            if changed:
                total_changes += 1
                icon = c("✓", C.GREEN)
            else:
                icon = c("-", C.DIM)
            print(f"  {icon} {msg}")

        print()

    print(c("=" * 60, C.DIM))
    if args.yes:
        print(f"已完成 {c(str(total_changes), C.GREEN)} 项修复")
    else:
        print(f"待修复 {c(str(total_changes), C.CYAN)} 项，加 --yes 执行实际修改")

    if total_failed > 0:
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())
