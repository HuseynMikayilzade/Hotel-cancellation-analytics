"""Build the .pptx deck from reports/metrics.json + reports/figures/deck/*.png.

Layout logic only. Every visible word and every speaker note comes from ``content_az.py``;
every number comes from metrics.json through the helpers in ``hotel_analytics.formatting``.

Design: editorial / luxury-hotel stationery. Paper background, brass hairline frame,
"Nº 03" key-tag slide numbers, Palatino Linotype headlines + Segoe UI body + Consolas data.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import qrcode
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))

from hotel_analytics import config  # noqa: E402
from hotel_analytics.plotting_style import DECK_SIZES  # noqa: E402

import content_az as C  # noqa: E402

LANG = "az-Latn-AZ"
SLIDE_W, SLIDE_H = 13.333, 7.5
M_L, M_R, M_T, M_B = 0.75, 0.75, 0.62, 0.55          # margins (in)
CONTENT_W = SLIDE_W - M_L - M_R
FRAME_INSET = 0.28

PAL = {k: RGBColor.from_string(v.lstrip("#")) for k, v in config.PALETTE.items()}
SERIF, SANS, SANS_SB, MONO = config.FONT_SERIF, config.FONT_SANS, config.FONT_SANS_SEMIBOLD, config.FONT_MONO


# =========================================================================== low-level helpers
def _set_lang(run_or_para_props) -> None:
    run_or_para_props.set("lang", LANG)
    run_or_para_props.set("altLang", "en-US")


_SUFFIX_HYPHEN = re.compile(r"(?<=[\w%€»])-(?=[a-zəıöüğşç]{1,5}\b)")


def keep_suffix_together(text: str) -> str:
    """'42%-ni' must not break at the hyphen: use a non-breaking hyphen (U+2011)."""
    return _SUFFIX_HYPHEN.sub("\u2011", text)


def style_run(run, font=SANS, size=14, color="ink", bold=False, italic=False, spacing=None):
    if font != MONO:
        run.text = keep_suffix_together(run.text)
    f = run.font
    f.name = font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = PAL[color] if isinstance(color, str) else color
    rpr = run._r.get_or_add_rPr()
    _set_lang(rpr)
    if spacing is not None:
        rpr.set("spc", str(int(spacing * 100)))
    # make sure complex-script / east-asian fallbacks use the same face
    for tag in ("a:ea", "a:cs"):
        el = rpr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rpr, qn(tag))
        el.set("typeface", font)


def text_box(slide, x, y, w, h, paragraphs, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT,
             line_spacing=None, margin=0.0):
    """paragraphs: list of paragraph specs; each spec is a list of (text, style-dict) runs
    or a dict {"runs": [...], "space_after": pt, "align": ...}."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, f"margin_{side}", Inches(margin))
    tf.vertical_anchor = anchor
    for i, spec in enumerate(paragraphs):
        if isinstance(spec, dict):
            runs, opts = spec["runs"], spec
        else:
            runs, opts = spec, {}
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = opts.get("align", align)
        if opts.get("space_after") is not None:
            p.space_after = Pt(opts["space_after"])
        if opts.get("space_before") is not None:
            p.space_before = Pt(opts["space_before"])
        ls = opts.get("line_spacing", line_spacing)
        if ls:
            p.line_spacing = ls
        for text, st in runs:
            r = p.add_run()
            r.text = text
            style_run(r, **st)
        _set_lang(p._p.get_or_add_endParaRPr())
    return tb


def rect(slide, x, y, w, h, fill=None, line=None, line_w=0.75, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = PAL[fill]
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = PAL[line]
        s.line.width = Pt(line_w)
    s.shadow.inherit = False
    if s.has_text_frame:
        s.text_frame.text = ""
    return s


def _plain_connector(slide, x1, y1, x2, y2):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    style = ln._element.find(qn("p:style"))
    if style is not None:                 # the theme style adds an outer shadow
        ln._element.remove(style)
    return ln


def hline(slide, x, y, w, color="brass", width=0.75):
    ln = _plain_connector(slide, x, y, x + w, y)
    ln.line.color.rgb = PAL[color]
    ln.line.width = Pt(width)
    return ln


def vline(slide, x, y, h, color="brass", width=0.75):
    ln = _plain_connector(slide, x, y, x, y + h)
    ln.line.color.rgb = PAL[color]
    ln.line.width = Pt(width)
    return ln


def picture(slide, name, x, y):
    w, h = DECK_SIZES[name]
    return slide.shapes.add_picture(str(config.DECK_FIGURES / f"{name}.png"), Inches(x), Inches(y),
                                    Inches(w), Inches(h))


def add_fade(slide) -> None:
    """Subtle Fade transition (inserted right after clrMapOvr as the schema requires)."""
    sld = slide._element
    for old in sld.findall(qn("p:transition")):
        sld.remove(old)
    trans = etree.SubElement(sld, qn("p:transition"))
    trans.set("spd", "med")
    etree.SubElement(trans, qn("p:fade"))
    clr = sld.find(qn("p:clrMapOvr"))
    if clr is not None:
        clr.addnext(trans)


def set_notes(slide, text: str) -> None:
    tf = slide.notes_slide.notes_text_frame
    paras = [p.strip() for p in text.strip().split("\n\n")]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = " ".join(para.split())
        r.font.size = Pt(14)
        r.font.name = SANS
        _set_lang(r._r.get_or_add_rPr())


def background(slide, dark: bool) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = PAL["ink"] if dark else PAL["paper"]


# =========================================================================== design elements
def frame(slide, dark=False):
    """Brass hairline frame, like hotel stationery."""
    i = FRAME_INSET
    rect(slide, i, i, SLIDE_W - 2 * i, SLIDE_H - 2 * i, line="brass", line_w=0.75)


def key_tag(slide, x, y, w, h, fill="paper", line="brass", hole_fill=None, line_w=1.0, vertical=False):
    """Room-key tag drawn with native shapes: rounded body + punched hole."""
    body = rect(slide, x, y, w, h, fill=fill, line=line, line_w=line_w, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    body.adjustments[0] = 0.18 if not vertical else 0.12
    d = min(w, h) * (0.16 if not vertical else 0.11)
    if vertical:
        hx, hy = x + w / 2 - d / 2, y + d * 0.9
    else:
        hx, hy = x + d * 0.75, y + h / 2 - d / 2
    hole = rect(slide, hx, hy, d, d, fill=hole_fill or ("ink" if fill == "paper" else "paper"),
                line=line, line_w=line_w * 0.75, shape=MSO_SHAPE.OVAL)
    return body, hole, d


def slide_number(slide, label: str, dark=False):
    """Small key tag in the bottom-right corner holding 'Nº 03'."""
    w, h = 1.05, 0.40
    x, y = SLIDE_W - M_R - w + 0.05, SLIDE_H - M_B - h + 0.12
    fill = "ink" if dark else "paper"
    _, _, d = key_tag(slide, x, y, w, h, fill=fill, line="brass", hole_fill="ink" if dark else "paper",
                      line_w=0.75)
    text_box(slide, x + d * 1.6, y, w - d * 1.6 - 0.05, h,
             [[(label, dict(font=SERIF, size=12, color="brass"))]],
             anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)


def footer(slide, text: str, dark=False):
    text_box(slide, M_L, SLIDE_H - M_B - 0.18, 8.5, 0.3,
             [[(text, dict(font=SANS, size=9, color="stone"))]], anchor=MSO_ANCHOR.MIDDLE)


def kicker(slide, text: str, y=M_T, dark=False, x=M_L, w=8.0):
    text_box(slide, x, y, w, 0.3, [[(text.upper(), dict(font=SANS_SB, size=10.5, color="brass", spacing=2.2))]])


def headline(slide, text: str, y=M_T + 0.32, dark=False, size=30, w=CONTENT_W, h=0.85, x=M_L):
    color = "paper" if dark else "ink"
    return text_box(slide, x, y, w, h, [[(text, dict(font=SERIF, size=size, color=color))]],
                    anchor=MSO_ANCHOR.TOP, line_spacing=0.95)


def rich(text: str, base: dict, emph: dict | None = None):
    """Tiny markup: **bold-ish emphasis** switches to the ``emph`` style."""
    emph = emph or {**base, "font": SANS_SB}
    parts = text.split("**")
    return [(p, emph if i % 2 else base) for i, p in enumerate(parts) if p]


# =========================================================================== tables
NO_STYLE_TABLE = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"


def _cell_border(cell, side: str, color: str | None, width_pt: float = 0.75):
    tcPr = cell._tc.get_or_add_tcPr()
    tag = {"L": "a:lnL", "R": "a:lnR", "T": "a:lnT", "B": "a:lnB"}[side]
    for old in tcPr.findall(qn(tag)):
        tcPr.remove(old)
    ln = etree.SubElement(tcPr, qn(tag))
    if color is None:
        ln.set("w", "0")
        etree.SubElement(ln, qn("a:noFill"))
    else:
        ln.set("w", str(int(Pt(width_pt))))
        sf = etree.SubElement(ln, qn("a:solidFill"))
        clr = etree.SubElement(sf, qn("a:srgbClr"))
        clr.set("val", config.PALETTE[color].lstrip("#"))
    # schema order: lnL, lnR, lnT, lnB must precede fill elements
    fills = [el for el in tcPr if el.tag in (qn("a:solidFill"), qn("a:noFill"))]
    for el in fills:
        tcPr.remove(el)
        tcPr.append(el)


def table(slide, x, y, w, rows: list[list[str]], col_widths: list[float], row_h=0.42,
          highlight_rows=(), align_right_from=1, font_size=12, text_cols=(0,), mono_cols=()):
    """text_cols: rendered in the sans face; mono_cols: identifiers in Consolas; other columns are
    numbers (Consolas, right-aligned from ``align_right_from``)."""
    n_rows, n_cols = len(rows), len(rows[0])
    gf = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(row_h * n_rows))
    tbl = gf.table
    tblPr = gf._element.graphic.graphicData.tbl.tblPr
    tblPr.set("firstRow", "0")
    tblPr.set("bandRow", "0")
    style_id = tblPr.find(qn("a:tableStyleId"))
    if style_id is None:
        style_id = etree.SubElement(tblPr, qn("a:tableStyleId"))
    style_id.text = NO_STYLE_TABLE
    for j, cw in enumerate(col_widths):
        tbl.columns[j].width = Inches(cw)
    for i in range(n_rows):
        tbl.rows[i].height = Inches(row_h)
        for j in range(n_cols):
            cell = tbl.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            hl = i in highlight_rows
            if hl:
                cell.fill.solid()
                cell.fill.fore_color.rgb = PAL["kept"]
            else:
                cell.fill.background()
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.RIGHT if (j >= align_right_from and i > 0) or (j >= align_right_from and i == 0) else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = rows[i][j]
            if i == 0:
                style_run(r, font=SANS_SB, size=font_size - 2, color="stone", spacing=0.2)
            elif j in mono_cols:
                style_run(r, font=MONO, size=font_size - 0.5, color="paper" if hl else "ink")
            elif j in text_cols:
                style_run(r, font=SANS_SB if hl else SANS, size=font_size, color="paper" if hl else "ink")
            else:
                style_run(r, font=MONO, size=font_size, color="paper" if hl else "ink", bold=hl)
            for side in ("L", "R", "T"):
                _cell_border(cell, side, None)
            _cell_border(cell, "B", "ink" if i == 0 else "sand", 1.0 if i == 0 else 0.5)
    return gf


# =========================================================================== slide layouts
class Builder:
    def __init__(self, metrics: dict, cleaning_log: dict):
        self.m = metrics
        self.log = cleaning_log
        self.prs = Presentation()
        self.prs.slide_width = Inches(SLIDE_W)
        self.prs.slide_height = Inches(SLIDE_H)
        self.blank = self.prs.slide_layouts[6]

    def new(self, s: dict, dark=False):
        slide = self.prs.slides.add_slide(self.blank)
        background(slide, dark)
        frame(slide, dark)
        if s.get("number"):
            slide_number(slide, s["number"], dark)
        if s.get("footer"):
            footer(slide, s["footer"], dark)
        set_notes(slide, s["notes"])
        add_fade(slide)
        return slide

    # ---------------------------------------------------------------- 1. title
    def title(self, s):
        sl = self.new(s)
        # brass key tag as the signature mark, left column
        key_tag(sl, M_L + 0.05, 1.35, 1.35, 3.1, fill="ink", line="brass", line_w=1.25, vertical=True)
        text_box(sl, M_L + 0.05, 2.35, 1.35, 1.6,
                 [[(s["tag_top"], dict(font=SERIF, size=13, color="brass"))],
                  [(s["tag_number"], dict(font=SERIF, size=34, color="paper"))]],
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.TOP)
        vline(sl, M_L + 0.725, 0.28, 1.07, color="brass", width=0.75)   # the tag's string
        x = 3.0
        kicker(sl, s["kicker"], y=1.45, x=x)
        text_box(sl, x, 1.8, 9.4, 1.5, [[(s["title"], dict(font=SERIF, size=58, color="ink"))]])
        hline(sl, x, 3.42, 1.4, color="lost", width=2)
        text_box(sl, x, 3.65, 8.6, 1.0, [[(s["subtitle"], dict(font=SANS, size=18, color="ink"))]],
                 line_spacing=1.1)
        text_box(sl, x, 5.15, 6.0, 0.4, [[(s["author"], dict(font=SANS_SB, size=15, color="ink"))]])
        text_box(sl, x, 5.55, 9.0, 0.9,
                 [[(line, dict(font=SANS, size=12, color="stone"))] for line in s["placeholders"]],
                 line_spacing=1.15)

    # ---------------------------------------------------------------- 2. hook (dark)
    def hook(self, s):
        sl = self.new(s, dark=True)
        kicker(sl, s["kicker"], dark=True)
        # hero statistic inside a large key tag
        tx, ty, tw, th = M_L + 0.1, 1.35, 4.6, 5.05
        key_tag(sl, tx, ty, tw, th, fill="ink", line="brass", line_w=1.25, hole_fill="ink", vertical=True)
        text_box(sl, tx, ty + 1.15, tw, 2.0, [[(s["hero"], dict(font=SERIF, size=110, color="paper"))]],
                 align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        hline(sl, tx + tw / 2 - 0.6, ty + 3.35, 1.2, color="lost", width=2)
        text_box(sl, tx + 0.35, ty + 3.55, tw - 0.7, 1.2,
                 [[(s["hero_caption"], dict(font=SANS, size=15, color="sand"))]],
                 align=PP_ALIGN.CENTER, line_spacing=1.1)
        # right column: what it means
        x, w = 6.15, 6.35
        headline(sl, s["headline"], y=1.3, dark=True, size=30, x=x, w=w, h=1.4)
        y = 3.05
        for label, text in s["consequences"]:
            hline(sl, x, y, w, color="stone", width=0.5)
            text_box(sl, x, y + 0.12, 1.9, 0.5, [[(label, dict(font=SERIF, size=17, color="brass"))]])
            text_box(sl, x + 2.0, y + 0.14, w - 2.0, 0.6, [rich(text, dict(font=SANS, size=15, color="paper"))])
            y += 0.78
        hline(sl, x, y, w, color="stone", width=0.5)
        text_box(sl, x, y + 0.3, w, 0.9, [rich(s["statement"], dict(font=SERIF, size=17, color="paper", italic=True),
                                               dict(font=SERIF, size=17, color="lost", italic=True))],
                 line_spacing=1.1)

    # ---------------------------------------------------------------- 3. research question
    def question(self, s):
        sl = self.new(s)
        kicker(sl, s["kicker"])
        text_box(sl, M_L, 1.25, 0.6, 1.2, [[("“", dict(font=SERIF, size=96, color="brass"))]])
        text_box(sl, M_L + 0.75, 1.45, 10.6, 2.2,
                 [rich(s["question"], dict(font=SERIF, size=31, color="ink"),
                       dict(font=SERIF, size=31, color="lost"))], line_spacing=1.05)
        hline(sl, M_L, 4.05, CONTENT_W, color="brass", width=0.75)
        text_box(sl, M_L, 4.2, 4, 0.3, [[(s["facts_title"].upper(), dict(font=SANS_SB, size=10, color="stone", spacing=2))]])
        n = len(s["facts"])
        col_w = CONTENT_W / n
        for i, (big, small) in enumerate(s["facts"]):
            x = M_L + i * col_w
            if i:
                vline(sl, x - 0.12, 4.65, 1.25, color="sand", width=0.75)
            text_box(sl, x, 4.6, col_w - 0.3, 0.75, [[(big, dict(font=SERIF, size=34, color="ink"))]])
            text_box(sl, x, 5.35, col_w - 0.3, 0.7, [[(small, dict(font=SANS, size=12.5, color="ink"))]],
                     line_spacing=1.05)

    # ---------------------------------------------------------------- 4. cleaning
    def cleaning(self, s):
        sl = self.new(s)
        kicker(sl, s["kicker"])
        headline(sl, s["headline"])
        picture(sl, "missing", M_L - 0.05, 2.0)
        x, w = 6.85, SLIDE_W - M_R - 6.85
        # before -> after
        text_box(sl, x, 1.95, w, 0.3, [[(s["rows_label"].upper(), dict(font=SANS_SB, size=10, color="stone", spacing=2))]])
        text_box(sl, x, 2.2, w, 0.7, [[(s["rows_before"], dict(font=SERIF, size=30, color="stone")),
                                      ("  →  ", dict(font=SANS, size=24, color="brass")),
                                      (s["rows_after"], dict(font=SERIF, size=30, color="ink"))]])
        y = 3.0
        for label, text in s["items"]:
            hline(sl, x, y, w, color="sand", width=0.75)
            text_box(sl, x, y + 0.08, 1.45, 0.55, [[(label, dict(font=SANS_SB, size=12.5, color="brass"))]])
            text_box(sl, x + 1.5, y + 0.08, w - 1.5, 0.6, [rich(text, dict(font=SANS, size=12.5, color="ink"))],
                     line_spacing=1.0)
            y += 0.66
        # leakage callout
        cy = y + 0.12
        ch = SLIDE_H - M_B - 0.45 - cy
        rect(sl, x, cy, w, ch, fill=None, line="lost", line_w=1.5)
        rect(sl, x, cy, 0.09, ch, fill="lost")
        text_box(sl, x + 0.28, cy + 0.1, w - 0.4, 0.35,
                 [[(s["leak_title"], dict(font=SANS_SB, size=13, color="lost"))]])
        text_box(sl, x + 0.28, cy + 0.45, w - 0.45, ch - 0.5,
                 [rich(s["leak_text"], dict(font=SANS, size=12, color="ink"))], line_spacing=1.0)

    # ---------------------------------------------------------------- 5. EDA
    def eda(self, s):
        sl = self.new(s)
        kicker(sl, s["kicker"])
        headline(sl, s["headline"])
        gap = (CONTENT_W - 3 * DECK_SIZES["lead_time"][0]) / 2
        for i, (fig, insight) in enumerate(s["panels"]):
            x = M_L + i * (DECK_SIZES[fig][0] + gap)
            text_box(sl, x, 1.92, DECK_SIZES[fig][0], 0.3,
                     [[(f"0{i + 1}", dict(font=SERIF, size=13, color="brass"))]])
            text_box(sl, x, 2.2, DECK_SIZES[fig][0], 0.75,
                     [rich(insight, dict(font=SANS_SB, size=13, color="ink"),
                           dict(font=SANS_SB, size=13, color="lost"))], line_spacing=1.0)
            picture(sl, fig, x, 3.0)
        if s.get("caption"):
            text_box(sl, M_L, 6.6, CONTENT_W - 1.4, 0.4,
                     [rich(s["caption"], dict(font=SANS, size=11, color="stone"))], anchor=MSO_ANCHOR.MIDDLE)

    # ---------------------------------------------------------------- 6. model
    def model(self, s):
        sl = self.new(s)
        kicker(sl, s["kicker"])
        headline(sl, s["headline"])
        picture(sl, "roc", M_L - 0.1, 1.95)
        x, w = 7.05, SLIDE_W - M_R - 7.05
        table(sl, x, 2.15, w, s["table"], col_widths=[2.6, 0.97, 0.97, 0.99], row_h=0.58,
              highlight_rows=s["highlight_rows"], font_size=13, text_cols=(0,))
        y = 2.15 + 0.58 * len(s["table"]) + 0.3
        text_box(sl, x, y, w, SLIDE_H - M_B - 0.5 - y,
                 [dict(runs=rich(t, dict(font=SANS, size=12.5, color="ink")), space_after=9)
                  for t in s["notes_on_slide"]], line_spacing=1.0)

    # ---------------------------------------------------------------- 7. drivers + economics
    def drivers(self, s):
        sl = self.new(s)
        kicker(sl, s["kicker"])
        headline(sl, s["headline"], size=26, h=0.95)
        lw = DECK_SIZES["importance"][0]
        text_box(sl, M_L, 1.95, lw, 0.32, [[(s["left_title"], dict(font=SANS_SB, size=13, color="ink"))]])
        picture(sl, "importance", M_L - 0.05, 2.35)
        x = SLIDE_W - M_R - DECK_SIZES["capture"][0]
        vline(sl, x - 0.25, 2.0, 4.6, color="sand", width=0.75)
        text_box(sl, x, 1.95, DECK_SIZES["capture"][0], 0.32, [[(s["right_title"], dict(font=SANS_SB, size=13, color="ink"))]])
        picture(sl, "capture", x, 2.35)

    # ---------------------------------------------------------------- 8. conclusion
    def conclusion(self, s):
        sl = self.new(s)
        kicker(sl, s["kicker"])
        headline(sl, s["headline"])
        y = 2.0
        w = 7.6
        for i, text in enumerate(s["takeaways"], start=1):
            text_box(sl, M_L, y, 0.6, 0.6, [[(f"{i}", dict(font=SERIF, size=30, color="brass"))]])
            text_box(sl, M_L + 0.65, y + 0.08, w - 0.65, 0.85, [rich(text, dict(font=SANS, size=15, color="ink"))],
                     line_spacing=1.05)
            y += 0.88
        # recommendation band
        rect(sl, M_L, y + 0.1, w, 1.55, fill="ink")
        text_box(sl, M_L + 0.3, y + 0.18, w - 0.6, 0.3,
                 [[(s["reco_title"].upper(), dict(font=SANS_SB, size=10, color="brass", spacing=2))]])
        text_box(sl, M_L + 0.3, y + 0.48, w - 0.6, 1.1,
                 [rich(s["recommendation"], dict(font=SERIF, size=15.5, color="paper"))], line_spacing=1.0)
        # QR code in a key tag
        qx, qy, qw, qh = 9.45, 1.95, 3.1, 4.35
        key_tag(sl, qx, qy, qw, qh, fill="paper", line="brass", line_w=1.0, hole_fill="paper", vertical=True)
        qr_path = self._qr()
        side = 2.1
        sl.shapes.add_picture(str(qr_path), Inches(qx + (qw - side) / 2), Inches(qy + 0.75), Inches(side), Inches(side))
        text_box(sl, qx + 0.15, qy + 2.95, qw - 0.3, 0.3, [[(s["qr_title"], dict(font=SANS_SB, size=11, color="ink"))]],
                 align=PP_ALIGN.CENTER)
        text_box(sl, qx + 0.1, qy + 3.3, qw - 0.2, 0.7, [[(s["repo_display"], dict(font=MONO, size=9, color="stone"))]],
                 align=PP_ALIGN.CENTER)

    def _qr(self) -> Path:
        out = config.DECK_FIGURES / "repo_qr.png"
        qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=20, border=1)
        qr.add_data(config.REPO_URL)
        qr.make(fit=True)
        img = qr.make_image(fill_color=config.PALETTE["ink"], back_color=config.PALETTE["paper"])
        img.save(out)
        return out

    # ---------------------------------------------------------------- divider (dark)
    def divider(self, s):
        sl = self.new(s, dark=True)
        text_box(sl, M_L + 1.2, 2.7, 10, 1.2, [[(s["title"], dict(font=SERIF, size=48, color="paper"))]])
        hline(sl, M_L + 1.2, 3.95, 1.4, color="brass", width=1.5)
        text_box(sl, M_L + 1.2, 4.15, 9, 0.8, [[(s["subtitle"], dict(font=SANS, size=15, color="sand"))]])

    # ---------------------------------------------------------------- A1 full metrics
    def appendix_metrics(self, s):
        sl = self.new(s)
        kicker(sl, s["kicker"])
        headline(sl, s["headline"], size=26)
        table(sl, M_L, 1.95, 7.2, s["table"], col_widths=[1.2, 1.7, 0.86, 0.86, 0.86, 0.86, 0.86], row_h=0.44,
              highlight_rows=s["highlight_rows"], font_size=12, align_right_from=2, text_cols=(0, 1))
        text_box(sl, M_L, 1.95 + 0.44 * len(s["table"]) + 0.25, 7.2, 1.2,
                 [rich(t, dict(font=SANS, size=11.5, color="ink")) for t in s["notes_on_slide"]], line_spacing=1.0)
        cx = SLIDE_W - M_R - DECK_SIZES["confusion"][0]
        text_box(sl, cx, 1.9, DECK_SIZES["confusion"][0], 0.3,
                 [[(s["cm_title"], dict(font=SANS_SB, size=12, color="ink"))]])
        picture(sl, "confusion", cx, 2.3)

    # ---------------------------------------------------------------- A2 data dictionary
    def appendix_dictionary(self, s):
        sl = self.new(s)
        kicker(sl, s["kicker"])
        headline(sl, s["headline"], size=26)
        rows = s["rows"]
        half = (len(rows) + 1) // 2
        col_w = (CONTENT_W - 0.4) / 2
        for k, chunk in enumerate((rows[:half], rows[half:])):
            data = [s["header"]] + chunk
            table(sl, M_L + k * (col_w + 0.4), 1.9, col_w, data, col_widths=[2.6, col_w - 2.6], row_h=0.335,
                  font_size=10.5, align_right_from=99, text_cols=(1,), mono_cols=(0,))

    # ---------------------------------------------------------------- A3 cleaning decisions
    def appendix_decisions(self, s):
        sl = self.new(s)
        kicker(sl, s["kicker"])
        headline(sl, s["headline"], size=26)
        table(sl, M_L, 1.95, CONTENT_W, s["table"], col_widths=[2.5, 4.1, CONTENT_W - 6.6], row_h=0.66,
              font_size=12, align_right_from=99, text_cols=(0, 1, 2))

    # ---------------------------------------------------------------- build
    def build(self) -> Presentation:
        for s in C.build_slides(self.m, self.log):
            getattr(self, s["layout"])(s)
        cp = self.prs.core_properties
        cp.title = C.DOC_TITLE
        cp.author = C.AUTHOR
        cp.subject = C.DOC_SUBJECT
        cp.keywords = C.DOC_KEYWORDS
        cp.language = LANG
        cp.last_modified_by = C.AUTHOR
        cp.revision = 1
        return self.prs


def build(out: Path = config.DECK_PPTX) -> Path:
    metrics = json.loads(config.METRICS_JSON.read_text(encoding="utf-8"))
    clog = json.loads(config.CLEANING_LOG_JSON.read_text(encoding="utf-8"))
    prs = Builder(metrics, clog).build()
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out)
    return out


if __name__ == "__main__":
    print(build())
