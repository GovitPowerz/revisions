# Builds the PDF of the same name next to this file:
#   uv run --with reportlab --with matplotlib python exercices/physique-chimie/mouvement-champ-uniforme-serie-1.py
import atexit
import hashlib
import io
import os
import re
import shutil
import tempfile
from math import atan, cos, degrees, hypot, radians, sin, sqrt, tan

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import MathTextParser
from matplotlib.ticker import AutoMinorLocator, FuncFormatter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.fonts import addMapping
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate,
                                Paragraph, Table, TableStyle, XPreformatted)
from reportlab.platypus.flowables import HRFlowable

OUT = os.path.splitext(os.path.abspath(__file__))[0] + ".pdf"
TITLE = "Mouvement dans un champ uniforme"
LEVEL = "Terminale, spécialité physique-chimie"

NAVY_HEX, PINK_HEX, GREY_HEX, BLUE_HEX = "#1b2540", "#c2185b", "#5b6b8c", "#3b6ea5"
NAVY = colors.HexColor(NAVY_HEX)
PINK = colors.HexColor(PINK_HEX)
GREY = colors.HexColor(GREY_HEX)
BOX = colors.HexColor("#eef1f6")
LINE = colors.HexColor("#c9d1e0")

ttf = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
for name, file in [("DV", "DejaVuSans.ttf"), ("DV-B", "DejaVuSans-Bold.ttf"), ("DV-I", "DejaVuSans-Oblique.ttf"),
                   ("DV-BI", "DejaVuSans-BoldOblique.ttf"), ("DVM", "DejaVuSansMono.ttf")]:
    pdfmetrics.registerFont(TTFont(name, os.path.join(ttf, file)))
addMapping("DV", 0, 0, "DV")
addMapping("DV", 1, 0, "DV-B")
addMapping("DV", 0, 1, "DV-I")
addMapping("DV", 1, 1, "DV-BI")

plt.rcParams.update({"mathtext.fontset": "dejavusans", "mathtext.default": "regular", "font.size": 9,
                     "axes.edgecolor": GREY_HEX, "axes.labelcolor": NAVY_HEX, "xtick.color": NAVY_HEX,
                     "ytick.color": NAVY_HEX})

S = {
    "title": ParagraphStyle("title", fontName="DV-B", fontSize=24, leading=29, textColor=NAVY, spaceAfter=4),
    "sub": ParagraphStyle("sub", fontName="DV", fontSize=11.5, leading=15, textColor=GREY, spaceAfter=10),
    "intro": ParagraphStyle("intro", fontName="DV", fontSize=9.5, leading=13, textColor=NAVY, spaceAfter=14),
    "h1": ParagraphStyle("h1", fontName="DV-B", fontSize=15, leading=19, textColor=NAVY, spaceAfter=3),
    "h2": ParagraphStyle("h2", fontName="DV", fontSize=9, leading=12, textColor=PINK, spaceBefore=3, spaceAfter=10),
    "part": ParagraphStyle("part", fontName="DV-B", fontSize=10.5, leading=14, textColor=NAVY, spaceBefore=6,
                           spaceAfter=4),
    "body": ParagraphStyle("body", fontName="DV", fontSize=10, leading=14.5, textColor=NAVY, spaceAfter=6),
    "q": ParagraphStyle("q", fontName="DV", fontSize=10, leading=14.5, textColor=NAVY, leftIndent=18,
                        bulletIndent=0, bulletFontName="DV-B", spaceAfter=5),
    "qcont": ParagraphStyle("qcont", fontName="DV", fontSize=10, leading=14.5, textColor=NAVY, leftIndent=18,
                            spaceAfter=5),
    "bul": ParagraphStyle("bul", fontName="DV", fontSize=9.5, leading=13.5, textColor=NAVY, leftIndent=10,
                          bulletIndent=0, spaceAfter=2),
    "boxh": ParagraphStyle("boxh", fontName="DV-B", fontSize=9.5, leading=13, textColor=NAVY, spaceAfter=3),
    "cap": ParagraphStyle("cap", fontName="DV-I", fontSize=8.5, leading=11, textColor=GREY, alignment=TA_CENTER,
                          spaceBefore=2, spaceAfter=10),
    "cell": ParagraphStyle("cell", fontName="DV", fontSize=9, leading=11.5, textColor=NAVY, alignment=TA_CENTER),
    "code": ParagraphStyle("code", fontName="DVM", fontSize=8.8, leading=12, textColor=NAVY),
}

def bar(x):
    """Overlined letter: a combining overline would sit on the glyph, ReportLab does no mark positioning."""
    return f'<u offset="0.84*F" width="0.05*F">{x}</u>'


NBSP = [(" ?", "\u00a0?"), (" :", "\u00a0:"), (" ;", "\u00a0;"), (" !", "\u00a0!"), ("« ", "«\u00a0"),
        (" »", "\u00a0»"), (" €", "\u00a0€"), (" %", "\u00a0%")]


def fr(text):
    text = re.sub(r"(ℬ\([^;()]+|\]0) ; ([^()\[]+[)\[])", "\\1\u00a0;\u00a0\\2", text)
    # spaces inside P(...), E(...), V(...), except those inside a markup tag
    text = re.sub(r"\b[PEV]\([^()]*\)", lambda m: re.sub(r" (?![^<>]*>)", "\u00a0", m.group(0)), text)
    for a, b in NBSP:
        text = text.replace(a, b)
    return text


def keep(style, text):
    if text.rstrip().endswith(":"):
        return ParagraphStyle(style.name + "-k", parent=style, keepWithNext=1)
    return style


def P(text, style="body"):
    return Paragraph(fr(text), keep(S[style], text))


def Q(num, text):
    return Paragraph(fr(text), keep(S["q"], text), bulletText=f"{num}.")


def QC(text):
    return Paragraph(fr(text), keep(S["qcont"], text))


def png(fig, dpi=220):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", transparent=True)
    plt.close(fig)
    buf.seek(0)
    return buf


def img(buf, width=None, dpi=None):
    """Centred image scaled to `width`, or at its true size when rendered at `dpi`."""
    w, h = ImageReader(buf).getSize()
    buf.seek(0)
    width = width or w * 72 / dpi
    im = Image(buf, width=width, height=width * h / w)
    im.hAlign = "CENTER"
    return im


def F(tex, size=11):
    """Display formula rendered with matplotlib mathtext, at true point size."""
    fig = plt.figure()
    fig.text(0, 0, f"${tex}$", fontsize=size, color=NAVY_HEX)
    im = img(png(fig, dpi=300), dpi=300)
    im.spaceBefore, im.spaceAfter = 2, 6
    return im


def figure(fig, width, caption):
    return KeepTogether([img(png(fig), width), P(caption, "cap")])


def table(rows, first_col=3.2 * cm, col=1.6 * cm):
    data = [[Paragraph(str(c), S["cell"]) for c in r] for r in rows]
    t = Table(data, colWidths=[first_col] + [col] * (len(rows[0]) - 1), hAlign="CENTER")
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, LINE),
        ("BACKGROUND", (0, 0), (-1, 0), BOX),
        ("BACKGROUND", (0, 0), (0, -1), BOX),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("NOSPLIT", (0, 0), (-1, -1)),
    ]))
    t.spaceAfter = 10
    return t


def code(lines):
    numbered = "\n".join(f"{i + 1:>2}  {l}" for i, l in enumerate(lines))
    t = Table([[XPreformatted(numbered, S["code"])]], colWidths=[A4[0] - 4.4 * cm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BOX), ("LEFTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    t.spaceAfter = 10
    return t


def heading(title, subtitle):
    return [P(title, "h1"), HRFlowable(width="100%", thickness=1.3, color=PINK, spaceBefore=1, spaceAfter=0),
            P(subtitle, "h2")]


def comma(x, _=None):
    s = f"{x:g}"
    return s.replace(".", ",").replace("-", "−")


def donnees(items, width=A4[0] - 4.4 * cm):
    inner = [P("Données", "boxh")] + [Paragraph(fr(t), S["bul"], bulletText="•") for t in items]
    t = Table([[inner]], colWidths=[width])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BOX), ("LEFTPADDING", (0, 0), (-1, -1), 10),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 7),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    t.spaceBefore, t.spaceAfter = 2, 10
    return t


def side_by_side(*cells, widths=None):
    """Blocks next to each other; a figure cell is [image, caption] as bare flowables (no KeepTogether in a cell)."""
    widths = widths or [(A4[0] - 4.4 * cm) / len(cells)] * len(cells)
    t = Table([list(cells)], colWidths=widths)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    t.spaceAfter = 4
    return t


TMP = tempfile.mkdtemp()
atexit.register(shutil.rmtree, TMP, True)
PARSER = MathTextParser("path")


def M(tex, size=10):
    """Inline formula (vector arrows) as an <img> tag for a paragraph, sitting on the text baseline."""
    w, h, d, _, _ = PARSER.parse(f"${tex}$", dpi=72, prop=FontProperties(size=size))
    pad = 1.0
    fig = plt.figure(figsize=((w + 2 * pad) / 72, (h + d + 2 * pad) / 72))
    fig.text(pad / (w + 2 * pad), (d + pad) / (h + d + 2 * pad), f"${tex}$", fontsize=size, color=NAVY_HEX)
    path = os.path.join(TMP, hashlib.md5(f"{tex}{size}".encode()).hexdigest() + ".png")
    fig.savefig(path, dpi=400, transparent=True)
    plt.close(fig)
    return f'<img src="{path}" width="{w + 2 * pad:.2f}" height="{h + d + 2 * pad:.2f}" valign="{-(d + pad):.2f}"/>'


V0 = M(r"\vec{v}_0")
VG, VE, VF, VA, VP, VI = (M(rf"\vec{{{s}}}") for s in "gEFaPi")


def graph_style(ax):
    ax.grid(True, which="major", color="#c9d1e0", lw=0.6)
    ax.grid(True, which="minor", color="#e6eaf0", lw=0.4)
    ax.xaxis.set_minor_locator(AutoMinorLocator(5))
    ax.yaxis.set_minor_locator(AutoMinorLocator(5))
    ax.xaxis.set_major_formatter(FuncFormatter(comma))
    ax.yaxis.set_major_formatter(FuncFormatter(comma))
    ax.tick_params(labelsize=7.5)


def sketch(w, h, xlim, ylim):
    """Blank drawing area with equal scales, for a diagram that is not a graph."""
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def arrow(ax, a, b, color=NAVY_HEX, lw=1.2):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, shrinkA=0, shrinkB=0,
                                                    mutation_scale=9))


def span(ax, a, b, label, offset=(0, 0), **kw):
    """Double-headed dimension line with its label at the middle."""
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<->", color=GREY_HEX, lw=0.8, shrinkA=0, shrinkB=0,
                                                    mutation_scale=7))
    ax.text((a[0] + b[0]) / 2 + offset[0], (a[1] + b[1]) / 2 + offset[1], label, fontsize=8, color=GREY_HEX,
            ha="center", va="center", **kw)


def axes_xy(ax, o, lx, ly, xlabel="x", ylabel="y"):
    if lx:
        arrow(ax, o, (o[0] + lx, o[1]), GREY_HEX, 0.9)
        ax.text(o[0] + lx, o[1] - 0.04 * abs(lx), xlabel, fontsize=8, color=GREY_HEX, ha="center", va="top")
    if ly:
        arrow(ax, o, (o[0], o[1] + ly), GREY_HEX, 0.9)
        ax.text(o[0] - 0.04 * abs(ly), o[1] + ly, ylabel, fontsize=8, color=GREY_HEX, ha="right", va="center")


def angle_arc(ax, o, r, deg, label="α"):
    th = np.radians(np.linspace(0, deg, 30))
    ax.plot(o[0] + r * np.cos(th), o[1] + r * np.sin(th), color=PINK_HEX, lw=0.9)
    mid = np.radians(deg / 2)
    ax.text(o[0] + 1.45 * r * np.cos(mid), o[1] + 1.45 * r * np.sin(mid), label, fontsize=8, color=PINK_HEX,
            ha="center", va="center")


def fig_dive():
    fig, ax = sketch(2.3, 2.9, (-1.6, 3.2), (-0.9, 6.6))
    ax.fill_between([-1.6, 3.2], -0.9, 0, color="#dbe7f5", lw=0)
    ax.plot([-1.6, 3.2], [0, 0], color=BLUE_HEX, lw=1.0)
    ax.text(3.1, -0.45, "eau", fontsize=8, color=BLUE_HEX, ha="right", va="center")
    ax.plot([1.6, 1.6], [0, 5.2], color=NAVY_HEX, lw=2.2)
    ax.plot([0.25, 1.6], [5.2, 5.2], color=NAVY_HEX, lw=2.2)
    ax.plot([0], [5.2], "o", color=PINK_HEX, ms=5)
    ax.text(0.3, 5.5, "G", fontsize=8.5, color=PINK_HEX)
    axes_xy(ax, (0, 0), 0, 6.4)
    ax.plot([0], [0], "o", color=GREY_HEX, ms=3)
    ax.text(-0.28, 0.12, "O", fontsize=8, color=GREY_HEX, ha="right", va="bottom")
    span(ax, (2.45, 0), (2.45, 5.2), "h", (0.3, 0))
    arrow(ax, (-1.0, 4.6), (-1.0, 3.2), NAVY_HEX)
    ax.text(-1.22, 3.9, r"$\vec{g}$", fontsize=9, color=NAVY_HEX, ha="right", va="center")
    return fig


def fig_capacitor():
    fig, ax = sketch(3.0, 1.9, (-1.2, 5.6), (-1.5, 1.9))
    for x, name in [(0, "A"), (4, "B")]:
        ax.plot([x, x], [-1.1, 1.3], color=NAVY_HEX, lw=2.4)
        ax.text(x, 1.5, name, fontsize=9, color=NAVY_HEX, ha="center", va="bottom", fontweight="bold")
    ax.plot([4, 4], [-0.12, 0.12], color="white", lw=3.2)
    arrow(ax, (0, 0), (5.4, 0), GREY_HEX, 0.9)
    ax.text(5.4, -0.2, "x", fontsize=8, color=GREY_HEX, ha="center", va="top")
    ax.plot([0.13], [0], "o", color=PINK_HEX, ms=4.5)
    ax.text(0.3, 0.2, "Ar$^+$", fontsize=8, color=PINK_HEX, va="bottom")
    ax.text(-0.2, -0.2, "O", fontsize=8, color=GREY_HEX, ha="right", va="top")
    span(ax, (0, -1.3), (4, -1.3), "L", (0, 0.22))
    arrow(ax, (-0.9, 0.5), (-0.4, 0.5), NAVY_HEX, 0.9)
    ax.text(-1.0, 0.5, r"$\vec{i}$", fontsize=9, color=NAVY_HEX, ha="right", va="center")
    return fig


def parabola(v0, alpha, h0=0.0, g=9.81):
    a = np.radians(alpha)
    return lambda x: -g * x ** 2 / (2 * v0 ** 2 * np.cos(a) ** 2) + x * np.tan(a) + h0


def fig_rugby():
    fig, ax = sketch(4.2, 1.8, (-4, 46), (-4.0, 13.5))
    ax.plot([-4, 46], [0, 0], color=GREY_HEX, lw=0.9)
    xs = np.linspace(0, 42.2, 80)
    ax.plot(xs, parabola(21.0, 35.0)(xs), "--", color=BLUE_HEX, lw=0.9)
    ax.plot([35, 35], [0, 11], color=NAVY_HEX, lw=2.0)
    ax.plot([34.3, 35.7], [3, 3], color=NAVY_HEX, lw=2.0)
    arrow(ax, (0, 0), (7.4, 5.2), PINK_HEX)
    ax.text(6.4, 6.0, r"$\vec{v}_0$", fontsize=9, color=PINK_HEX, ha="right")
    angle_arc(ax, (0, 0), 4.2, 35)
    axes_xy(ax, (0, 0), 44.5, 12.5)
    ax.text(-0.8, -0.5, "O", fontsize=8, color=GREY_HEX, ha="right", va="top")
    span(ax, (0, -2.7), (35, -2.7), "D", (0, 1.0))
    span(ax, (32.4, 0), (32.4, 3), "H", (-1.3, 0))
    return fig


def fig_basket():
    fig, ax = sketch(3.5, 2.4, (-1.1, 6.0), (-0.75, 4.5))
    ax.plot([-1.1, 6.0], [0, 0], color=GREY_HEX, lw=0.9)
    xs = np.linspace(0, 4.2, 60)
    ax.plot(xs, parabola(7.18, 52.0, 2.10)(xs), "--", color=BLUE_HEX, lw=0.9)
    ax.plot([4.65, 4.65], [2.9, 3.95], color=NAVY_HEX, lw=2.2)
    ax.plot([3.97, 4.65], [3.05, 3.05], color=NAVY_HEX, lw=1.6)
    ax.plot([4.2], [3.05], "x", color=NAVY_HEX, ms=4)
    ax.text(4.2, 2.83, "C", fontsize=8, color=NAVY_HEX, ha="center", va="top")
    ax.plot([0], [2.10], "o", color="#d9772b", ms=6)
    ax.text(-0.22, 2.1, "G", fontsize=8, color=NAVY_HEX, ha="right", va="center")
    arrow(ax, (0, 2.10), (0.8, 3.12), PINK_HEX)
    ax.text(0.5, 3.1, r"$\vec{v}_0$", fontsize=9, color=PINK_HEX, ha="right", va="center")
    ax.plot([0, 0.75], [2.1, 2.1], color=PINK_HEX, lw=0.6)
    angle_arc(ax, (0, 2.10), 0.5, 52)
    axes_xy(ax, (0, 0), 5.8, 4.3)
    ax.text(-0.12, -0.08, "O", fontsize=8, color=GREY_HEX, ha="right", va="top")
    span(ax, (0, -0.45), (4.2, -0.45), "D", (0, 0.2))
    span(ax, (5.3, 0), (5.3, 3.05), "H", (0.22, 0))
    span(ax, (-0.62, 0), (-0.62, 2.10), "h$_0$", (-0.25, 0))
    return fig


def energies():
    """Ec, Epp and Em of the basketball from a simulated video tracking (one point every 50 ms)."""
    m, g, v0, a, h0 = 0.600, 9.81, 7.18, np.radians(52.0), 2.10
    t = np.arange(0, 0.951, 0.05)
    vy = -g * t + v0 * np.sin(a)
    y = -0.5 * g * t ** 2 + v0 * np.sin(a) * t + h0
    ec = 0.5 * m * ((v0 * np.cos(a)) ** 2 + vy ** 2)
    epp = m * g * y
    fig, ax = plt.subplots(figsize=(3.9, 2.35))
    for e, mk, col, lab, pos in [(ec, "o", PINK_HEX, "a", (0.5, 7.4)), (epp, "s", BLUE_HEX, "b", (0.5, 23.2)),
                                 (ec + epp, "^", NAVY_HEX, "c", (0.5, 29.2))]:
        ax.plot(t, e, "-", color=col, lw=0.9, marker=mk, ms=3, clip_on=False)
        ax.text(*pos, lab, fontsize=9, color=col, fontweight="bold", ha="center")
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 32)
    ax.set_xlabel("t (s)", fontsize=8)
    ax.set_ylabel("Énergie (J)", fontsize=8)
    graph_style(ax)
    return fig


def fig_inkjet():
    fig, ax = sketch(4.6, 2.05, (-1.3, 12.2), (-3.0, 2.6))
    for y, sign in [(1.6, "+"), (-1.6, "−")]:
        ax.plot([0, 4], [y, y], color=NAVY_HEX, lw=2.4)
        for x in (0.7, 2.0, 3.3):
            ax.text(x, y + (0.42 if y > 0 else -0.42), sign, fontsize=8, color=NAVY_HEX, ha="center", va="center")
    ys, yi = 0.03 * 4 ** 2, 0.03 * 4 ** 2 + 0.24 * 6.5
    ax.plot([10.5, 10.5], [-2.0, 2.5], color=NAVY_HEX, lw=2.0)
    ax.text(10.75, -1.75, "support", fontsize=8, color=NAVY_HEX, va="center")
    xs = np.linspace(0, 4, 40)
    ax.plot(xs, 0.03 * xs ** 2, color=BLUE_HEX, lw=1.1)
    ax.plot([4, 10.5], [ys, yi], color=BLUE_HEX, lw=1.1)
    ax.plot([4, 10.5], [ys, yi], "o", color=BLUE_HEX, ms=3)
    ax.text(4.1, ys - 0.12, "S", fontsize=8, color=BLUE_HEX, va="top")
    ax.text(10.25, yi + 0.12, "I", fontsize=8, color=BLUE_HEX, ha="right", va="bottom")
    ax.plot([0, 12.0], [0, 0], color=GREY_HEX, lw=0.6, ls=(0, (4, 3)))
    arrow(ax, (11.2, 0), (12.0, 0), GREY_HEX, 0.9)
    ax.text(12.0, -0.22, "x", fontsize=8, color=GREY_HEX, ha="center", va="top")
    arrow(ax, (0, 0), (0, 1.25), GREY_HEX, 0.9)
    ax.text(-0.18, 1.2, "y", fontsize=8, color=GREY_HEX, ha="right", va="center")
    ax.text(-0.18, -0.15, "O", fontsize=8, color=GREY_HEX, ha="right", va="top")
    arrow(ax, (0, 0), (1.5, 0), PINK_HEX)
    ax.text(1.0, -0.2, r"$\vec{v}_0$", fontsize=9, color=PINK_HEX, ha="center", va="top")
    span(ax, (0, -2.65), (4, -2.65), "ℓ", (0, 0.26))
    span(ax, (4, -2.65), (10.5, -2.65), "D", (0, 0.26))
    span(ax, (-0.75, -1.6), (-0.75, 1.6), "d", (-0.28, 0))
    span(ax, (11.3, 0), (11.3, yi), "Y", (0.3, 0))
    return fig


def trajectory(f, xmax, ymax, marks, size=(3.6, 2.2), xlabel="x (m)", ylabel="y (m)", obstacles=()):
    """Trajectory to scale, with labelled points and vertical obstacles (x, y0, y1)."""
    fig, ax = plt.subplots(figsize=size)
    xs = np.linspace(0, xmax, 200)
    ax.plot(xs, f(xs), color=BLUE_HEX, lw=1.2)
    for x, y0, y1 in obstacles:
        ax.plot([x, x], [y0, y1], color=NAVY_HEX, lw=2.0)
    for x, y, label, dx, dy in marks:
        ax.plot([x], [y], "o", color=PINK_HEX, ms=4, clip_on=False)
        ax.annotate(label, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=7.5, color=PINK_HEX)
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.set_xlabel(xlabel, fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    graph_style(ax)
    return fig


def inkjet_path(x):
    """Ordinate in mm for an abscissa in cm: parabola between the plates, straight line after S."""
    return np.where(x <= 1.5, 0.375 * x ** 2, np.where(x <= 4.5, 0.84375 + 1.125 * (x - 1.5), np.nan))


MS = "m·s<super>−1</super>"
MS2 = "m·s<super>−2</super>"
VM = "V·m<super>−1</super>"
SQ = "<super>2</super>"


def content():
    # ---------------------------------------------------------------- numbers
    g = 9.81
    te = sqrt(2 * 27.0 / g)                                     # exercise 1
    assert round(te, 2) == 2.35 and round(g * te, 1) == 23.0 and round(g * te * 3.6, 1) == 82.9
    assert round(g * te, 2) == 23.02 and round(23.02 * 3.6, 1) == 82.9
    assert round(70.0 * g) == 687 and round(2 * g * 27.0, 1) == 529.7
    assert round(sqrt(4.0 + 2 * g * 27.0), 1) == 23.1 and round(sqrt(4.0 + 2 * g * 27.0) * 3.6, 1) == 83.2

    mi, e, U, L = 6.63e-26, 1.60e-19, 500.0, 4.00e-2            # exercise 2
    E2, a2 = U / L, e * U / (L * mi)
    tb = sqrt(2 * L / a2)
    assert E2 == 1.25e4 and round(e * E2 * 1e15, 2) == 2.00 and round(mi * g * 1e25, 2) == 6.50
    assert round(e * E2 / (mi * g) / 1e9, 1) == 3.1 and round(a2 / 1e10, 2) == 3.02
    assert round(tb * 1e6, 2) == 1.63 and round(a2 * tb / 1e4, 2) == 4.91
    assert round(sqrt(2 * e * U / mi) / 1e4, 2) == 4.91 and round(sqrt(2 * 4 * e * U / mi) / 1e4, 2) == 9.83
    assert round(sqrt(2 * 2.00e-2 / (2 * a2)) * 1e6, 3) == 0.814

    v0, al, D, H = 21.0, radians(35.0), 35.0, 3.00              # exercise 3
    k3 = g / (2 * v0 ** 2 * cos(al) ** 2)
    yD = -k3 * D ** 2 + D * tan(al)
    assert round(v0 * cos(al), 1) == 17.2 and round(v0 * sin(al), 1) == 12.0
    assert round(k3, 5) == 0.01658 and round(tan(al), 4) == 0.7002 and round(yD, 2) == 4.20
    assert round(k3 * D ** 2, 2) == 20.31 and round(D * tan(al), 2) == 24.51
    assert round(D / (v0 * cos(al)), 2) == 2.03 and round(v0 * sin(al) / g, 2) == 1.23
    assert round((v0 * sin(al)) ** 2 / (2 * g), 2) == 7.39 and round(v0 * cos(al) * v0 * sin(al) / g, 1) == 21.1
    assert round(2 * g * 4.20, 1) == 82.4 and round(sqrt(v0 ** 2 - 2 * g * yD), 1) == 18.9
    assert round(sqrt(g * D ** 2 / (2 * cos(al) ** 2 * (D * tan(al) - H))), 1) == 20.4
    assert round(2 * cos(al) ** 2 * (D * tan(al) - H), 2) == 28.86 and round(g * D ** 2) == 12017

    h0, D4, H4, a4, m4 = 2.10, 4.20, 3.05, radians(52.0), 0.600   # exercise 4
    v4sq = g * D4 ** 2 / (2 * cos(a4) ** 2 * (D4 * tan(a4) + h0 - H4))
    v4 = 7.18
    assert round(v4sq, 1) == 51.6 and round(sqrt(v4sq), 2) == v4
    assert round(g * D4 ** 2, 1) == 173.0 and round(2 * cos(a4) ** 2 * (D4 * tan(a4) + h0 - H4), 3) == 3.355
    assert round(D4 * tan(a4), 2) == 5.38
    assert round(v4 * cos(a4), 2) == 4.42 and round(v4 * sin(a4), 2) == 5.66
    assert round(v4 * sin(a4) / g, 3) == 0.577 and round(v4 * cos(a4) * v4 * sin(a4) / g, 2) == 2.55
    assert round(h0 + (v4 * sin(a4)) ** 2 / (2 * g), 2) == 3.73
    assert round(sqrt(v4 ** 2 - 2 * g * (H4 - h0)), 2) == 5.74 and round(2 * g * (H4 - h0), 1) == 18.6
    assert round(0.5 * m4 * v4 ** 2, 1) == 15.5 and round(m4 * g * h0, 1) == 12.4
    assert round(0.5 * m4 * v4 ** 2 + m4 * g * h0, 1) == 27.8
    assert round(0.5 * m4 * v4 ** 2, 2) == 15.47 and round(m4 * g * h0, 2) == 12.36 and round(15.47 + 12.36, 1) == 27.8
    assert round(22.0 / (m4 * g), 2) == 3.74 and round(sqrt(2 * 5.9 / m4), 1) == 4.4
    assert round(m4 * g * 3.73, 1) == 22.0 and round(0.5 * m4 * (v4 * cos(a4)) ** 2, 1) == 5.9

    m5, q5, U5, d5, l5, D5, v5 = 1.1e-10, 4.4e-13, 3.0e3, 4.0e-3, 1.5e-2, 3.0e-2, 20.0   # exercise 5
    E5 = U5 / d5
    a5 = q5 * E5 / m5
    ts = l5 / v5
    ys, vsy = 0.5 * a5 * ts ** 2, a5 * ts
    Y5 = ys + D5 * vsy / v5
    assert E5 == 7.5e5 and round(q5 * E5 * 1e7, 1) == 3.3 and round(m5 * g * 1e9, 1) == 1.1
    assert round(q5 * E5 / (m5 * g), -1) == 310 and round(a5) == 3000 and round(ts * 1e4, 1) == 7.5
    assert round(ys * 1e3, 2) == 0.84 and round(vsy, 2) == 2.25 and round(hypot(v5, vsy), 1) == 20.1
    assert round(degrees(atan(vsy / v5)), 1) == 6.4 and round(vsy / v5, 4) == 0.1125
    assert round(q5 * U5 / (2 * m5 * d5 * v5 ** 2), 2) == 3.75
    assert round(q5 * E5 * ys * 1e10, 1) == 2.8 and round(2 * q5 * E5 * ys / m5, 1) == 5.1
    assert round(sqrt(v5 ** 2 + 2 * q5 * E5 * ys / m5), 1) == 20.1
    assert round(D5 * vsy / v5 * 1e3, 1) == 3.4 and round(Y5 * 1e3, 1) == 4.2
    assert round(q5 * 2.0e-3 / Y5 * 1e13, 1) == 2.1

    # ---------------------------------------------------------------- statements

    EX = []

    EX.append(heading("Exercice 1. Le plongeon de haut vol",
                      "Chute libre verticale, équations horaires et conservation de l'énergie mécanique") + [
        side_by_side(
            [P("En plongeon de haut vol, les athlètes s'élancent d'une plateforme située à une hauteur h = 27,0 m "
               "au-dessus de l'eau."),
             P("On étudie le mouvement du centre de masse G d'un plongeur de masse m = 70,0 kg, dans le référentiel "
               "terrestre supposé galiléen. À l'instant t = 0, le plongeur se laisse tomber sans vitesse initiale ; G "
               "est alors à la hauteur h. On néglige toute action de l'air."),
             P("La position de G est repérée sur un axe vertical (Oy) orienté vers le haut, dont l'origine O est à la "
               "surface de l'eau (figure 1)."),
             donnees([f"Champ de pesanteur : g = 9,81 {MS2}."], 10.4 * cm)],
            [img(png(fig_dive()), 4.6 * cm), P("Figure 1. Le repère choisi.", "cap")],
            widths=[11.2 * cm, 5.4 * cm]),
        Q(1, "Faire le bilan des forces qui s'exercent sur le plongeur pendant sa chute. Comment qualifie-t-on un tel "
             "mouvement ?"),
        Q(2, "En appliquant la deuxième loi de Newton, montrer que la coordonnée verticale de l'accélération de G "
             "vaut a<sub>y</sub> = −g."),
        Q(3, "Établir les équations horaires v<sub>y</sub>(t) et y(t), en précisant les conditions initiales "
             "utilisées."),
        Q(4, "Calculer la date t<sub>e</sub> de l'entrée dans l'eau."),
        Q(5, f"Calculer la valeur v<sub>e</sub> de la vitesse à l'entrée dans l'eau, en {MS} puis en "
             "km·h<super>−1</super>."),
        Q(6, "Retrouver la valeur de v<sub>e</sub> à l'aide de la conservation de l'énergie mécanique. Cette vitesse "
             "dépend-elle de la masse du plongeur ?"),
        Q(7, "De quelle hauteur faudrait-il se laisser tomber pour entrer dans l'eau avec une vitesse deux fois plus "
             "faible ?"),
        Q(8, "En réalité, le plongeur prend une impulsion : G quitte la plateforme avec une vitesse verticale, "
             f"dirigée vers le haut, de valeur v<sub>0</sub> = 2,0 {MS}. Calculer la nouvelle valeur de la vitesse à "
             "l'entrée dans l'eau. Commenter."),
    ])

    EX.append(heading("Exercice 2. Un canon à ions argon",
                      "Condensateur plan, mouvement rectiligne d'un ion, théorème de l'énergie cinétique et "
                      "accélérateur linéaire") + [
        P("Pour graver les circuits d'une puce électronique, on bombarde une plaque de silicium avec des ions argon "
          "Ar<super>+</super>. Dans le canon à ions, les ions sont accélérés entre deux grilles planes et parallèles "
          "A et B, que l'on modélise par les armatures d'un condensateur plan (figure 2). Les armatures sont "
          "distantes de L = 4,00 cm et soumises à une tension U = 500 V."),
        P("À l'instant t = 0, un ion Ar<super>+</super> se trouve en O, au niveau de l'armature A, sans vitesse "
          f"initiale. L'axe (Ox), de vecteur unitaire {VI}, est perpendiculaire aux armatures et orienté de A vers B. "
          "On étudie l'ion dans le référentiel du laboratoire, supposé galiléen."),
        side_by_side([img(png(fig_capacitor()), 6.2 * cm), P("Figure 2. Modélisation du canon à ions.", "cap")],
                     [donnees(["Masse d'un ion Ar<super>+</super> : m = 6,63 × 10<super>−26</super> kg.",
                               "Charge élémentaire : e = 1,60 × 10<super>−19</super> C.",
                               "Valeur du champ électrique dans un condensateur plan : E = U / L.",
                               "Champ de pesanteur : g = 9,81 N·kg<super>−1</super>.",
                               "1 eV = 1,60 × 10<super>−19</super> J."], 9.4 * cm)],
                     widths=[7.2 * cm, 9.4 * cm]),
        P("Partie A. Un seul étage accélérateur", "part"),
        Q(1, "Quelle armature doit être chargée positivement pour que l'ion soit accéléré de A vers B ? Justifier, "
             "puis donner la direction, le sens et la valeur E du champ électrique entre les armatures."),
        Q(2, "Calculer la valeur F de la force électrique subie par l'ion, puis celle de son poids. Conclure."),
        Q(3, "En appliquant la deuxième loi de Newton, exprimer la coordonnée a<sub>x</sub> de l'accélération de "
             "l'ion en fonction de e, U, m et L, puis la calculer. Qualifier le mouvement de l'ion."),
        Q(4, "Établir les équations horaires v<sub>x</sub>(t) et x(t)."),
        Q(5, "Calculer la date t<sub>B</sub> à laquelle l'ion atteint l'armature B, puis la valeur v<sub>B</sub> de "
             "sa vitesse à cet instant."),
        Q(6, "Retrouver v<sub>B</sub> à l'aide du théorème de l'énergie cinétique. Exprimer l'énergie cinétique de "
             "l'ion en B en électronvolts."),
        Q(7, "On rapproche les armatures à la distance L' = 2,00 cm, sans changer la tension. Comment sont modifiées "
             "la valeur du champ, la durée du trajet et la vitesse v<sub>B</sub> ?"),
        P("Partie B. Un accélérateur linéaire", "part"),
        P("Pour obtenir des ions plus rapides sans augmenter la tension, on place quatre étages à la suite, chacun "
          "soumis à la même tension U. Deux étages voisins ont une armature en commun : l'armature B du premier "
          "étage est l'armature d'entrée du deuxième, et l'ion la traverse par un trou."),
        Q(8, "Expliquer pourquoi il faut inverser la polarité des armatures chaque fois que l'ion change d'étage."),
        Q(9, "Quelle est l'énergie cinétique de l'ion, en électronvolts, à la sortie du quatrième étage ? En déduire "
             "la valeur de sa vitesse."),
    ])

    EX.append(heading("Exercice 3. La pénalité au rugby",
                      "Mouvement plan dans le champ de pesanteur, équations horaires, équation de la trajectoire et "
                      "énergie") + [
        P("Un joueur de rugby tente une pénalité : il frappe le ballon posé au sol, face aux poteaux, à une distance "
          "D = 35,0 m de la ligne de but. La pénalité est réussie si le ballon passe entre les poteaux, au-dessus de "
          "la barre transversale, située à une hauteur H = 3,00 m."),
        P("On étudie le mouvement du centre de masse G du ballon dans le référentiel terrestre supposé galiléen, en "
          f"négligeant toute action de l'air. À l'instant t = 0, G est en O et sa vitesse {V0}, de valeur "
          f"v<sub>0</sub> = 21,0 {MS}, fait un angle α = 35,0° avec l'horizontale. Le plan (Oxy) est vertical et "
          f"contient {V0} (figure 3)."),
        figure(fig_rugby(), 10.5 * cm, "Figure 3. La situation, sans souci d'échelle."),
        donnees([f"Champ de pesanteur : g = 9,81 {MS2}."]),
        Q(1, f"Exprimer les coordonnées v<sub>0x</sub> et v<sub>0y</sub> du vecteur {V0}, puis les calculer."),
        Q(2, "En appliquant la deuxième loi de Newton, déterminer les coordonnées du vecteur accélération de G."),
        Q(3, "Établir les équations horaires de la vitesse, puis celles de la position."),
        Q(4, "Montrer que l'équation de la trajectoire de G s'écrit :"),
        F(r"y = -\dfrac{g}{2\,v_0^{\,2}\,\cos^2\alpha}\;x^2 + x\,\tan\alpha"),
        Q(5, "Calculer l'altitude de G quand le ballon arrive au niveau des poteaux. La pénalité est-elle réussie ?"),
        Q(6, "À quelle date le ballon passe-t-il au niveau des poteaux ? Est-il alors en train de monter ou de "
             "descendre ? Justifier."),
        Q(7, "Calculer l'altitude maximale atteinte par G."),
        Q(8, "À l'aide de la conservation de l'énergie mécanique, calculer la valeur de la vitesse du ballon quand il "
             "passe au niveau des poteaux."),
        Q(9, "Le joueur garde le même angle de tir. Quelle valeur minimale de v<sub>0</sub> permet de réussir la "
             "pénalité ?"),
    ])

    EX.append(heading("Exercice 4. Le lancer franc au basket",
                      "Tir depuis une hauteur, recherche d'une vitesse initiale et étude énergétique d'un pointage "
                      "vidéo") + [
        P("Au basket, un lancer franc se tire à une distance horizontale D = 4,20 m du centre C du cercle du panier, "
          "situé à une hauteur H = 3,05 m. Une joueuse lâche le ballon, de masse m = 600 g, quand son centre de "
          f"masse G est à la hauteur h<sub>0</sub> = 2,10 m. La vitesse initiale {V0} fait un angle α = 52,0° avec "
          "l'horizontale."),
        P("On étudie le mouvement de G dans le référentiel terrestre supposé galiléen, en négligeant l'action de "
          "l'air. L'origine O du repère est au sol, à la verticale de la position initiale de G (figure 4). On admet "
          "les équations horaires de la vitesse : v<sub>x</sub>(t) = v<sub>0</sub>·cos α et "
          "v<sub>y</sub>(t) = −g·t + v<sub>0</sub>·sin α."),
        side_by_side([img(png(fig_basket()), 7.8 * cm), P("Figure 4. Le lancer franc, sans souci d'échelle.", "cap")],
                     [donnees([f"Champ de pesanteur : g = 9,81 {MS2}.",
                               "L'énergie potentielle de pesanteur est choisie nulle au niveau du sol.",
                               "En Python, np.gradient(x, t) calcule les valeurs de la dérivée de x par rapport à "
                               "t."], 8.0 * cm)],
                     widths=[8.4 * cm, 8.2 * cm]),
        P("Partie A. La trajectoire du ballon", "part"),
        Q(1, "Établir les équations horaires x(t) et y(t) de la position de G, en précisant les conditions "
             "initiales."),
        Q(2, "En déduire l'équation de la trajectoire de G."),
        Q(3, "Le lancer est réussi si G passe par le point C. Montrer que v<sub>0</sub> vérifie alors la relation "
             "ci-dessous, puis calculer v<sub>0</sub>."),
        F(r"v_0^{\,2} = \dfrac{g\,D^2}{2\,\cos^2\alpha\,\left(D\,\tan\alpha + h_0 - H\right)}"),
        Q(4, "Calculer les coordonnées du sommet S de la trajectoire. Le ballon arrive-t-il sur le cercle par le "
             "dessus ?"),
        Q(5, "À l'aide de la conservation de l'énergie mécanique, calculer la valeur v<sub>C</sub> de la vitesse du "
             "ballon en C."),
        PageBreak(),
        P("Partie B. Étude énergétique d'un pointage vidéo", "part"),
        P("On filme le lancer et on pointe la position de G toutes les 50 ms. Le programme ci-dessous calcule les "
          "énergies du ballon à partir de ce pointage ; il trace le graphique de la figure 5."),
        code(["import numpy as np",
              "import matplotlib.pyplot as plt",
              "m, g = 0.600, 9.81                          # en kg et en N/kg",
              't, x, y = np.loadtxt("pointage.txt", unpack=True)',
              "vx = np.gradient(x, t)",
              "vy = np.gradient(y, t)",
              "Ec = ...",
              "Epp = ...",
              "Em = ...",
              'plt.plot(t, Ec, "o-", t, Epp, "s-", t, Em, "^-")',
              "plt.show()"]),
        figure(energies(), 8.4 * cm, "Figure 5. Énergies du ballon calculées à partir du pointage."),
        Q(6, "Compléter les lignes 7, 8 et 9 du programme."),
        Q(7, "Attribuer à chaque courbe a, b et c l'énergie qu'elle représente. L'hypothèse « action de l'air "
             "négligeable » est-elle validée ?"),
        Q(8, "À l'aide de la figure 5, retrouver l'altitude maximale de G et la valeur de sa vitesse au sommet de la "
             "trajectoire."),
    ])

    EX.append(heading("Exercice 5. L'imprimante à jet d'encre continu",
                      "Déviation d'une gouttelette chargée par un champ électrique uniforme, trajectoire et énergie") + [
        P("Les imprimantes à jet d'encre continu marquent les dates sur les emballages. Elles projettent des "
          "gouttelettes d'encre chargées, que deux plaques de déviation orientent vers le support à imprimer."),
        P("Une gouttelette de masse m = 1,1 × 10<super>−10</super> kg et de charge "
          "q = −4,4 × 10<super>−13</super> C pénètre en O, à égale distance des deux plaques, avec une vitesse "
          f"{V0} parallèle aux plaques, de valeur v<sub>0</sub> = 20,0 {MS} (figure 6). Les plaques, de longueur "
          "ℓ = 1,5 cm et distantes de d = 4,0 mm, sont soumises à une tension U = 3,0 kV ; la plaque supérieure est "
          "chargée positivement. Le champ électrique est uniforme entre les plaques et nul à l'extérieur. Le support "
          "est à la distance D = 3,0 cm de la sortie des plaques."),
        P("On étudie la gouttelette dans le référentiel terrestre supposé galiléen. L'instant t = 0 est celui de son "
          "passage en O."),
        side_by_side([img(png(fig_inkjet()), 10.2 * cm),
                      P("Figure 6. Déviation d'une gouttelette, sans souci d'échelle.", "cap")],
                     [donnees(["E = U / d entre les plaques.", "g = 9,81 N·kg<super>−1</super>."], 5.8 * cm)],
                     widths=[10.6 * cm, 6.0 * cm]),
        Q(1, "Donner la direction, le sens et la valeur du champ électrique entre les plaques. En déduire la "
             "direction et le sens de la force électrique subie par la gouttelette."),
        Q(2, "Montrer que le poids de la gouttelette est négligeable devant la force électrique."),
        Q(3, "En appliquant la deuxième loi de Newton, exprimer les coordonnées a<sub>x</sub> et a<sub>y</sub> de "
             "l'accélération de la gouttelette entre les plaques, en fonction de |q|, U, m et d. Calculer "
             "a<sub>y</sub>."),
        Q(4, "Établir les équations horaires de la vitesse et de la position de la gouttelette entre les plaques."),
        Q(5, "En déduire l'équation de la trajectoire entre les plaques. Quelle est sa nature ?"),
        Q(6, "Calculer les coordonnées du point S où la gouttelette sort des plaques. Touche-t-elle la plaque "
             "supérieure ?"),
        Q(7, "Déterminer les coordonnées du vecteur vitesse en S, puis sa valeur v<sub>S</sub> et l'angle θ qu'il "
             "fait avec l'axe (Ox)."),
        Q(8, "Retrouver la valeur de v<sub>S</sub> en appliquant le théorème de l'énergie cinétique entre O et S."),
        Q(9, "Quelle est la nature du mouvement de la gouttelette après le point S ? En déduire l'ordonnée Y du "
             "point d'impact I sur le support."),
        Q(10, "Montrer que Y est proportionnelle à |q|. Quelle charge faut-il donner à une gouttelette pour qu'elle "
              "atteigne le support en Y' = 2,0 mm ? Où arrive une gouttelette non chargée ?"),
    ])

    # ---------------------------------------------------------------- corrections

    CO = []

    CO.append(heading("Corrigé de l'exercice 1",
                      "Chute libre verticale, équations horaires et conservation de l'énergie mécanique") + [
        Q(1, f"L'action de l'air étant négligée, le plongeur n'est soumis qu'à son poids {VP}, vertical, dirigé vers "
             "le bas, de valeur m·g = 70,0 × 9,81 = 687 N. Un système soumis à son seul poids est en chute libre."),
        Q(2, f"Deuxième loi de Newton dans le référentiel terrestre galiléen : m·{VA} = {VP} = m·{VG}, donc "
             f"{VA} = {VG}. Le vecteur {VG} est vertical vers le bas et l'axe (Oy) est orienté vers le haut : "
             "a<sub>y</sub> = −g. Écrire a<sub>y</sub> = +g revient à oublier le sens de l'axe."),
        Q(3, "a<sub>y</sub> = dv<sub>y</sub>/dt = −g, donc v<sub>y</sub>(t) = −g·t + C<sub>1</sub>. Le plongeur part "
             "sans vitesse : v<sub>y</sub>(0) = C<sub>1</sub> = 0, d'où v<sub>y</sub>(t) = −g·t."),
        QC(f"v<sub>y</sub> = dy/dt = −g·t, donc y(t) = −½·g·t{SQ} + C<sub>2</sub>. À t = 0, G est à la hauteur h : "
           f"y(0) = C<sub>2</sub> = h, d'où y(t) = −½·g·t{SQ} + h."),
        QC("L'erreur classique est de prendre C<sub>2</sub> = 0 : ce serait vrai si l'origine était à la position de "
           "départ, or elle est ici à la surface de l'eau."),
        Q(4, f"À l'entrée dans l'eau, y(t<sub>e</sub>) = 0, soit ½·g·t<sub>e</sub>{SQ} = h :"),
        F(r"t_e = \sqrt{\dfrac{2\,h}{g}} = \sqrt{\dfrac{2 \times 27{,}0}{9{,}81}} = 2{,}35\ \mathrm{s}"),
        Q(5, f"v<sub>y</sub>(t<sub>e</sub>) = −g·t<sub>e</sub> = −9,81 × 2,346 = −23,0 {MS}, en gardant la valeur non "
             "arrondie de t<sub>e</sub>. Le signe moins indique "
             f"que le plongeur descend ; la valeur de la vitesse est v<sub>e</sub> = 23,0 {MS}, soit "
             "23,02 × 3,6 = 82,9 km·h<super>−1</super>."),
        Q(6, "Le poids, seule force exercée, est une force conservative : l'énergie mécanique se conserve. Avec "
             "l'énergie potentielle nulle au niveau de l'eau : au départ, E<sub>m</sub> = m·g·h (vitesse nulle) ; à "
             f"l'entrée dans l'eau, E<sub>m</sub> = ½·m·v<sub>e</sub>{SQ} (altitude nulle). Donc v<sub>e</sub> = "
             f"√(2·g·h) = √(2 × 9,81 × 27,0) = 23,0 {MS}. La masse se simplifie : la vitesse d'entrée dans l'eau "
             "ne dépend pas de la masse du plongeur."),
        Q(7, "v<sub>e</sub> est proportionnelle à la racine carrée de h : pour diviser la vitesse par 2, il faut "
             "diviser la hauteur par 4, soit h' = 27,0 / 4 = 6,75 m. Diviser la hauteur par 2 ne diviserait la "
             "vitesse que par √2."),
        Q(8, f"La conservation de l'énergie mécanique s'écrit maintenant ½·m·v<sub>0</sub>{SQ} + m·g·h = "
             f"½·m·v{SQ}, donc v = √(v<sub>0</sub>{SQ} + 2·g·h) = √(2,0{SQ} + 529,7) = 23,1 {MS}."),
        QC("Soit 83,2 km·h<super>−1</super> : l'impulsion n'augmente la vitesse d'entrée que de 0,4 %, car "
           f"v<sub>0</sub>{SQ} est très petit devant 2·g·h. Le résultat serait le même avec une vitesse initiale "
           "dirigée vers le bas : l'énergie cinétique ne dépend que de la valeur de la vitesse, pas de sa direction."),
    ])

    CO.append(heading("Corrigé de l'exercice 2",
                      "Condensateur plan, mouvement rectiligne d'un ion, théorème de l'énergie cinétique et "
                      "accélérateur linéaire") + [
        Q(1, f"L'ion Ar<super>+</super> porte une charge positive q = e : la force électrique {VF} = e·{VE} a le "
             f"sens du champ. Pour que l'ion aille de A vers B, {VE} doit être orienté de A vers B. Or le champ est "
             "orienté de l'armature positive vers l'armature négative : c'est A qui doit être chargée positivement."),
        QC(f"Le champ {VE} est perpendiculaire aux armatures, orienté de A vers B, de valeur E = U / L = "
           f"500 / (4,00 × 10<super>−2</super>) = 1,25 × 10<super>4</super> {VM}. Laisser L en centimètres donne une "
           "valeur 100 fois trop petite."),
        Q(2, "F = e·E = 1,60 × 10<super>−19</super> × 1,25 × 10<super>4</super> = 2,00 × 10<super>−15</super> N. "
             "Poids : P = m·g = 6,63 × 10<super>−26</super> × 9,81 = 6,50 × 10<super>−25</super> N."),
        QC("F / P ≈ 3 × 10<super>9</super> : le poids est environ trois milliards de fois plus faible que la force "
           "électrique. On le néglige dans la suite."),
        Q(3, f"L'ion n'est soumis qu'à la force électrique : m·{VA} = e·{VE}, donc {VA} = (e / m)·{VE}. En "
             "projection sur (Ox) :"),
        F(r"a_x = \dfrac{e\,U}{m\,L} = \dfrac{1{,}60 \times 10^{-19} \times 500}{6{,}63 \times 10^{-26} \times "
          r"4{,}00 \times 10^{-2}} = 3{,}02 \times 10^{10}\ \mathrm{m \cdot s^{-2}}"),
        QC("L'accélération est constante et l'ion part sans vitesse : son mouvement est rectiligne, dans la "
           "direction du champ, et uniformément accéléré."),
        Q(4, "dv<sub>x</sub>/dt = a<sub>x</sub>, donc v<sub>x</sub>(t) = a<sub>x</sub>·t + C<sub>1</sub>, avec "
             "v<sub>x</sub>(0) = C<sub>1</sub> = 0. Puis dx/dt = a<sub>x</sub>·t, donc "
             f"x(t) = ½·a<sub>x</sub>·t{SQ} + C<sub>2</sub>, avec x(0) = C<sub>2</sub> = 0. Finalement :"),
        F(r"v_x(t) = \dfrac{e\,U}{m\,L}\;t \qquad\quad x(t) = \dfrac{e\,U}{2\,m\,L}\;t^2"),
        Q(5, f"En B, x(t<sub>B</sub>) = L, soit ½·a<sub>x</sub>·t<sub>B</sub>{SQ} = L :"),
        F(r"t_B = \sqrt{\dfrac{2\,L}{a_x}} = \sqrt{\dfrac{2 \times 4{,}00 \times 10^{-2}}{3{,}02 \times 10^{10}}} = "
          r"1{,}63 \times 10^{-6}\ \mathrm{s}"),
        QC("v<sub>B</sub> = a<sub>x</sub>·t<sub>B</sub> = 3,017 × 10<super>10</super> × 1,628 × 10<super>−6</super> = "
           f"4,91 × 10<super>4</super> {MS}, soit environ 49 km·s<super>−1</super>. On garde les valeurs non "
           "arrondies dans le calcul : avec 3,02 et 1,63, on trouverait 4,92."),
        Q(6, "Théorème de l'énergie cinétique entre A et B : E<sub>c</sub>(B) − E<sub>c</sub>(A) = e·U, avec "
             f"E<sub>c</sub>(A) = 0. Donc ½·m·v<sub>B</sub>{SQ} = e·U et :"),
        F(r"v_B = \sqrt{\dfrac{2\,e\,U}{m}} = \sqrt{\dfrac{2 \times 1{,}60 \times 10^{-19} \times 500}"
          r"{6{,}63 \times 10^{-26}}} = 4{,}91 \times 10^{4}\ \mathrm{m \cdot s^{-1}}"),
        QC("E<sub>c</sub>(B) = e·U = 8,00 × 10<super>−17</super> J, soit 500 eV : une particule de charge e accélérée "
           "par une tension de 500 V gagne 500 eV."),
        Q(7, f"E' = U / L' = 2,50 × 10<super>4</super> {VM} : le champ double, donc l'accélération aussi. La durée "
             "du trajet t'<sub>B</sub> = √(2·L' / a'<sub>x</sub>) est divisée par 2 : 0,814 µs. La vitesse "
             "v<sub>B</sub> = √(2·e·U / m) ne dépend pas de L : elle ne change pas. L'ion est accéléré deux fois "
             "plus fort, mais sur une distance deux fois plus courte."),
        Q(8, "Deux étages voisins ont une armature en commun : B, négative pour le premier étage, est l'armature "
             "de départ du deuxième. Sans inversion, le champ du deuxième étage serait orienté vers B et freinerait "
             "l'ion. En inversant la polarité pendant que l'ion change d'étage, le champ est toujours orienté dans "
             "le sens du mouvement."),
        Q(9, "L'ion gagne e·U = 500 eV à chaque étage : après quatre étages, E<sub>c</sub> = 4 × 500 = 2000 eV = "
             "2,00 keV, soit 3,20 × 10<super>−16</super> J. L'énergie cinétique est multipliée par 4, donc la "
             f"vitesse par 2 : v = 2·v<sub>B</sub> = 9,8 × 10<super>4</super> {MS}. Multiplier la vitesse par 4 "
             "serait confondre vitesse et énergie cinétique."),
    ])

    CO.append(heading("Corrigé de l'exercice 3",
                      "Mouvement plan dans le champ de pesanteur, équations horaires, équation de la trajectoire et "
                      "énergie") + [
        Q(1, f"v<sub>0x</sub> = v<sub>0</sub>·cos α = 21,0 × cos 35,0° = 17,2 {MS} et v<sub>0y</sub> = "
             f"v<sub>0</sub>·sin α = 21,0 × sin 35,0° = 12,0 {MS}. L'angle est mesuré par rapport à l'horizontale : "
             "le cosinus va avec l'axe (Ox)."),
        Q(2, f"Le ballon n'est soumis qu'à son poids : m·{VA} = m·{VG}, donc {VA} = {VG}. Dans le repère choisi : "
             "a<sub>x</sub> = 0 et a<sub>y</sub> = −g."),
        Q(3, "Par recherche de primitives, avec les conditions initiales v<sub>x</sub>(0) = v<sub>0</sub>·cos α et "
             "v<sub>y</sub>(0) = v<sub>0</sub>·sin α :"),
        QC("v<sub>x</sub>(t) = v<sub>0</sub>·cos α et v<sub>y</sub>(t) = −g·t + v<sub>0</sub>·sin α."),
        QC("Nouvelle recherche de primitives, avec x(0) = 0 et y(0) = 0 car G part de l'origine :"),
        QC(f"x(t) = v<sub>0</sub>·cos(α)·t et y(t) = −½·g·t{SQ} + v<sub>0</sub>·sin(α)·t."),
        Q(4, "La première équation donne t = x / (v<sub>0</sub>·cos α). On remplace t dans y(t) :"),
        F(r"y = -\dfrac{g}{2}\left(\dfrac{x}{v_0\cos\alpha}\right)^{2} + v_0\sin\alpha\;\dfrac{x}{v_0\cos\alpha}"
          r" = -\dfrac{g}{2\,v_0^{\,2}\cos^2\alpha}\;x^2 + x\,\tan\alpha"),
        QC("La trajectoire est une portion de parabole."),
        Q(5, f"Numériquement, y = −0,01658·x{SQ} + 0,7002·x. Pour x = D = 35,0 m : y = −20,31 + 24,51 = 4,20 m. "
             "C'est plus haut que la barre (3,00 m) : la pénalité est réussie, avec 1,20 m de marge."),
        figure(trajectory(parabola(21.0, 35.0), 45, 10,
                          [(35, 4.20, "4,20 m", 5, 4), (21.1, 7.39, "S", -3, 5)], obstacles=[(35, 0, 3.0)]),
               7.6 * cm, "Trajectoire du ballon ; le trait vertical va du sol à la barre transversale."),
        Q(6, "x(t) = D donne t<sub>D</sub> = D / (v<sub>0</sub>·cos α) = 35,0 / 17,2 = 2,03 s. Le sommet est atteint "
             "quand v<sub>y</sub> = 0, à la date t<sub>S</sub> = v<sub>0</sub>·sin α / g = 21,0 × sin 35,0° / 9,81 = "
             "1,23 s. "
             "Comme t<sub>D</sub> est plus grand que t<sub>S</sub>, le ballon est en train de descendre."),
        Q(7, f"y<sub>S</sub> = y(t<sub>S</sub>) = (v<sub>0</sub>·sin α){SQ} / (2·g) = (21,0 × sin 35,0°){SQ} / "
             "(2 × 9,81) = 7,39 m, atteinte à l'abscisse x<sub>S</sub> = v<sub>0</sub>·cos(α)·t<sub>S</sub> = "
             "21,1 m."),
        Q(8, "Le poids est la seule force : l'énergie mécanique se conserve entre O (altitude nulle) et le point "
             f"d'altitude y = 4,20 m. ½·m·v<sub>0</sub>{SQ} = ½·m·v{SQ} + m·g·y, donc :"),
        F(r"v = \sqrt{v_0^{\,2} - 2\,g\,y} = \sqrt{21{,}0^2 - 2 \times 9{,}81 \times 4{,}20} = "
          r"18{,}9\ \mathrm{m \cdot s^{-1}}"),
        Q(9, "À la limite, le ballon passe juste à la hauteur de la barre : y(D) = H. On isole v<sub>0</sub> dans "
             "l'équation de la trajectoire :"),
        F(r"v_0 = \sqrt{\dfrac{g\,D^2}{2\,\cos^2\alpha\,(D\,\tan\alpha - H)}} = \sqrt{\dfrac{12\,017}{28{,}86}} = "
          r"20{,}4\ \mathrm{m \cdot s^{-1}}"),
        QC(f"Le joueur disposait donc d'une marge de 0,6 {MS} seulement sur la vitesse initiale."),
    ])

    CO.append(heading("Corrigé de l'exercice 4",
                      "Tir depuis une hauteur, recherche d'une vitesse initiale et étude énergétique d'un pointage "
                      "vidéo") + [
        Q(1, "dx/dt = v<sub>0</sub>·cos α, donc x(t) = v<sub>0</sub>·cos(α)·t + C<sub>1</sub>, avec x(0) = "
             "C<sub>1</sub> = 0. dy/dt = −g·t + v<sub>0</sub>·sin α, donc "
             f"y(t) = −½·g·t{SQ} + v<sub>0</sub>·sin(α)·t + C<sub>2</sub>, avec y(0) = C<sub>2</sub> = "
             "h<sub>0</sub>, car G part d'une hauteur h<sub>0</sub> au-dessus de l'origine."),
        QC(f"x(t) = v<sub>0</sub>·cos(α)·t et y(t) = −½·g·t{SQ} + v<sub>0</sub>·sin(α)·t + h<sub>0</sub>. Oublier "
           "h<sub>0</sub> est l'erreur classique de cet exercice."),
        Q(2, "Avec t = x / (v<sub>0</sub>·cos α) :"),
        F(r"y = -\dfrac{g}{2\,v_0^{\,2}\cos^2\alpha}\;x^2 + x\,\tan\alpha + h_0"),
        Q(3, "G passe par C si y = H pour x = D :"),
        F(r"H = -\dfrac{g\,D^2}{2\,v_0^{\,2}\cos^2\alpha} + D\,\tan\alpha + h_0 \quad\mathrm{donc}\quad "
          r"\dfrac{g\,D^2}{2\,v_0^{\,2}\cos^2\alpha} = D\,\tan\alpha + h_0 - H"),
        QC(f"On isole v<sub>0</sub>{SQ} : on obtient la relation de l'énoncé. Numériquement, g·D{SQ} = 173,0 ; "
           f"D·tan α = 5,38 m ; 2·cos{SQ}α·(D·tan α + h<sub>0</sub> − H) = 3,355. Donc v<sub>0</sub>{SQ} = "
           f"173,0 / 3,355 = 51,6 m{SQ}·s<super>−2</super> et v<sub>0</sub> = 7,18 {MS}."),
        Q(4, "Au sommet, v<sub>y</sub>(t<sub>S</sub>) = 0, donc t<sub>S</sub> = v<sub>0</sub>·sin α / g = "
             "5,66 / 9,81 = 0,577 s. Alors x<sub>S</sub> = v<sub>0</sub>·cos(α)·t<sub>S</sub> = 4,42 × 0,577 = "
             f"2,55 m et y<sub>S</sub> = h<sub>0</sub> + (v<sub>0</sub>·sin α){SQ} / (2·g) = 2,10 + 1,63 = 3,73 m."),
        QC("Le sommet est atteint à 2,55 m de la joueuse, avant le panier (4,20 m), et il est plus haut que le "
           "cercle (3,05 m) : le ballon est en train de descendre quand il arrive en C, il entre par le dessus."),
        figure(trajectory(parabola(7.18, 52.0, 2.10), 5, 4.5, [(4.2, 3.05, "C", 5, 3), (2.55, 3.73, "S", -3, 5),
                                                               (0, 2.10, "G à t = 0", 6, -3)], size=(3.3, 2.5)),
               6.6 * cm, "Trajectoire du centre de masse du ballon."),
        Q(5, f"Conservation de l'énergie mécanique entre le lâcher et C : ½·m·v<sub>0</sub>{SQ} + "
             f"m·g·h<sub>0</sub> = ½·m·v<sub>C</sub>{SQ} + m·g·H, donc :"),
        F(r"v_C = \sqrt{v_0^{\,2} - 2\,g\,(H - h_0)} = \sqrt{7{,}18^2 - 2 \times 9{,}81 \times 0{,}95} = "
          r"5{,}74\ \mathrm{m \cdot s^{-1}}"),
        QC("Le ballon est plus lent en C qu'au lâcher, car il est plus haut : une partie de son énergie cinétique a "
           "été convertie en énergie potentielle de pesanteur."),
        Q(6, "Ligne 7 : Ec = 0.5 * m * (vx**2 + vy**2). Ligne 8 : Epp = m * g * y. Ligne 9 : Em = Ec + Epp. La "
             "valeur de la vitesse fait intervenir ses deux coordonnées : n'utiliser que vy est l'erreur à éviter."),
        Q(7, "La courbe c est constante et au-dessus des deux autres : c'est l'énergie mécanique. La courbe b "
             "augmente puis diminue, comme l'altitude : c'est l'énergie potentielle de pesanteur. La courbe a "
             "diminue pendant la montée puis augmente : c'est l'énergie cinétique."),
        QC("L'énergie mécanique reste constante, à 27,8 J : aucune force non conservative ne travaille de façon "
           "mesurable. L'hypothèse est validée. On retrouve la valeur calculée au lâcher : "
           "15,47 + 12,36 = 27,8 J."),
        Q(8, "Au sommet, l'énergie potentielle est maximale : E<sub>pp</sub> ≈ 22,0 J, donc y<sub>S</sub> = "
             "E<sub>pp</sub> / (m·g) = 22,0 / (0,600 × 9,81) = 3,74 m, en accord avec la question 4."),
        QC("Au même instant, l'énergie cinétique est minimale mais non nulle : E<sub>c</sub> ≈ 5,9 J, donc "
           f"v<sub>S</sub> = √(2·E<sub>c</sub> / m) = √(2 × 5,9 / 0,600) = 4,4 {MS}. C'est la valeur de "
           "v<sub>0</sub>·cos α : au sommet, seule la coordonnée verticale de la vitesse s'annule."),
    ])

    CO.append(heading("Corrigé de l'exercice 5",
                      "Déviation d'une gouttelette chargée par un champ électrique uniforme, trajectoire et énergie") + [
        Q(1, f"Le champ {VE} est perpendiculaire aux plaques, orienté de la plaque positive vers la plaque "
             "négative, donc vers le bas, de valeur E = U / d = 3,0 × 10<super>3</super> / "
             f"(4,0 × 10<super>−3</super>) = 7,5 × 10<super>5</super> {VM}."),
        QC(f"{VF} = q·{VE} avec q négative : la force est verticale, de sens opposé au champ, donc dirigée vers le "
           "haut, vers la plaque positive."),
        Q(2, "F = |q|·E = 4,4 × 10<super>−13</super> × 7,5 × 10<super>5</super> = 3,3 × 10<super>−7</super> N et "
             "P = m·g = 1,1 × 10<super>−10</super> × 9,81 = 1,1 × 10<super>−9</super> N. Le rapport F / P vaut "
             "environ 300 : le poids est négligeable. La marge est bien plus faible que pour un ion ou un électron, "
             "car la gouttelette est un objet macroscopique."),
        Q(3, f"m·{VA} = q·{VE}. Le champ n'a pas de coordonnée sur (Ox) et la force est dirigée vers les y "
             "positifs :"),
        F(r"a_x = 0 \qquad\quad a_y = \dfrac{|q|\,U}{m\,d} = \dfrac{4{,}4 \times 10^{-13} \times 3{,}0 \times 10^{3}}"
          r"{1{,}1 \times 10^{-10} \times 4{,}0 \times 10^{-3}} = 3{,}0 \times 10^{3}\ \mathrm{m \cdot s^{-2}}"),
        Q(4, "Conditions initiales : v<sub>x</sub>(0) = v<sub>0</sub>, v<sub>y</sub>(0) = 0, x(0) = 0 et y(0) = 0. "
             "Par deux recherches de primitives successives :"),
        QC("v<sub>x</sub>(t) = v<sub>0</sub> et v<sub>y</sub>(t) = a<sub>y</sub>·t ; puis "
           f"x(t) = v<sub>0</sub>·t et y(t) = ½·a<sub>y</sub>·t{SQ}."),
        Q(5, "Avec t = x / v<sub>0</sub> :"),
        F(r"y = \dfrac{a_y}{2\,v_0^{\,2}}\;x^2 = \dfrac{|q|\,U}{2\,m\,d\,v_0^{\,2}}\;x^2"),
        QC(f"C'est un arc de parabole, de sommet O. Numériquement, y = 3,75·x{SQ}, avec x et y en mètres. La "
           "situation est celle d'un projectile lancé horizontalement dans le champ de pesanteur, la force étant "
           "ici dirigée vers le haut."),
        Q(6, f"En S, x<sub>S</sub> = ℓ = 1,5 cm, donc y<sub>S</sub> = 3,75 × (1,5 × 10<super>−2</super>){SQ} = "
             "8,4 × 10<super>−4</super> m, soit 0,84 mm. La plaque supérieure est à d / 2 = 2,0 mm de l'axe : la "
             "gouttelette ne la touche pas."),
        Q(7, "La gouttelette atteint S à la date t<sub>S</sub> = ℓ / v<sub>0</sub> = 7,5 × 10<super>−4</super> s. "
             f"Alors v<sub>Sx</sub> = v<sub>0</sub> = 20,0 {MS} et v<sub>Sy</sub> = a<sub>y</sub>·t<sub>S</sub> = "
             f"3,0 × 10<super>3</super> × 7,5 × 10<super>−4</super> = 2,25 {MS}."),
        QC(f"v<sub>S</sub> = √(20,0{SQ} + 2,25{SQ}) = 20,1 {MS} et tan θ = v<sub>Sy</sub> / v<sub>Sx</sub> = "
           "0,1125, soit θ = 6,4°."),
        Q(8, f"Entre O et S, seule la force électrique travaille. Elle est constante et dirigée selon (Oy) : son "
             "travail vaut W = |q|·E·y<sub>S</sub> = 4,4 × 10<super>−13</super> × 7,5 × 10<super>5</super> × "
             "8,4 × 10<super>−4</super> = 2,8 × 10<super>−10</super> J. Le théorème de l'énergie cinétique s'écrit "
             f"½·m·v<sub>S</sub>{SQ} − ½·m·v<sub>0</sub>{SQ} = W, donc :"),
        F(r"v_S = \sqrt{v_0^{\,2} + \dfrac{2\,W}{m}} = \sqrt{20{,}0^2 + 5{,}1} = 20{,}1\ \mathrm{m \cdot s^{-1}}"),
        QC("Seul le déplacement dans la direction de la force compte : utiliser la longueur ℓ des plaques à la place "
           "de y<sub>S</sub> est l'erreur classique."),
        Q(9, "Après S, le champ est nul et le poids est négligé : la gouttelette n'est soumise à aucune force. "
             "D'après le principe d'inertie, son mouvement est rectiligne uniforme, dans la direction de la vitesse "
             "en S."),
        QC("Entre S et le support, elle parcourt D selon (Ox) et monte de D·tan θ = 3,0 × 0,1125 = 0,34 cm. Donc "
           "Y = y<sub>S</sub> + D·tan θ = 0,84 + 3,4 = 4,2 mm."),
        figure(trajectory(inkjet_path, 5, 5, [(1.5, 0.84, "S", 3, -9), (4.5, 4.22, "I", -9, 1)],
                          size=(3.4, 2.0), xlabel="x (cm)", ylabel="y (mm)", obstacles=[(4.5, 0, 5)]),
               7.0 * cm, "Trajectoire de la gouttelette : parabole entre les plaques, puis droite jusqu'au "
               "support."),
        Q(10, f"y<sub>S</sub> = a<sub>y</sub>·ℓ{SQ} / (2·v<sub>0</sub>{SQ}) et tan θ = a<sub>y</sub>·ℓ / "
              f"v<sub>0</sub>{SQ}, donc Y = (a<sub>y</sub>·ℓ / v<sub>0</sub>{SQ})·(ℓ / 2 + D). Comme a<sub>y</sub> = "
              "|q|·U / (m·d), Y est proportionnelle à |q|."),
        QC("Pour Y' = 2,0 mm : |q'| = |q| × 2,0 / 4,2 = 2,1 × 10<super>−13</super> C, soit q' = "
           "−2,1 × 10<super>−13</super> C. C'est en choisissant la charge de chaque gouttelette que l'imprimante "
           "place les points qui forment les caractères."),
        QC("Une gouttelette non chargée ne subit aucune force électrique : elle continue en ligne droite et arrive "
           "en Y = 0. Dans une imprimante réelle, elle est récupérée dans une gouttière et l'encre est recyclée."),
    ])
    return EX, CO


# ---------------------------------------------------------------- document

class Doc(BaseDocTemplate):
    def __init__(self, path, **kw):
        super().__init__(path, pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=1.8 * cm,
                         bottomMargin=2 * cm, title=f"{TITLE} : exercices corrigés", subject=LEVEL, invariant=1, **kw)
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=self.footer)])
        self.corr_page = None

    def footer(self, canv, doc):
        canv.saveState()
        canv.setFont("DV", 8)
        canv.setFillColor(GREY)
        canv.drawString(self.leftMargin, 1.1 * cm, f"{TITLE} · {LEVEL}")
        canv.drawRightString(A4[0] - self.rightMargin, 1.1 * cm, str(doc.page))
        canv.restoreState()

    def afterFlowable(self, f):
        if getattr(f, "_corr", False):
            self.corr_page = self.page


def story(corr_page):
    EX, CO = content()
    out = [P(TITLE, "title"), P(f"{LEVEL}. Cinq exercices type bac et leurs corrigés.", "sub"),
           P("Exercices classés par difficulté croissante : compter 15 minutes pour le premier, 30 minutes pour le "
             f"dernier. Calculatrice autorisée. Corrigés à partir de la page {corr_page}.", "intro")]
    for i, ex in enumerate(EX):
        if i:
            out.append(PageBreak())
        out += ex
    out.append(PageBreak())
    h = P("Corrigés", "title")
    h._corr = True
    out += [h, P("Les résultats sont donnés avec la précision demandée par l'énoncé. Une méthode correcte qui "
                 "aboutit à un arrondi légèrement différent est juste.", "intro")]
    for i, co in enumerate(CO):
        if i:
            out.append(PageBreak())
        out += co
    return out


first = Doc(io.BytesIO())
first.build(story("?"))
Doc(OUT).build(story(first.corr_page))
print("corrigés page", first.corr_page)
