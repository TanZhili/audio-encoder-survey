#!/usr/bin/env python3
"""
Generate an editable PowerPoint deck (.pptx) for the 6-stage audio encoder roadmap
using the official Huawei light 16:9 template (13.339" x 7.5").

All roadmap nodes, connectors, arrows, AND badges, intermediate-tower callouts,
and cross-stage budget tables are native editable PowerPoint shapes/tables
built directly from ledger/six-stages.json and ledger/evidence.json.

Output:
  /home/chiliktam/git/hermes/projects/audio-encoder-survey/audio-encoder-roadmap.pptx
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "huawei_template_official.pptx"
SIX_JSON = ROOT / "ledger" / "six-stages.json"
EV_JSON = ROOT / "ledger" / "evidence.json"
OUT_PPTX = ROOT / "audio-encoder-roadmap.pptx"

FONT = "Microsoft YaHei"
CIRC = "①②③④⑤⑥"

# Official Huawei VIS palette + roadmap semantic colors
C_RED = RGBColor(199, 0, 10)          # #C7000A Huawei Red
C_RED2 = RGBColor(233, 0, 47)         # #E9002F Huawei Red 2
C_ORANGE = RGBColor(244, 161, 0)      # #F4A100 Huawei Orange
C_INK = RGBColor(29, 29, 26)          # #1D1D1A Primary text
C_DARK = RGBColor(50, 58, 56)         # Secondary dark
C_GRAY = RGBColor(96, 104, 102)       # Muted note
C_BORDER = RGBColor(206, 218, 213)    # Grid rule
C_WHITE = RGBColor(255, 255, 255)
C_ZEBRA = RGBColor(245, 248, 246)
C_OWN_BG = RGBColor(255, 248, 246)
C_OWN_BD = RGBColor(234, 188, 178)
C_COL_BG = RGBColor(234, 242, 237)
C_COL_BD = RGBColor(195, 214, 204)

# Node style map: (fill, border, title_color, dashed)
NODE_STYLES = {
    "train": (RGBColor(224, 241, 234), RGBColor(23, 100, 82),  RGBColor(18, 76, 62),  False),
    "reuse": (RGBColor(237, 243, 251), RGBColor(57, 101, 137), RGBColor(34, 70, 102), False),
    "input": (RGBColor(242, 245, 245), RGBColor(101, 123, 128), RGBColor(58, 76, 80), False),
    "via":   (RGBColor(243, 237, 247), RGBColor(114, 78, 120), RGBColor(88, 56, 102), True),
    "side":  (RGBColor(252, 242, 223), RGBColor(150, 96, 25),  RGBColor(130, 80, 18), True),
    "plan":  (RGBColor(255, 240, 235), C_RED,                  C_RED,                 True),
}


def set_dash(shape, val: str = "dash") -> None:
    ln = shape.line._get_or_add_ln()
    for child in list(ln):
        if child.tag.endswith("prstDash"):
            ln.remove(child)
    ln.append(parse_xml(f'<a:prstDash {nsdecls("a")} val="{val}"/>'))


def add_arrow_connector(
    slide,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: RGBColor,
    width_pt: float = 1.5,
    dashed: bool = False,
    elbow: bool = False,
):
    ctype = MSO_CONNECTOR.ELBOW if elbow else MSO_CONNECTOR.STRAIGHT
    conn = slide.shapes.add_connector(ctype, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    conn.line.color.rgb = color
    conn.line.width = Pt(width_pt)
    if dashed:
        set_dash(conn, "dash")
    ln = conn.line._get_or_add_ln()
    ln.append(parse_xml(f'<a:tailEnd {nsdecls("a")} type="triangle" w="med" len="med"/>'))
    return conn


def style_para(p, text: str, size: float, bold: bool, color: RGBColor, align=PP_ALIGN.LEFT, space_after: float = 0.0, line_spacing: float = 1.08):
    p.text = ""
    p.alignment = align
    p.space_before = Pt(0)
    p.space_after = Pt(space_after)
    p.line_spacing = line_spacing
    run = p.add_run()
    run.text = text
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return run


def add_textbox(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    lines: list[tuple],
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    name: str | None = None,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for idx, item in enumerate(lines):
        text, size, bold, color = item[:4]
        sa = item[4] if len(item) > 4 else 0.0
        ls = item[5] if len(item) > 5 else 1.08
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        style_para(p, text, size, bold, color, align=align, space_after=sa, line_spacing=ls)
    return tb


def add_card(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill: RGBColor,
    border: RGBColor | None,
    lines: list[tuple],
    dashed: bool = False,
    rounded: bool = True,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.MIDDLE,
    border_pt: float = 1.25,
):
    stype = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(stype, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded and shp.adjustments:
        shp.adjustments[0] = 0.09
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if border is not None:
        shp.line.color.rgb = border
        shp.line.width = Pt(border_pt)
        if dashed:
            set_dash(shp, "dash")
    else:
        shp.line.fill.background()
    tf = shp.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    for idx, item in enumerate(lines):
        text, size, bold, color = item[:4]
        sa = item[4] if len(item) > 4 else 0.0
        ls = item[5] if len(item) > 5 else 1.05
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        style_para(p, text, size, bold, color, align=align, space_after=sa, line_spacing=ls)
    return shp


def fmt_num(x: float) -> str:
    s = f"{x:,.1f}"
    return s[:-2] if s.endswith(".0") else s


def short_compute(node: dict, resources: dict) -> str:
    k = node["cost"]
    if k == "na":
        return "固定变换 · 无造塔"
    if k == "up":
        return "继承 · 历史另计"
    if k == "nd":
        return "自研待测 · 独立建账" if node["kind"] == "plan" else "卡时未披露"
    special = {
        "hubert-dev": "256×GPU · 墙钟未知",
        "g8or24": "8×GPU · 墙钟未知",
        "rwdev": "1 轮消融 · 28–32 h",
        "midalign": "8×GPU · ≈192 卡时",
        "midtotal": "全程 ≈19,200 卡时",
        "slam-run": "4×GPU · ≈16 卡时",
        "aura4": "4×GPU · 墙钟未知",
        "qrl": "仅 RL：32×A100 ≤768 卡时",
        "gem12": "整机 12,288×TPUv4",
        "legotpu": "TPU Pod · 张数未知",
        "spirit64": "64×A100 · ≈21,504 卡时",
        "w2base": "64×V100 · ≈2,458 卡时",
        "af512": "512×A100 · 墙钟未知",
        "af128": "128×A100 · 墙钟未知",
        "afn128": "128×H100 · 墙钟未知",
        "mel16": "16×H100 · 墙钟未知",
        "qvae32": "32×A100 · 墙钟未知",
        "dash8": "8×A100 · 墙钟未知",
    }
    if k in special:
        return special[k]
    rr = resources.get(k, {})
    cnt = rr.get("count")
    chip = rr.get("chip", "-")
    ch = rr.get("card_hours")
    if cnt and chip != "-":
        return f"{fmt_num(cnt)}×{chip}" + (f" · ≈{fmt_num(ch)} 卡时" if ch is not None else " · 墙钟未知")
    return "卡时未披露"


def new_content_slide(prs: Presentation, layout_text, badge_num: int, title_text: str):
    slide = prs.slides.add_slide(layout_text)
    # Remove default Content Placeholder (idx=10) to avoid overlap
    for sp in list(slide.shapes):
        if sp.is_placeholder and sp.placeholder_format.idx == 10:
            sp.element.getparent().remove(sp.element)
    # Reuse official Subtitle placeholder (idx=1) and position neatly at top
    ph = slide.placeholders[1]
    ph.left = Inches(0.92)
    ph.top = Inches(0.32)
    ph.width = Inches(12.00)
    ph.height = Inches(0.54)
    ph.text = ""
    ph.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    style_para(ph.text_frame.paragraphs[0], title_text, 18.0, True, C_INK, align=PP_ALIGN.LEFT)

    # Huawei orange module badge
    add_card(
        slide, 0.36, 0.40, 0.46, 0.38, C_ORANGE, None,
        [(f"{badge_num:02d}", 12.0, True, C_WHITE)],
        rounded=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
    )
    # Subtle divider line under header
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.36), Inches(0.90), Inches(12.62), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = C_BORDER
    line.line.fill.background()
    return slide


def draw_roadmap_slide(
    prs: Presentation,
    layout_text,
    badge_num: int,
    title_text: str,
    cols: list[dict],
    routes_subset: list[dict],
    resources: dict,
    footnote: str,
):
    slide = new_content_slide(prs, layout_text, badge_num, title_text)

    # Compact legend bar (y=0.96")
    legend_items = [
        ("plan", "红虚=自研规划"),
        ("train", "绿=训练本步"),
        ("reuse", "蓝=继承权重"),
        ("input", "灰=输入前端"),
        ("via", "紫虚=中间造塔"),
        ("side", "棕虚=旁路分支"),
    ]
    lx = 0.36
    for kind, label in legend_items:
        bg, bd, fg, dsh = NODE_STYLES[kind]
        sw = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(lx), Inches(1.00), Inches(0.18), Inches(0.17))
        sw.fill.solid()
        sw.fill.fore_color.rgb = bg
        sw.line.color.rgb = bd
        sw.line.width = Pt(1.1)
        if dsh:
            set_dash(sw, "dash")
        w_lab = 1.24 if "虚" in label else 1.06
        add_textbox(slide, lx + 0.20, 0.96, w_lab, 0.24, [(label, 9.0, True, fg)])
        lx += 0.22 + w_lab + 0.04

    add_textbox(
        slide, 8.78, 0.96, 4.20, 0.24,
        [("提示：跨空列≠做过该阶段；AND=双路汇入；全图对象均可直接编辑", 8.5, False, C_GRAY)],
        align=PP_ALIGN.RIGHT,
    )

    # Grid geometry (slide is 13.339" x 7.500", footer sits at y>=6.91")
    LEFT_X = 0.36
    LABEL_W = 1.88
    GRID_X = LEFT_X + LABEL_W + 0.08  # 2.32"
    COL_W = 1.775                     # 6 * 1.775 = 10.65", ends at 12.97"
    BOX_W = 1.65
    HDR_Y = 1.25
    HDR_H = 0.46

    add_card(
        slide, LEFT_X, HDR_Y, LABEL_W, HDR_H,
        C_RED, None,
        [("路线 / 家族分组", 10.5, True, C_WHITE)],
        rounded=True, align=PP_ALIGN.CENTER,
    )
    for i, c in enumerate(cols):
        cx = GRID_X + i * COL_W
        add_card(
            slide, cx, HDR_Y, COL_W - 0.05, HDR_H,
            C_COL_BG, C_COL_BD,
            [(f"{CIRC[i]} {c['title']}", 9.5, True, RGBColor(20, 68, 56)),
             (c["sub"], 7.5, False, C_GRAY)],
            rounded=True, align=PP_ALIGN.LEFT, border_pt=0.9,
        )

    # Swimlane rows from y=1.77" to y=6.56" (height = 4.79")
    y_start = 1.77
    y_end = 6.56
    gap = 0.06
    weights = [1.85 if max(s["track"] for s in r["stops"]) > 1 else 1.0 for r in routes_subset]
    avail = (y_end - y_start) - gap * (len(routes_subset) - 1)
    unit_h = avail / sum(weights)

    y = y_start
    for ridx, r in enumerate(routes_subset):
        max_tr = max(s["track"] for s in r["stops"])
        row_h = unit_h * (1.85 if max_tr > 1 else 1.0)
        is_own = (r["group"] == "自研路线")
        row_bg = C_OWN_BG if is_own else (C_WHITE if ridx % 2 == 0 else C_ZEBRA)
        row_bd = C_OWN_BD if is_own else C_BORDER

        # Row background band
        band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(LEFT_X), Inches(y), Inches(12.61), Inches(row_h))
        band.fill.solid()
        band.fill.fore_color.rgb = row_bg
        band.line.color.rgb = row_bd
        band.line.width = Pt(1.0 if is_own else 0.65)

        if is_own:
            bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(LEFT_X), Inches(y), Inches(0.06), Inches(row_h))
            bar.fill.solid()
            bar.fill.fore_color.rgb = C_RED
            bar.line.fill.background()

        # Left label
        badge = r["group"] + (" · AND" if r["join"] == "AND" else " · 分叉" if r["join"] == "分支" else "")
        add_textbox(
            slide, LEFT_X + 0.08, y + 0.03, LABEL_W - 0.10, row_h - 0.06,
            [
                (badge, 7.8, True, C_RED if is_own else RGBColor(55, 100, 88)),
                (r["name"], 9.8, True, C_RED if is_own else C_INK),
                (r["sub"], 7.6, False, C_GRAY),
            ],
            valign=MSO_ANCHOR.MIDDLE,
        )

        # Node geometry (generous track gap=0.22" for 2-track rows so vertical arrows & AND pills never touch cards)
        nodes = {s["id"]: s for s in r["stops"]}
        tr_gap = 0.22
        bh = min(0.64, (row_h - 0.12) if max_tr == 1 else (row_h - 0.12 - tr_gap) / 2.0)
        coords = {}
        for sid, s in nodes.items():
            nx = GRID_X + (s["col"] - 1) * COL_W + 0.04
            if max_tr == 1:
                ny = y + (row_h - bh) / 2.0
            else:
                ny = y + 0.06 + (s["track"] - 1) * (bh + tr_gap)
            coords[sid] = (nx, ny)

        # Track incoming edges to place AND pills cleanly
        in_all = defaultdict(list)
        in_h = defaultdict(list)
        for a, b in r["edges"]:
            in_all[b].append(a)
            if abs(coords[a][0] - coords[b][0]) > 0.05:
                in_h[b].append(a)

        # Draw edges
        for a, b in r["edges"]:
            ax, ay = coords[a]
            bx, by = coords[b]
            bk = nodes[b]["kind"]
            ak = nodes[a]["kind"]
            is_plan_edge = (bk == "plan" or ak == "plan")
            arr_col = RGBColor(150, 96, 25) if bk == "side" else (C_RED if is_plan_edge else RGBColor(52, 118, 98))
            is_dash = (bk == "side" or is_plan_edge)
            if abs(ax - bx) < 0.05:
                cx = ax + BOX_W / 2.0
                if by > ay:
                    add_arrow_connector(slide, cx, ay + bh, cx, by, arr_col, 1.4, is_dash, False)
                else:
                    add_arrow_connector(slide, cx, ay, cx, by + bh, arr_col, 1.4, is_dash, False)
            else:
                if bx > ax:
                    sx, ex = ax + BOX_W, bx
                else:
                    sx, ex = ax, bx + BOX_W
                sy = ay + bh / 2.0
                ey = by + bh / 2.0
                if len(in_h[b]) > 1:
                    idx_h = sorted(in_h[b], key=lambda k: coords[k][1]).index(a)
                    ey = by + bh * (0.34 if idx_h == 0 else 0.66)
                add_arrow_connector(slide, sx, sy, ex, ey, arr_col, 1.5, is_dash, abs(sy - ey) > 0.04)

        # Draw AND pill for multi-input merges (strictly inside gap, never touching any node box)
        for b, srcs in in_all.items():
            if len(srcs) > 1 and r["join"] == "AND":
                bx, by = coords[b]
                if len(in_h[b]) > 1:
                    px, py = bx - 0.36, by + bh / 2.0 - 0.085
                else:
                    px, py = bx + BOX_W / 2.0 + 0.08, by + bh + (tr_gap - 0.17) / 2.0
                add_card(
                    slide, px, py, 0.32, 0.17,
                    RGBColor(230, 242, 236), RGBColor(77, 133, 116),
                    [("AND", 7.0, True, RGBColor(29, 89, 72))],
                    rounded=True, align=PP_ALIGN.CENTER, border_pt=0.8,
                )

        # Draw intermediate-tower purple callouts
        for tr in r.get("transitions", []):
            x1, y1 = coords[tr["fr"]]
            x2, _ = coords[tr["to"]]
            vw = 1.72
            vx = (x1 + BOX_W + x2) / 2.0 - vw / 2.0
            vy = y + (row_h - bh) / 2.0
            bg, bd, fg, dsh = NODE_STYLES["via"]
            add_card(
                slide, vx, vy, vw, bh, bg, bd,
                [
                    ("中间造塔：" + tr["name"], 7.6, True, fg),
                    (tr["data"], 7.2, False, C_INK),
                    (short_compute(tr, resources), 6.8, False, C_GRAY),
                ],
                dashed=dsh, rounded=True, align=PP_ALIGN.CENTER, border_pt=1.2,
            )

        # Draw stage boxes
        for sid, s in nodes.items():
            nx, ny = coords[sid]
            bg, bd, fg, dsh = NODE_STYLES[s["kind"]]
            add_card(
                slide, nx, ny, BOX_W, bh, bg, bd,
                [
                    (s["name"], 8.4, True, fg),
                    (s["data"], 7.3, False, C_INK),
                    (short_compute(s, resources), 6.9, False, C_GRAY),
                ],
                dashed=dsh, rounded=True, align=PP_ALIGN.LEFT,
                border_pt=(1.5 if s["kind"] == "plan" else 1.2),
            )

        y += row_h + gap

    # Footnote above template footer (template footer starts at y=6.91")
    add_textbox(slide, 0.36, 6.60, 12.60, 0.28, [(footnote, 8.8, False, C_GRAY)])


def add_styled_table(slide, x: float, y: float, w: float, h: float, col_widths: list[float], headers: list[str], rows_data: list[list[str]], font_pt: float = 10.0):
    tbl_shape = slide.shapes.add_table(len(rows_data) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shape.table
    for j, cw in enumerate(col_widths):
        tbl.columns[j].width = Inches(cw)

    for j, htxt in enumerate(headers):
        cell = tbl.cell(0, j)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_RED
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.06)
        cell.margin_right = Inches(0.06)
        cell.margin_top = Inches(0.03)
        cell.margin_bottom = Inches(0.03)
        style_para(cell.text_frame.paragraphs[0], htxt, font_pt + 0.5, True, C_WHITE, align=PP_ALIGN.CENTER)

    for i, rdata in enumerate(rows_data, 1):
        has_own = any(k in rdata[0] or k in rdata[-1] for k in ("港研", "北京", "盘古"))
        bg = C_OWN_BG if has_own else (C_WHITE if i % 2 == 1 else C_ZEBRA)
        for j, val in enumerate(rdata):
            cell = tbl.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            is_own_cell = (j in (0, len(rdata) - 1)) and any(k in val for k in ("港研", "北京", "盘古"))
            style_para(
                cell.text_frame.paragraphs[0],
                val,
                font_pt,
                bold=(j == 0 or is_own_cell),
                color=(C_RED if is_own_cell else C_INK),
                align=(PP_ALIGN.CENTER if j == 0 else PP_ALIGN.LEFT),
                line_spacing=1.06,
            )
    return tbl


def add_transition_slides(prs: Presentation, layout_text, transitions: list[dict]):
    """Split the 8 stage-to-stage transitions cleanly across 2 high-readability slides (12pt body)."""
    headers = ["左 → 右跃迁", "典型公开与自研路线", "核心训练任务与参数更新", "可比数据量（统一口径）", "可核算力锚点（原设备 / H200 / 910B2）"]
    col_w = [1.58, 2.22, 2.95, 2.75, 3.12]

    # Slide A: ①→②, ①→③, ②→④, ③→④ (上游表征/SSL/ASR 与专职 LLM ASR)
    s_a = new_content_slide(prs, layout_text, 4, "跨阶段跃迁总账（1/2）：声学表征、SSL 与监督识别 → LLM 专职转写")
    rows_a = []
    for tr in transitions[:4]:
        rows_a.append([
            tr["path"],
            "公开：" + tr["public"] + chr(10) + "自研：" + tr["own"],
            tr["task"],
            tr["data"],
            tr["compute"],
        ])
    add_styled_table(s_a, 0.36, 1.04, 12.62, 5.38, col_w, headers, rows_a, font_pt=10.5)
    add_textbox(
        s_a, 0.36, 6.52, 12.62, 0.34,
        [("口径说明：无标注音频小时不可与配对转写小时混加；复用同批 20 万 h 训 AED 与 LLM 支路不可相加为 40 万 h；跨芯片折算按稠密 FP16 峰值（V100=125, A100=312, H100/H200=989.5, 910B2=376 TFLOPS）。", 9.0, False, C_GRAY)],
    )

    # Slide B: ③→⑤, ②→⑤, ①→④/⑤, ①/②/⑤→⑥ (通用音频理解、Encoder-Free 与空间音频)
    s_b = new_content_slide(prs, layout_text, 5, "跨阶段跃迁总账（2/2）：通用音频理解、Encoder-Free 与空间音频演进")
    rows_b = []
    for tr in transitions[4:]:
        rows_b.append([
            tr["path"],
            "公开：" + tr["public"] + chr(10) + "自研：" + tr["own"],
            tr["task"],
            tr["data"],
            tr["compute"],
        ])
    add_styled_table(s_b, 0.36, 1.04, 12.62, 5.38, col_w, headers, rows_b, font_pt=10.5)
    add_textbox(
        s_b, 0.36, 6.52, 12.62, 0.34,
        [("口径说明：音频小时（h/万 h）、问答样本对（万对/万条）与多模态 token（B/T token）不可直接互换；缺墙钟阶段须以目标集群 200 稳定步实测吞吐 q 按 T = W/(N·q) 排期。", 9.0, False, C_GRAY)],
    )


def add_self_routes_slide(prs: Presentation, layout_text):
    """3-column deep comparison of 港研1, 北京·盘古→北京, 港研2 using unified 12pt body text."""
    slide = new_content_slide(prs, layout_text, 6, "三条自研路线立项定位、外部标杆与首轮受控验证抓手")
    cards = [
        (
            "港研1 · 通用音频理解",
            "路径：③ FireRedASR2-AED → ⑤ 通用音频 LLM",
            C_RED,
            [
                ("起点与复用", "直接继承 20 万 h 已训 FireRedASR2 Conformer 编码器，省去从零造 ASR 塔；上游转写数据作历史沉没成本单列。"),
                ("外部双标杆", "方案 A 对标 AF-Whisper→AF3（先 512×A100 富描述二次造塔再接 LLM）；方案 B 对标 Qwen2-Audio（52 万 h 直连多任务，免二次造塔）。"),
                ("核心风险点", "逐字稿偏置易抑制环境声与音乐细节，或在扩通用理解时把原普通话/方言 CER 训崩。"),
                ("验收与实验", "同 7B LLM 拉齐直连 vs 轻量描述对齐 A/B；必须做“静音输入 / 互换音轨”反事实盲测防纯文本蒙题。"),
            ],
        ),
        (
            "北京·盘古 → 北京",
            "路径：① 表征 → ② SSL(盘古) → ④ LLM ASR(北京)",
            RGBColor(23, 100, 82),
            [
                ("起点与分工", "「北京·盘古」从①起步做②大规模无标掩码 SSL 底座；「北京」跳过独立③ AED 直接接入④ LLM 做专职转写。"),
                ("外部双标杆", "直接对标 Seed-ASR（770 万 h LUISE 无标 → 56.2 万 h 冻 LLM 反传更新 2B 塔与桥），参考 Qwen-Audio-3.0 的多段解冻＋GRPO。"),
                ("核心风险点", "SSL 末层常因重建目标回退至局部声学；若直接双冻结只训线性桥，WER 几乎翻倍（SLAM 表 4）。"),
                ("验收与实验", "先在盘古冻结各层跑音素/词边界线性探针选层；同语料对比独立 AED 基线，重点查方言、混说与热词偏置。"),
            ],
        ),
        (
            "港研2 · Encoder-Free",
            "路径：① RedAE 连续表征 → ⑤ 通用音频 LLM",
            RGBColor(57, 101, 137),
            [
                ("起点与架构", "彻底取消外置深层 ASR/SSL 语音塔，以自研低帧率连续自编码表征 RedAE 直接送入 LLM 主干做通用音频理解。"),
                ("外部双标杆", "前端压缩对标 Qwen-Audio-VAE（12.5 Hz，32×A100）与 VibeVoice σ-VAE（7.5 Hz）；去塔理解对标 Mel-LLM（16×H100）与 Gemma 4。"),
                ("核心风险点", "声学→音素负担转移至 LLM 前十几层，噪声转写易落后有塔基线；RedAE 造前端成本须独立建账。"),
                ("验收与实验", "与港研1 同数据同底座拉齐评测，验证冻结教师跨组件蒸馏（CARD）能否抹平掉点，并核算长音频显存与首字延迟。"),
            ],
        ),
    ]

    for idx, (head, sub, hcol, items) in enumerate(cards):
        cx = 0.36 + idx * 4.26
        cw = 4.10
        # Header banner
        add_card(
            slide, cx, 1.04, cw, 0.72, hcol, None,
            [(head, 14.0, True, C_WHITE), (sub, 9.5, False, RGBColor(245, 248, 246))],
            rounded=True, align=PP_ALIGN.LEFT,
        )
        # Unified single textbox inside card body (zero overlap risk, strict 12pt body)
        body_bg = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(cx), Inches(1.82), Inches(cw), Inches(4.92))
        if body_bg.adjustments:
            body_bg.adjustments[0] = 0.03
        body_bg.fill.solid()
        body_bg.fill.fore_color.rgb = RGBColor(250, 251, 250)
        body_bg.line.color.rgb = C_BORDER
        body_bg.line.width = Pt(1.0)

        # Merge all sections into one text_frame so paragraphs never collide
        tb = slide.shapes.add_textbox(Inches(cx + 0.10), Inches(1.90), Inches(cw - 0.20), Inches(4.78))
        tb.name = f"self-route-card-{idx+1}"
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.02)
        tf.margin_top = tf.margin_bottom = Inches(0.02)
        for i, (k, v) in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_before = Pt(0)
            p.space_after = Pt(7 if i < len(items) - 1 else 0)
            p.line_spacing = 1.12
            r1 = p.add_run()
            r1.text = f"■ {k}："
            r1.font.name = FONT
            r1.font.size = Pt(12.0)
            r1.font.bold = True
            r1.font.color.rgb = hcol
            r2 = p.add_run()
            r2.text = v
            r2.font.name = FONT
            r2.font.size = Pt(12.0)
            r2.font.bold = False
            r2.font.color.rgb = C_INK


def validate_pptx(path: Path) -> None:
    """Verify structure, font rules, bounds (13.339" x 7.5"), and zero empty slides."""
    prs = Presentation(str(path))
    W = prs.slide_width / 914400
    H = prs.slide_height / 914400
    assert len(prs.slides) == 8, f"Expected 8 slides, got {len(prs.slides)}"
    total_shapes = 0
    for idx, sl in enumerate(prs.slides, 1):
        n_sh = len(sl.shapes)
        total_shapes += n_sh
        assert n_sh > 0 or idx == 8, f"Slide {idx} has no shapes"
        for sh in sl.shapes:
            left = sh.left / 914400
            top = sh.top / 914400
            right = (sh.left + sh.width) / 914400
            bottom = (sh.top + sh.height) / 914400
            assert left >= -0.05 and top >= -0.05, f"Slide {idx} shape {sh.name} negative coords ({left:.2f},{top:.2f})"
            assert right <= W + 0.15 and bottom <= H + 0.15, f"Slide {idx} shape {sh.name} out of bounds ({right:.2f},{bottom:.2f})"
            if sh.has_text_frame:
                for p in sh.text_frame.paragraphs:
                    for r in p.runs:
                        if r.text.strip():
                            assert r.font.name == FONT, f"Slide {idx} run font {r.font.name!r} != {FONT!r}: {r.text[:20]!r}"
    print(f'PPTX validation passed: {len(prs.slides)} slides, {total_shapes} editable shapes, canvas {W:.2f}"x{H:.2f}"')


def main() -> None:
    six_data = json.loads(SIX_JSON.read_text(encoding="utf-8"))
    ev_data = json.loads(EV_JSON.read_text(encoding="utf-8"))
    cols = six_data["columns"]
    routes = {r["id"]: r for r in six_data["routes"]}
    transitions = six_data["transitions"]
    resources = ev_data["resources"]

    prs = Presentation(str(TEMPLATE))
    layout_map = {lay.name: lay for m in prs.slide_masters for lay in m.slide_layouts}

    # Clear template sample slides while retaining all 4 Huawei slide masters
    while len(prs.slides) > 0:
        rId = prs.slides._sldIdLst[0].rId
        prs.part.drop_rel(rId)
        del prs.slides._sldIdLst[0]

    # ---------- Slide 1: Cover (探索) ----------
    s1 = prs.slides.add_slide(layout_map["探索"])
    t0 = s1.placeholders[0]
    t0.text = ""
    t0.width = Inches(8.20)
    t0.height = Inches(1.50)
    style_para(t0.text_frame.paragraphs[0], "音频与语音输入编码器", 34.0, True, C_RED, space_after=6)
    style_para(t0.text_frame.add_paragraph(), "六阶段训练路线图、跨段预算与自研方案", 24.0, True, C_INK)

    sub = s1.placeholders[10]
    sub.top = Inches(2.85)
    sub.width = Inches(8.20)
    sub.height = Inches(1.60)
    sub.text = ""
    style_para(sub.text_frame.paragraphs[0], "覆盖 6 大路线家族 · 28 条公开与自研路线（港研1 / 北京·盘古→北京 / 港研2）", 14.0, False, C_INK, space_after=6)
    style_para(sub.text_frame.add_paragraph(), "统一音频时长 / 样本对 / Token 与 H200 SXM · 昇腾 910B2 算力口径", 13.0, False, C_GRAY, space_after=6)
    style_para(sub.text_frame.add_paragraph(), "全原生可编辑 PowerPoint 矢量版  |  2026 年 12 月", 12.0, False, C_GRAY)

    # ---------- Slide 2: Editable Roadmap Part 1 (3 Self-Developed + 3 Direct Benchmarks, all single-track) ----------
    part1_ids = ["gy1", "bj-pangu", "gy2", "af3", "q2", "seed"]
    draw_roadmap_slide(
        prs,
        layout_map["1_Chinese text page"],
        1,
        "六阶段训练路线图（1/3）：三条自研路线与最直接外部标杆",
        cols,
        [routes[k] for k in part1_ids],
        resources,
        "图 1a（可编辑矢量）：置顶 3 条红框自研路线（港研1 / 北京·盘古→北京 / 港研2），下方紧跟直接对标的公开路线（AF3、Qwen2/2.5、Seed-ASR）。",
    )

    # ---------- Slide 3: Editable Roadmap Part 2 (SSL, Supervised ASR, General Audio) ----------
    part2_ids = ["q30", "dash", "whisper", "fire", "omni"]
    draw_roadmap_slide(
        prs,
        layout_map["1_Chinese text page"],
        2,
        "六阶段训练路线图（2/3）：自监督、监督识别与通用音频理解主流路线",
        cols,
        [routes[k] for k in part2_ids],
        resources,
        "图 1b（可编辑矢量）：展示四站串行（Qwen-Audio-3.0）、MAE 直通（MiDashengLM）、Whisper 独立识别、FireRedASR2 双支分叉与 Qwen3-Omni 自训多任务塔。",
    )

    # ---------- Slide 4: Editable Roadmap Part 3 (Encoder-Free, Continuous VAE & Spatial Audio) ----------
    part3_ids = ["mel-general", "qvae", "vibe", "spatial-mi"]
    draw_roadmap_slide(
        prs,
        layout_map["1_Chinese text page"],
        3,
        "六阶段训练路线图（3/3）：无深塔、连续 VAE（港研2参照）与空间音频",
        cols,
        [routes[k] for k in part3_ids],
        resources,
        "图 1c（可编辑矢量）：展示无深塔直连（Mel-LLM）、可学习连续表征（Qwen-Audio-VAE）、双连续塔 AND（VibeVoice-ASR）与双耳空间 AND（MiDashengLM-Spatial）。",
    )

    # ---------- Slide 5 & 6: Stage-to-Stage Transition Budget Tables ----------
    add_transition_slides(prs, layout_map["1_Chinese text page"], transitions)

    # ---------- Slide 7: 3 Self-Developed Routes Deep Comparison ----------
    add_self_routes_slide(prs, layout_map["1_Chinese text page"])

    # ---------- Slide 8: End Page ----------
    s8 = prs.slides.add_slide(layout_map["End page"])
    # End page layout carries Huawei corporate visual & Thank you in slide layout; add subtitle note
    add_textbox(
        s8, 0.66, 2.75, 6.20, 1.40,
        [
            ("音频与语音输入编码器调研 · 六阶段训练路线图（可编辑版）", 15.0, True, C_INK, 8),
            ("离线完整 HTML 报告：audio-encoder-survey.html", 12.0, False, C_GRAY, 4),
            ("所有路线节点、连接箭头与表格均为原生矢量对象，可在 PowerPoint / WPS 中自由修改。", 12.0, False, C_GRAY, 0),
        ],
    )

    prs.save(str(OUT_PPTX))
    print(f"Saved editable PPTX: {OUT_PPTX} ({OUT_PPTX.stat().st_size:,} bytes)")
    validate_pptx(OUT_PPTX)


if __name__ == "__main__":
    main()
