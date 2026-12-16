#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PRD 检查入口。两种检查模式：产品视角 product（6 条硬检查，实现在 prd_lint_product.py）、
前端视角 frontend（4 条硬检查，实现在 prd_lint_frontend.py）。

用法：
    python3 scripts/prd_lint.py <prd.md> [--profile product|frontend] [--format text|human|json]
    python3 scripts/prd_lint.py --selftest
没传 --profile 时自动识别：文档里有 <!-- profile: frontend --> 标记，或者正文是前端 PRD 的结构（文首「做什么」、第 2 节页面与交互），按 frontend 检查；否则按 product 检查。
退出码：0 通过 / 1 有必须修复项 / 2 用法错误。
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prd_lint_frontend import lint_frontend, render_frontend, selftest as frontend_selftest  # noqa: E402
from prd_lint_product import lint_product, render_product, selftest as product_selftest  # noqa: E402

PROFILES = {"product": (lint_product, render_product), "frontend": (lint_frontend, render_frontend)}


FRONTEND_SHAPE = re.compile(r"^## 2\. 页面与交互|^> \*\*做什么\*\*", re.M)


def detect_profile(path):
    """前端 PRD 的标记通常在定稿时随注释一起删掉，所以同时按文档结构识别。"""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return "product"
    return "frontend" if "<!-- profile: frontend -->" in text or FRONTEND_SHAPE.search(text) else "product"


def main(argv=None):
    ap = argparse.ArgumentParser(description="PRD 检查（product 产品视角 6 条硬检查；frontend 前端视角 4 条硬检查）")
    ap.add_argument("prd", nargs="?", help="PRD 文件路径")
    ap.add_argument("--profile", default=None,
                    help="product（产品视角，默认）或 frontend（前端视角）；不传则按文档里的 profile 标记识别")
    ap.add_argument("--format", default="text", choices=["text", "human", "json"],
                    help="text 机器读（默认）｜ human 中文规则名与修法，贴评审附录 ｜ json 脚本消费")
    ap.add_argument("--selftest", action="store_true", help="跑内置自测（两种模式）")
    a = ap.parse_args(argv)

    if a.profile is not None and a.profile not in PROFILES:
        print("检查模式「%s」不存在或已移除（旧的 agent-core / unified 已于 2026-12 移除）：产品 PRD 用 product，前端 PRD 用 frontend。" % a.profile)
        return 2

    if a.selftest:
        try:
            ok = product_selftest() and frontend_selftest()
        except AssertionError as e:
            print("selftest FAIL: %s" % e)
            return 1
        print("selftest PASS" if ok else "selftest FAIL")
        return 0 if ok else 1

    if not a.prd:
        ap.print_usage()
        return 2
    if not os.path.isfile(a.prd):
        print("文件不存在: %s" % a.prd)
        return 2
    profile = a.profile or detect_profile(a.prd)
    lint, render = PROFILES[profile]
    text = open(a.prd, encoding="utf-8").read()
    prd, out = lint(text, a.prd)
    print(render(prd, out, a.format))
    return 0 if not out["errors"] else 1


if __name__ == "__main__":
    sys.exit(main())
