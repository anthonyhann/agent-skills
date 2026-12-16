# -*- coding: utf-8 -*-
"""前端视角 PRD 检查（profile = frontend）。

只有 4 条硬检查：结构（含排版限制）、页面对得上、交互写全、文案写具体。
其余（默认约定有没有写对、文案是不是人话）靠人读，见 ../SKILL.md 第 8 节。
"""
import re

from prd_lint_product import (VAGUE, _col, _comment_lines, _hdr, _layout_errors, _render,  # noqa: E402
                              _split_tables, _strip_fences)

PROFILE = "frontend"
PENDING = re.compile(r"待确认(?!与风险)|TBD|待补充|待定(?!决策)|XXX|xxx")
ASSET = re.compile(r"(?<![A-Za-z0-9])((?:IMG|D)-\d{2})(?!\d)")
COPY_ID = re.compile(r"(?<![A-Za-z0-9])C-\d{1,3}(?!\d)")  # 旧写法：文案编号。现在文案直接写文字
QUOTED = re.compile(r"「[^」]+」")
NEEDS_COPY = re.compile(r"提示|弹出|确认框|确认弹窗|告知")
CAPTION = re.compile(r"!\[((?:IMG|D)-\d{2})｜")
PLATFORM_SUFFIX = re.compile(r"[（(]\s*(?:PC|App|H5|小程序)(?:\s*/\s*(?:PC|App|H5|小程序))*\s*[）)]$")
OQ_LINE = re.compile(r"^\s*[-*]\s+\*\*OQ-\d+")
EMPTY = ("", "—", "-", "－")


def _section_lines(whole, prefix_re):
    """某一节标题之后、下一个二级标题之前的行号（从 1 起）。"""
    ls = whole.splitlines()
    s = next((i for i, l in enumerate(ls) if re.match(prefix_re, l)), None)
    if s is None:
        return []
    e = next((i for i in range(s + 1, len(ls)) if re.match(r"^## ", ls[i])), len(ls))
    return list(range(s + 1, e + 1))


def lint_frontend(text, path):
    prd = {"file": path, "lines": text.splitlines(), "profile": PROFILE}
    out = {"errors": [], "warnings": []}
    lines, whole = prd["lines"], _strip_fences(text)
    comments = _comment_lines(lines)
    wlines = whole.splitlines()
    tables = _split_tables(re.sub(r"\*+", "", text))  # 表格解析忽略斜体 / 粗体标记
    heads = [_hdr(t) for t in tables]
    stats = {"pages": 0, "images": 0, "elements": 0, "oqs": 0}

    def err(rid, ln, msg):
        out["errors"].append({"id": rid, "line": ln, "msg": msg})

    def cell(cells, i):
        return re.sub(r"[*\s]", "", cells[i]) if i is not None and i < len(cells) else ""

    def has(h, *names):  # 表头按「包含」匹配，"页面 / 弹窗" 也算有"页面"这一列
        return all(any(n in c for c in h) for n in names)

    # ---------- F1 结构与排版 ----------
    missing = []
    for nm in ("做什么", "涉及页面", "需要拍板"):
        if not re.search(r"^> \*\*%s\*\*" % nm, whole, flags=re.M):
            missing.append("文首「%s」" % nm)
    if not re.search(r"^> \*{0,2}v\d", whole, flags=re.M):
        missing.append("版本信息行")
    for nm, rx in (("1. 页面清单", r"^## 1\.\s*页面清单"), ("2. 页面与交互", r"^## 2\.\s*页面与交互"),
                   ("3. 示例数据", r"^## 3\.\s*示例数据"), ("4. 待确认与风险", r"^## 4\.\s*待确认与风险")):
        if not re.search(rx, whole, flags=re.M):
            missing.append(nm)
    pages = next((t for t, h in zip(tables, heads) if has(h, "页面", "端", "新增")), None)
    if pages is None:
        missing.append("页面清单表（页面 / 弹窗、端、新增 / 修改、入口与跳转、对应原稿）")
    if missing:
        err("F1", 0, "缺少：" + "、".join(missing))
    for ln, msg in _layout_errors(lines, comments):
        err("F1", ln, msg)

    # ---------- F2 页面对得上 ----------
    def norm(s):
        return re.sub(r"\s+", "", PLATFORM_SUFFIX.sub("", re.sub(r"[*`]", "", s).strip()))

    page_rows = [(ln, norm(c[0])) for ln, c in pages[2:] if any(c)] if pages is not None else []
    page_rows = [(ln, n) for ln, n in page_rows if n]
    stats["pages"] = len(page_rows)
    subs, cur = [], None
    for i in _section_lines(whole, r"^## 2\."):
        l = wlines[i - 1]
        if l.startswith("### "):
            cur = {"name": norm(l[4:]), "line": i, "text": []}
            subs.append(cur)
        elif cur is not None:
            cur["text"].append(l)
    sub_names = {s["name"] for s in subs}
    for ln, n in page_rows:
        if n not in sub_names:
            err("F2", ln, "页面清单里的「%s」在第 2 节没有对应的小节（小节标题写成「### 页面名（端）」）" % n)
    for s in subs:
        if s["name"] not in {n for _, n in page_rows}:
            err("F2", s["line"], "第 2 节的小节「%s」没有写进第 1 节的页面清单" % (s["name"] or "（无标题）"))
    captions = {}
    for i, l in enumerate(lines, 1):
        if i in comments:
            continue
        m = CAPTION.match(l.strip())
        if m:
            if m.group(1) in captions:
                err("F2", i, "图「%s」放了两次：一张图只放在一个页面下，别处写编号即可" % m.group(1))
            captions[m.group(1)] = i
        elif l.strip().startswith("!["):
            out["warnings"].append({"id": "F2", "line": i, "msg": "图注没有以图片编号开头，改成 ![IMG-nn｜图 N｜端｜内容]"})
    stats["images"] = len(captions)
    for s in subs:
        if not any(CAPTION.match(t.strip()) for t in s["text"]) and "没有原型图" not in "\n".join(s["text"]):
            err("F2", s["line"], "「%s」没有原型图：放一张图注以 IMG-nn 开头的图，或写明「没有原型图」并用一两句话说明页面从上到下有哪些区域" % s["name"])
    referenced = set()
    for i, l in enumerate(lines, 1):
        if i not in comments:
            referenced |= set(ASSET.findall(l))
    for a in sorted(referenced - set(captions)):
        err("F2", 0, "正文引用的图「%s」没有放到任何页面下（图注写成 ![IMG-nn｜图 N｜端｜内容]）" % a)

    # ---------- F3 交互写全、F4 文案写具体（逐行检查元素表） ----------
    n_tbl = 0
    for t, h in zip(tables, heads):
        if not has(h, "元素", "显示", "操作", "文案"):
            continue
        n_tbl += 1
        i_el, i_op, i_cp = _col(h, "元素"), _col(h, "操作"), _col(h, "文案")
        for ln, c in t[2:]:
            if not any(c):
                continue
            stats["elements"] += 1
            name = cell(c, i_el) or "这一行"
            op_raw = c[i_op] if i_op is not None and i_op < len(c) else ""
            cp_raw = c[i_cp] if i_cp is not None and i_cp < len(c) else ""
            op = re.sub(r"\s", "", op_raw)
            if op in EMPTY:
                err("F3", ln, "「%s」没写点了之后怎样：写「操作 → 反馈」，不能操作的写「仅展示」" % name)
            elif "→" not in op and "仅展示" not in op:
                err("F3", ln, "「%s」的「操作 → 反馈」要写成「做了什么 → 页面变成什么样」，不能操作的写「仅展示」" % name)
            row = "|".join(c)
            if VAGUE.search(row):
                err("F3", ln, "「%s」有模糊词（%s），改成能判定的说法" % (name, "、".join(sorted(set(VAGUE.findall(row))))))
            if COPY_ID.search(row):
                err("F4", ln, "「%s」的文案不再编号，直接把具体的字写进文案列" % name)
            elif re.sub(r"\s", "", cp_raw) not in EMPTY and not QUOTED.search(cp_raw):
                err("F4", ln, "「%s」的文案要直接写出具体的字，用「」括起来" % name)
            if NEEDS_COPY.search(op_raw) and not (QUOTED.search(cp_raw) or QUOTED.search(op_raw)):
                err("F4", ln, "「%s」出现了提示或确认框，同一行要写出具体的文案；这个弹窗如果有自己的小节，这里改写成「打开某某弹窗」" % name)
    if page_rows and not n_tbl:
        err("F3", 0, "第 2 节没有元素表（元素 / 显示与状态 / 操作 → 反馈 / 文案）")
    for i, l in enumerate(lines, 1):
        if i not in comments and PENDING.search(l) and not l.strip().startswith("|"):
            err("F3", i, "正文出现「待确认 / TBD / 待补充」，没定的事登记到第 4 节")
            break
    stats["oqs"] = sum(1 for i, l in enumerate(lines, 1) if i not in comments and OQ_LINE.match(l))

    prd["stats"] = stats
    return prd, out


RULE_HELP = {
    "F1": ("结构与排版",
           "文首 3 行（做什么 / 涉及页面 / 需要拍板）+ 信息行；正文 1~4 节（页面清单、页面与交互、示例数据、待确认与风险）；"
           "页面清单表有页面、端、新增 / 修改；标题 ≤ 3 级、表 ≤ 8 列、单元格 ≤ 200 字",
           "按 templates/prd-template-frontend.md 补齐；太宽的表拆开或改成列表"),
    "F2": ("页面对得上",
           "页面清单里的每个页面在第 2 节都有小节，第 2 节的每个小节都在页面清单里；每个小节有原型图或写明「没有原型图」；"
           "正文引用的图片编号都放了图",
           "补小节或补页面清单的一行；把图放到所属页面下，图注以 IMG-nn 开头"),
    "F3": ("交互写全",
           "元素表每行都写了「操作 → 反馈」，不能操作的写「仅展示」；没有模糊词和「待确认」",
           "补上点了之后页面变成什么样；把模糊说法改成能判定的；没定的事登记到第 4 节"),
    "F4": ("文案写具体",
           "文案列写了内容的行，文案是用「」括起来的具体文字，不是编号或「同上」；操作里出现提示、弹出确认框的行，同一行写出了具体的字",
           "把具体的字写进文案列；有自己的小节的弹窗，按钮那一行改写成「打开某某弹窗」"),
}


def render_frontend(prd, out, fmt):
    st = prd["stats"]
    stat_line = "页面 %d ｜ 图片 %d ｜ 元素 %d ｜ OQ %d" % (st["pages"], st["images"], st["elements"], st["oqs"])
    return _render(prd, out, fmt, RULE_HELP, stat_line, "前端视角 frontend")


GOOD = """# 示例 前端 PRD

<!-- profile: frontend -->

> **做什么**：给门店列表加「批量导出」按钮。
> **涉及页面**：PC 两个：门店列表页（修改）、批量导出弹窗（新增）。
> **需要拍板**：没有阻断开发的事。

> v1.0 ｜ 状态：草稿 ｜ 产品：张三 ｜ 前端：李四 ｜ 2026-12-09 ｜ 来源：https://kb.example.com/page/1

## 1. 页面清单

这次只改 PC 端的两个页面。

| 页面 / 弹窗 | 端 | 新增 / 修改 | 入口与跳转 | 对应原稿 |
|---|---|---|---|---|
| 门店列表页 | PC | 修改 | 左侧菜单进入；点「批量导出」打开弹窗 | 草稿第 2 节 |
| 批量导出弹窗 | PC | 新增 | 从门店列表页打开；关闭后回到门店列表页 | 草稿第 2 节 |

## 2. 页面与交互

### 门店列表页（PC）

门店列表页没有原型图，只多一个按钮。

| 元素 | 显示与状态 | 操作 → 反馈 | 文案 |
|---|---|---|---|
| 工具栏「批量导出」按钮 | 没有门店时置灰 | 点击 → 打开批量导出弹窗；鼠标移到置灰的按钮上 → 出现提示 | 「没有可导出的门店」 |
| 导出成功提示 | 出现 3 秒后消失 | 仅展示 | 「导出任务已创建」 |

### 批量导出弹窗（PC）

弹窗让商家勾选要导出的列。

![IMG-01｜图 1｜PC｜批量导出弹窗](images/placeholder.png)

| 元素 | 显示与状态 | 操作 → 反馈 | 文案 |
|---|---|---|---|
| 「导出」按钮 | 导出中置灰 | 点击 → 关闭弹窗，页面顶部出现导出成功提示「导出任务已创建」 | — |

## 3. 示例数据

两条门店样例对应导出的列。

| 示例 | 门店名 | 电话 |
|---|---|---|
| 常见的一条 | 朝阳大悦城店 | 138＊＊＊＊1234 |
| 资料没填全 | 望京店 | — |

## 4. 待确认与风险

- **OQ-1 — 导出中能否再次打开弹窗：** 产品负责人定，2026-12-12 前，不阻断。
- 风险：筛选结果接近 2 万家时，等待可能超过 10 秒 → 显示进度。

---

## 附录 A · 变更记录

| 日期 | 版本 | 变更 |
|---|---|---|
| 2026-12-09 | v1.0 | 初稿 |
"""


def selftest():
    """好样例通过；每条规则各有反例。"""
    p, o = lint_frontend(GOOD, "good.md")
    assert not o["errors"] and not o["warnings"], o["errors"] + o["warnings"]
    bad = GOOD.replace("> **需要拍板**：没有阻断开发的事。\n", "")
    p, o = lint_frontend(bad, "bad-f1.md")
    assert any(e["id"] == "F1" for e in o["errors"]), o["errors"]
    bad = GOOD.replace("| 批量导出弹窗 | PC | 新增 |", "| 导出弹窗 | PC | 新增 |")
    p, o = lint_frontend(bad, "bad-f2a.md")
    assert sum(e["id"] == "F2" for e in o["errors"]) == 2, o["errors"]
    bad = GOOD.replace("弹窗让商家勾选要导出的列。", "弹窗让商家勾选要导出的列，见图 IMG-02。")
    p, o = lint_frontend(bad, "bad-f2b.md")
    assert any(e["id"] == "F2" and "IMG-02" in e["msg"] for e in o["errors"]), o["errors"]
    bad = GOOD.replace("| 点击 → 打开批量导出弹窗；鼠标移到置灰的按钮上 → 出现提示 |", "| — |")
    p, o = lint_frontend(bad, "bad-f3.md")
    assert any(e["id"] == "F3" for e in o["errors"]), o["errors"]
    for tag, bad in (("文案不是具体的字", GOOD.replace("| 「导出任务已创建」 |", "| 导出成功的提示 |")),
                     ("文案还在用编号", GOOD.replace("「没有可导出的门店」", "C-1")),
                     ("出现提示却没写文案", GOOD.replace("「没有可导出的门店」", "—")),
                     ("缺示例数据", GOOD.replace("## 3. 示例数据", "## 3. 其他"))):
        p, o = lint_frontend(bad, "bad.md")
        assert any(e["id"] == "F4" for e in o["errors"]) if tag != "缺示例数据" else any(e["id"] == "F1" for e in o["errors"]), (tag, o["errors"])
    return True
