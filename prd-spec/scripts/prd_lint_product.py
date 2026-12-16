# -*- coding: utf-8 -*-
"""产品视角 PRD 检查（profile = product）。

只保留 6 条硬检查：结构、图示资产、需求与验收、待定问题、多租户红线、篇幅排版。
其余（技术越界、排版细节、名词重名）不再用机器管，靠人读。
"""
import re

PROFILE = "product"

ASSET_TYPES = ("图片", "流程图", "思维导图", "PlantUML", "时序图", "其他图示")
STATUS_OK = ("已迁入", "原稿无", "不适用", "已删除")
ASSET_ID = re.compile(r"(?:IMG|D)-\d{2}")

VAGUE = re.compile(r"合理|适当|尽量|友好|灵活|必要时|快速|良好|足够|优雅|简洁|正确|正常|尽快|适时|相应地")
PENDING = re.compile(r"待确认|TBD|待补充|待定(?!决策)|XXX|xxx")
FILE_REF = re.compile(r"[\w\-./\u4e00-\u9fff]+\.(drawio|xml|puml|plantuml|mmd|svg|png|jpe?g|gif|webp|vsd[x]?|pdf)\b|https?://", re.I)
FR_LINE = re.compile(r"^\s*[-*]\s+\*\*FR-(\d+)\s*[—-]\s*([^*]+?)\*\*\s*[：:]?\s*(.*)$")
AC_LINE = re.compile(r"^\s+[-*]\s+(?:\*\*)?AC-(\d+)(?:\*\*)?\s*[：:]\s*(.*)$")
OQ_LINE = re.compile(r"^\s*[-*]\s+\*\*OQ-(\d+)\s*[—-]\s*([^*]+?)\*\*\s*[：:]?\s*(.*)$")
CJK = re.compile(r"[\u4e00-\u9fff]")
TENANT_WORDS = re.compile(r"商家|租户|多租户")
ISOLATION = re.compile(r"其他商家|跨商家|跨租户|商家 ?B|租户 ?B|数据不存在|隔离|互不可见|看不到.*的")


def _split_tables(text):
    tables, cur = [], []
    for i, ln in enumerate(text.splitlines(), 1):
        if ln.strip().startswith("|"):
            cur.append((i, [c.strip() for c in ln.strip().strip("|").split("|")]))
        elif cur:
            tables.append(cur)
            cur = []
    if cur:
        tables.append(cur)
    return tables


def _hdr(rows):
    return [re.sub(r"[*\s]", "", c) for c in rows[0][1]]


def _col(h, name):
    return next((i for i, c in enumerate(h) if name in c), None)


def _section(text, start_re):
    m = re.search(start_re, text, flags=re.M)
    if not m:
        return ""
    rest = text[m.end():]
    n = re.search(r"^## ", rest, flags=re.M)
    return rest[:n.start()] if n else rest


def _strip_fences(text):
    out, fence = [], False
    for ln in text.splitlines():
        if ln.strip().startswith("```"):
            fence = not fence
            out.append("")
            continue
        out.append("" if fence else ln)
    return "\n".join(out)


def _comment_lines(lines):
    marked, inside = set(), False
    for i, ln in enumerate(lines, 1):
        if ln.strip().startswith("<!--"):
            inside = True
        if inside:
            marked.add(i)
        if "-->" in ln:
            inside = False
    return marked


def _count_words(s):
    s = re.sub(r"\]\([^)]*\)", "]", s)
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    return len(CJK.findall(s)) + len(re.findall(r"[A-Za-z0-9_]+", s))


def _layout_errors(lines, comments):
    """两种视角共用的排版检查：标题不超过 3 级、表不超过 8 列、单元格不超过 200 字。返回 (行号, 说明)。"""
    out = []
    for idx, ln in enumerate(lines):
        s = ln.strip()
        if idx + 1 in comments:
            continue
        if s.startswith("#### "):
            out.append((idx + 1, "标题超过 3 级，改成粗体引导句"))
        if s.startswith("|") and (idx == 0 or not lines[idx - 1].strip().startswith("|")):
            cells = s.strip("|").split("|")
            if len(cells) > 8:
                out.append((idx + 1, "表格 %d 列，超过 8 列；拆表或改列表" % len(cells)))
        if s.startswith("|"):
            for c in s.strip("|").split("|"):
                if len(c.strip()) > 200:
                    out.append((idx + 1, "单元格超过 200 字：%s…，拆成两行或缩短" % c.strip()[:16]))
                    break
    return out


def lint_product(text, path):
    prd = {"file": path, "lines": text.splitlines(), "profile": PROFILE, "t0": 0, "seen": set(),
           "errors": [], "warnings": []}
    out = {"errors": prd["errors"], "warnings": prd["warnings"]}
    lines = prd["lines"]
    whole = _strip_fences(text)
    comments = _comment_lines(lines)
    stats = {"images": 0, "diagrams": 0, "frs": 0, "acs": 0, "t0": 0, "words": 0, "modules": 0}

    def err(rid, ln, msg):
        out["errors"].append({"id": rid, "line": ln, "msg": msg})

    # ---------- P1 结构 ----------
    missing = []
    if not re.search(r"^> \*\*一句话\*\*", whole, flags=re.M):
        missing.append("文首「一句话」引用块")
    if not re.search(r"^> \*{0,2}v\d", whole, flags=re.M):
        missing.append("版本信息行")
    for nm, rx in (("1. 故事背景", r"^## 1\."), ("2. 用户期望", r"^## 2\."), ("3. 功能&设计", r"^## 3\."), ("4. 待定决策&风险", r"^## 4\.")):
        if not re.search(rx, whole, flags=re.M):
            missing.append(nm)
    sec3 = _section(whole, r"^## 3\.")
    stats["modules"] = len(set(re.findall(r"\bE\d{2}\b", "\n".join(l for l in sec3.splitlines() if l.startswith("### E") or re.match(r"^\|[^|]*\bE\d{2}\b", l)))))
    if stats["modules"] == 0:
        missing.append("第 3 节里的功能模块（E01~）")
    if not re.search(r"https?://", _section(whole, r"^## 附录 C")):
        missing.append("附录 C 参考资料里的链接")
    if not re.search(r"^## 附录 D", whole, flags=re.M):
        missing.append("附录 D 变更记录")
    handoff = _section(whole, r"^## 附录 E")
    if "原型" not in handoff or not re.search(r"api-doc-from-design|tech-design|open design|接口文档|技术方案", handoff, re.I):
        missing.append("附录 E 下游交接（原型 + 接口文档 / 技术方案）")
    if missing:
        err("P1", 0, "缺少：" + "、".join(missing))

    # ---------- P2 图示资产 ----------
    stats["images"] = len(re.findall(r"!\[[^\]]*\]\([^)]+\)", text))
    plain = re.sub(r"\*+", "", text)  # 表格解析忽略斜体 / 粗体标记
    asset = next((t for t in _split_tables(plain) if {"资产编号", "类型", "原稿数量"} <= set(_hdr(t))), None)
    if asset is None:
        err("P2", 0, "缺「图示资产盘点」表（资产编号 / 类型 / 原稿位置 / 原稿数量 / 迁入状态 / 所在模块 / 文件 / 图注或转写）")
    else:
        h = _hdr(asset)
        ci = {k: _col(h, k) for k in ("资产编号", "类型", "原稿数量", "迁入状态", "存证", "源文件", "转写")}
        declared_img, evidence_img, declared, deleted = 0, 0, set(), set()
        inv_lines = {ln for ln, _ in asset}

        def cell(cells, k):
            i = ci[k]
            return cells[i] if i is not None and i < len(cells) else ""

        for ln, cells in asset[2:]:
            typ, qty, st = cell(cells, "类型"), cell(cells, "原稿数量"), cell(cells, "迁入状态")
            typ_base = re.sub(r"（.*?）|\(.*?\)", "", typ).split("/")[0].strip()
            if typ_base not in ASSET_TYPES:
                err("P2", ln, "类型「%s」不在允许范围（%s）" % (typ, "/".join(ASSET_TYPES)))
                continue
            ids = re.findall(r"\b(?:IMG|D)-\d{2}\b", cell(cells, "资产编号"))
            for bad in set(re.findall(r"(?:IMG|D)-\w+", cell(cells, "资产编号"))) - set(ids):
                prd["warnings"].append({"id": "P2", "line": ln, "msg": "资产编号「%s」应写成 IMG-nn / D-nn 两位数，否则正文和图注按编号找不到它" % bad})
            declared |= set(ids)
            if st == "已删除":
                deleted |= set(ids)  # 编号保留只为不重排，正文不会再引用，不提醒
            if not re.fullmatch(r"\d+", qty):
                err("P2", ln, "原稿数量要写数字，当前「%s」" % qty)
                continue
            if st not in STATUS_OK:
                err("P2", ln, "迁入状态只能是 已迁入 / 原稿无 / 不适用 / 已删除，当前「%s」" % st)
            if st == "原稿无" and int(qty) > 0:
                err("P2", ln, "原稿有 %s 项，状态却写「原稿无」" % qty)
            if st == "已迁入":
                files = cell(cells, "存证") + cell(cells, "源文件")
                if typ_base == "图片":
                    declared_img += int(qty)
                else:
                    stats["diagrams"] += 1
                    if re.search(r"\.(png|jpe?g|gif|webp|svg)\b", files, flags=re.I):
                        evidence_img += 1
                    if not FILE_REF.search(files):
                        err("P2", ln, "图示「%s」缺存证 / 源文件" % cell(cells, "资产编号"))
                    if len(cell(cells, "转写")) < 2:
                        err("P2", ln, "图示「%s」缺转写（Mermaid 或结构化大纲）" % cell(cells, "资产编号"))
        n_img_only = stats["images"] - evidence_img
        if n_img_only < declared_img:
            err("P2", 0, "图片没迁全：盘点表写了 %d 张，正文只有 %d 张" % (declared_img, n_img_only))
        referenced = set()
        for i, l in enumerate(lines, 1):
            if i not in inv_lines and i not in comments:
                referenced |= set(re.findall(r"\b(?:IMG|D)-\d{2}\b", l))
        captioned = set(re.findall(r"!\[((?:IMG|D)-\d{2})｜", text))
        for r in sorted(referenced - declared):
            err("P2", 0, "正文引用的图示「%s」没在盘点表登记（编号就是坐标，要一一对应）" % r)
        for d in sorted(x for x in declared - referenced - captioned - deleted if x.startswith("IMG-")):
            prd["warnings"].append({"id": "P2", "line": 0, "msg": "盘点表登记的图片「%s」在正文没有任何引用或图注" % d})
        for i, l in enumerate(lines, 1):
            m = re.match(r"!\[(图 [^]]*?)\]\(", l)
            if m:
                prd["warnings"].append({"id": "P2", "line": i, "msg": "图注「%s」没有以资产编号开头，改成 ![IMG-nn｜图 N｜端｜内容]" % m.group(1)})

    # ---------- P3 需求与验收 ----------
    fr_ids, ac_ids, ac_defs = {}, {}, {}
    for i, ln in enumerate(lines, 1):
        if i in comments:
            continue
        m = FR_LINE.match(ln)
        if m:
            fid = "FR-" + m.group(1)
            fr_ids[fid] = i
            if len(m.group(2).strip()) < 2 or len(m.group(3).strip()) < 8:
                err("P3", i, "%s 写得太短：谁，在什么条件下，可以做什么，结果是什么" % fid)
            continue
        m = AC_LINE.match(ln)
        if m:
            aid, rest = "AC-" + m.group(1), m.group(2)
            if not all(k in rest for k in ("假设", "当", "那么")):
                err("P3", i, "%s 要写成「假设 …，当 …，那么 …」" % aid)
            ac_defs[aid] = i
            j = i - 2
            while j >= 0 and not FR_LINE.match(lines[j]) and not lines[j].startswith("#"):
                j -= 1
            fm = FR_LINE.match(lines[j]) if j >= 0 else None
            if fm:
                ac_ids.setdefault("FR-" + fm.group(1), []).append(aid)
            else:
                prd["warnings"].append({"id": "P3", "line": i, "msg": "%s 没有对应的需求行" % aid})
    cap = next((t for t in _split_tables(plain) if {"需求细则", "交互说明", "限制条件"} <= set(_hdr(t))), None)
    if cap is not None:
        h = _hdr(cap)
        i_fr, i_ix, i_lim, i_ac = (_col(h, k) for k in ("需求细则", "交互说明", "限制条件", "验收"))
        for ln, cells in cap[2:]:
            if i_ac >= len(cells) or not cells:
                continue
            fm = re.search(r"FR-(\d+)", cells[i_fr])
            if not fm:
                err("P3", ln, "需求细则这格缺 FR-n")
                continue
            fid = "FR-" + fm.group(1)
            fr_ids.setdefault(fid, ln)
            if len(re.sub(r"\*|FR-\d+", "", cells[i_fr]).strip()) < 10:
                err("P3", ln, "%s 写得太短：谁，在什么条件下，可以做什么，结果是什么" % fid)
            for nm, i in (("交互说明", i_ix), ("限制条件", i_lim)):
                if len(cells[i].strip()) < 4:
                    err("P3", ln, "%s 缺「%s」" % (fid, nm))
            row = "|".join(cells)
            vm = VAGUE.search(row)
            if vm:
                err("P3", ln, "%s 有模糊词（%s），改成能判定的说法" % (fid, "、".join(sorted(set(VAGUE.findall(row))))))
            acs = [x.strip() for x in re.split(r"[；;]", cells[i_ac]) if x.strip()]
            if not acs or not all(re.match(r"AC-\d+", x) for x in acs):
                err("P3", ln, "%s 的验收要写「AC-n 假设 …，当 …，那么 …」，多条用「；」分开" % fid)
                continue
            for x in acs:
                aid = "AC-" + re.match(r"AC-(\d+)", x).group(1)
                if not all(k in x for k in ("假设", "当", "那么")):
                    err("P3", ln, "%s 要写成「假设 …，当 …，那么 …」" % aid)
                ac_defs[aid] = ln
                ac_ids.setdefault(fid, []).append(aid)
    if not fr_ids:
        err("P3", 0, "第 3 节没有需求：用需求表（需求细则 / 交互说明 / 限制条件 / 验收）或列表「- **FR-n — 短标题：** 一句话」+ 缩进 AC")
    for fid, ln in fr_ids.items():
        if not ac_ids.get(fid):
            err("P3", ln, "%s 没有验收" % fid)
        vm = VAGUE.search(lines[ln - 1])
        if vm:
            err("P3", ln, "%s 有模糊词（%s）" % (fid, "、".join(sorted(set(VAGUE.findall(lines[ln - 1]))))))
    for i, ln in enumerate(lines, 1):
        if i not in comments and PENDING.search(ln) and not ln.strip().startswith("|"):
            err("P3", i, "正文出现「待确认 / TBD / 待补充」，没定的事登记到第 4 节 OQ")
            break
    stats["frs"], stats["acs"] = len(fr_ids), len(ac_defs)

    # ---------- P4 待定问题 ----------
    blocking = []
    for i, ln in enumerate(lines, 1):
        m = OQ_LINE.match(ln)
        if not m or i in comments:
            continue
        stats["t0"] += 1
        oid, rest = "OQ-" + m.group(1), m.group(3)
        if not re.search(r"\d{4}-\d{2}-\d{2}|联调|UAT|评审|上线前|接口评审", rest):
            err("P4", i, "%s 缺「什么时候要」（日期，或 联调 / UAT / 评审 / 上线前）" % oid)
        if "阻断" not in rest:
            err("P4", i, "%s 没写「阻断 / 不阻断」" % oid)
        if "不阻断" not in rest and re.search(r"阻断", rest):
            blocking.append(oid)
    head = "\n".join(lines[:15])
    for b in blocking:
        if b not in head:
            err("P4", 0, "阻断开发的 %s 没在文首点名" % b)

    # ---------- P5 多租户红线 ----------
    if TENANT_WORDS.search(whole) and not ISOLATION.search(whole):
        err("P5", 0, "文档提到商家 / 租户，但没有一条跨商家隔离的规则或验收（如「其他商家的账号看不到本商家数据」）")

    # ---------- P6 篇幅与排版 ----------
    narrative = "".join(_section(whole, rx) for rx in (r"^## 1\.", r"^## 2\.", r"^## 4\."))
    stats["words"] = _count_words(narrative)
    if stats["words"] > 3500:
        err("P6", 0, "第 1、2、4 节约 %d 字，超过 3500 字（中需求应在 2500 以内）：细节下沉或按领域拆分" % stats["words"])
    for ln, msg in _layout_errors(lines, comments):
        err("P6", ln, msg)

    prd["stats"] = stats
    return prd, out


RULE_HELP = {
    "P1": ("结构完整", "文首 4 行 + 信息行；正文 1~4 节；第 3 节里有功能模块；附录 C 有链接、D 变更记录、E 下游交接",
            "按 templates/prd-template.md 补齐；没有的附录整节删掉"),
    "P2": ("图示资产", "原稿的图全部迁入：盘点表一行一个资产、图片数对得上、图示有存证 + 源文件 + 转写、正文引用的编号都登记",
            "补盘点表行；图放到所属模块后面；图注以编号开头"),
    "P3": ("需求与验收", "每条需求一句话，带交互说明、限制条件和「假设 / 当 / 那么」验收；没有模糊词和「待确认」",
            "补齐缺的格；把模糊说法改成能判定的"),
    "P4": ("待定问题", "每条 OQ 写清谁来定、什么时候要、是否阻断；阻断项在文首点名",
            "补 OQ 行；阻断项同步到文首"),
    "P5": ("多租户红线", "提到商家 / 租户，就必须有跨商家隔离的规则或验收", "在附录 A 或验收里补一条隔离规则"),
    "P6": ("篇幅与排版", "第 1、2、4 节 ≤ 3500 字；标题 ≤ 3 级；表 ≤ 8 列；单元格 ≤ 200 字", "拆表、拆行、缩短"),
}


def _render(prd, out, fmt, rule_help, stat_line, label):
    """两种视角共用的报告渲染；规则说明、统计行和视角名称由调用方传入。"""
    errs, warns = out["errors"], out["warnings"]
    if fmt == "json":
        import json
        return json.dumps({"file": prd["file"], "profile": prd["profile"], "pass": not errs, "errors": errs,
                           "warnings": warns, "stats": prd.get("stats", {})}, ensure_ascii=False, indent=2)
    order = [k for k in rule_help if any(x["id"] == k for x in errs + warns)]
    if fmt == "human":
        L = ["# PRD 检查结果（人读版）", "文件: %s ｜ 检查模式: %s" % (prd["file"], label),
             "结论: **%s** — %d 项必须修复，%d 项提醒" % ("通过" if not errs else "不通过", len(errs), len(warns)),
             "统计: %s" % stat_line, ""]
        for n, k in enumerate(order, 1):
            rows = [x for x in errs if x["id"] == k] + [x for x in warns if x["id"] == k]
            name, meaning, fix = rule_help[k]
            L += ["## %d. %s（%s）— %d 处" % (n, name, k, len(rows)), "查什么: %s" % meaning, "怎么改: %s" % fix, "",
                  "| 位置 | 说明 |", "|---|---|"]
            L += ["| %s | %s |" % (("第 %d 行" % x["line"]) if x.get("line") else "全文", x["msg"].replace("|", "\\|")) for x in rows]
            L.append("")
        L.append("%s（%d errors, %d warnings）" % ("PASS" if not errs else "FAIL", len(errs), len(warns)))
        return "\n".join(L)
    L = ["# PRD lint 报告（%s）" % label, "文件: %s" % prd["file"], stat_line, ""]
    for k in order:
        rows = [x for x in errs if x["id"] == k] + [x for x in warns if x["id"] == k]
        L += ["## %s（%d FAIL, %d WARN）" % (k, len([x for x in errs if x["id"] == k]), len([x for x in warns if x["id"] == k])),
              "| 规则 | 行号 | 说明 |", "|---|---|---|"]
        L += ["| %s | %s | %s |" % (x["id"], x["line"] or "-", x["msg"].replace("|", "\\|")) for x in rows]
        L.append("")
    L.append("%s（%d errors, %d warnings）" % ("PASS" if not errs else "FAIL", len(errs), len(warns)))
    return "\n".join(L)


def render_product(prd, out, fmt):
    st = prd["stats"]
    stat_line = "正文 %d 字 ｜ 图片 %d ｜ 图示 %d ｜ 模块 %d ｜ FR %d ｜ AC %d ｜ OQ %d" % (
        st["words"], st["images"], st["diagrams"], st["modules"], st["frs"], st["acs"], st["t0"])
    return _render(prd, out, fmt, RULE_HELP, stat_line, "产品视角 product")


GOOD = """# 示例 PRD

> **一句话**：给商家一个出餐上报按钮，支付 3 分钟内不能误点。
> **为什么现在**：骑手常在商家出餐前到店。
> **成功长什么样**：支付 3 分钟内的出餐上报点击为 0。
> **需要拍板**：阻断开发 —— 时长是否可配置（OQ-1）。

> v1.0 ｜ 状态：草稿 ｜ 负责人：张三 ｜ 评审：李四 / 王五 ｜ 2026-12-03 ｜ 来源：https://kb.example.com/page/1

## 1. 故事背景

商家在支付后立刻点出餐上报，骑手到店时餐还没好。最痛的是高峰期的中小商家。

## 2. 用户期望

- 目标：减少误点。怎么量：出餐上报日志；最低可上线 0 次；本次目标 0 次；长期水位 0 次。

## 3. 功能&设计

一张表从业务领域看到需求细则。

| 领域 / 模块 | 功能 | 需求细则 | 交互说明 | 限制条件 | 验收 | 图示 |
|---|---|---|---|---|---|---|
| 订单履约 · **E01** 出餐上报 | 出餐上报 | **FR-01** 支付后置灰：当订单支付成功未满 180 秒时，商家看到出餐上报按钮置灰且没有倒计时 | 订单列表 → 出餐上报按钮（置灰 → 可点 → 已出餐） | 起算点是支付成功时间 | AC-01 假设 订单支付时间为 179 秒前，当 商家打开订单列表，那么 出餐上报按钮置灰且无倒计时文字 | IMG-01（图 1） |

原稿图示跟在所属模块后面。

![IMG-01｜图 1｜PC｜出餐上报按钮置灰](images/placeholder.png)

图示资产逐项盘点如下，合计必须等于原稿实际数量。

| 资产编号 | 类型 | 原稿位置 | 原稿数量 | 迁入状态 | 所在模块 | 文件（存证 / 源文件） | 图注 / 转写 |
|---|---|---|---|---|---|---|---|
| IMG-01 | 图片 | 原稿一 | 1 | 已迁入 | E01 | images/placeholder.png | 图 1｜PC｜出餐上报按钮置灰 |
| D-01 | 流程图 | — | 0 | 原稿无 | — | — | — |

## 4. 待定决策&风险

- **OQ-1 — 时长是否可配置：** 产品负责人定，2026-12-08 前，阻断开发。
- 风险：订单缺支付时间 → 按钮不置灰并记日志。

---

## 附录 A · 关键规则

- **INV-1 — 按钮可见：** 置灰期间按钮保持可见，不隐藏。
- **INV-2 — 商家隔离：** 其他商家的账号看不到本商家的订单与上报记录。

## 附录 C · 参考资料

- 内部：原 PRD https://kb.example.com/page/1
- 外部：无

## 附录 D · 变更记录

版本与变化如下。

| 日期 | 版本 | 变更 | 决策 |
|---|---|---|---|
| 2026-12-03 | v1.0 | 初稿 | — |

## 附录 E · 下游交接

- 原型生成：读第 3 节功能&设计，文案只取文内文案。
- 接口文档：以本 PRD 为需求描述走 `api-doc-from-design`。
- 技术方案：走 `tech-design`。
"""


def selftest():
    """好样例通过；每条规则各有一个反例。"""
    p, o = lint_product(GOOD, "good.md")
    assert not o["errors"], o["errors"]
    bad = GOOD.replace("| D-01 | 流程图 | — | 0 | 原稿无 | — | — | — |", "| D-01 | 流程图 | 原稿 | 1 | 已迁入 | E01 | — | — |")
    p, o = lint_product(bad, "bad-p2.md")
    assert any(e["id"] == "P2" for e in o["errors"]), o["errors"]
    bad = GOOD.replace("| **FR-01** 支付后置灰：当订单支付成功未满 180 秒时，商家看到出餐上报按钮置灰且没有倒计时 |", "| **FR-01** 尽快置灰：适当时置灰出餐上报按钮 |")
    p, o = lint_product(bad, "bad-p3.md")
    assert any(e["id"] == "P3" for e in o["errors"]), o["errors"]
    bad = GOOD.replace("- **OQ-1 — 时长是否可配置：** 产品负责人定，2026-12-08 前，阻断开发。", "- **OQ-2 — 时长是否可配置：** 产品负责人定，2026-12-08 前，阻断开发。")
    p, o = lint_product(bad, "bad-p4.md")
    assert any(e["id"] == "P4" for e in o["errors"]), o["errors"]
    bad = GOOD.replace("- **INV-2 — 商家隔离：** 其他商家的账号看不到本商家的订单与上报记录。\n", "").replace("## 1. 故事背景\n\n", "## 1. 故事背景\n\n本功能服务多租户商家。\n\n")
    p, o = lint_product(bad, "bad-p5.md")
    assert any(e["id"] == "P5" for e in o["errors"]), o["errors"]
    bad = GOOD.replace("## 1. 故事背景\n\n", "## 1. 故事背景\n\n" + "| " + " | ".join(["列%d" % i for i in range(9)]) + " |\n" + "|---|" * 9 + "\n\n")
    p, o = lint_product(bad, "bad-p6.md")
    assert any(e["id"] == "P6" for e in o["errors"]), o["errors"]
    ok = GOOD.replace("| D-01 | 流程图 | — | 0 | 原稿无 | — | — | — |",
                      "| D-01 | 流程图 | — | 0 | 原稿无 | — | — | — |\n| IMG-02 | 图片 | 原稿一 | 1 | 已删除 | E01 | — | 原第 2 张，需求已砍掉 |")
    p, o = lint_product(ok, "ok-deleted.md")
    assert not o["errors"] and not o["warnings"], o["errors"] + o["warnings"]
    p, o = lint_product(GOOD.replace("| D-01 | 流程图 |", "| D-01R | 流程图 |"), "bad-p2-id.md")
    assert any(w["id"] == "P2" and "D-01R" in w["msg"] for w in o["warnings"]), o["warnings"]
    return True
