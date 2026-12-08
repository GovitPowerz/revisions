# Builds the PDF of the same name next to this file:
#   uv run --with reportlab --with matplotlib python exercices/physique-chimie/dosages-titrage-serie-1.py
import io
import os
import re
from math import sqrt

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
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
TITLE = "Dosages par titrage"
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


def graph_style(ax):
    ax.grid(True, which="major", color="#c9d1e0", lw=0.6)
    ax.grid(True, which="minor", color="#e6eaf0", lw=0.4)
    ax.xaxis.set_minor_locator(AutoMinorLocator(5))
    ax.yaxis.set_minor_locator(AutoMinorLocator(5))
    ax.xaxis.set_major_formatter(FuncFormatter(comma))
    ax.yaxis.set_major_formatter(FuncFormatter(comma))
    ax.tick_params(labelsize=7.5)


KW = 1e-14
LAMBDA = {"H3O+": 35.0, "HO-": 19.9, "Na+": 5.0, "SO4": 16.0, "sulfamate": 4.8}   # mS·m2/mol


def ph_base_by_acid(v, n_base, c_acid, v0):
    """pH of n_base mol of strong base in v0 mL after v mL of strong acid (volumes in mL)."""
    x = (c_acid * v * 1e-3 - n_base) / ((v0 + v) * 1e-3)        # excess of acid, mol/L
    return -np.log10((x + np.sqrt(x ** 2 + 4 * KW)) / 2)


def ph_weak_acid_by_base(v, n_acid, pka, c_base, v0):
    """pH of n_acid mol of a weak acid in v0 mL after v mL of strong base: charge balance solved by bisection."""
    v = np.asarray(v, dtype=float)
    vt = (v0 + v) * 1e-3
    na, ca, ka = c_base * v * 1e-3 / vt, n_acid / vt, 10 ** -pka
    lo, hi = np.full_like(v, -14.0), np.zeros_like(v)
    for _ in range(60):
        mid = (lo + hi) / 2
        h = 10 ** mid
        f = h + na - KW / h - ca * ka / (ka + h)                 # increasing in h
        lo, hi = np.where(f < 0, mid, lo), np.where(f < 0, hi, mid)
    return -(lo + hi) / 2


def sigma(v, n_acid_h, c_base, v0, anion, n_anion):
    """Conductivity (mS/m) of n_acid_h mol of H3O+ and n_anion mol of a spectator anion in v0 mL, after v mL of
    sodium hydroxide."""
    v = np.asarray(v, dtype=float)
    nb = c_base * v * 1e-3
    n = {"H3O+": np.maximum(n_acid_h - nb, 0), "HO-": np.maximum(nb - n_acid_h, 0), "Na+": nb,
         anion: n_anion + 0 * v}
    return sum(LAMBDA[i] * n[i] for i in n) / (v0 + v) * 1e6     # mol/mL to mol/m3


def measure_volumes(ve, vmax, fine=0.2):
    """Volumes of a pH-metric titration: every mL, then every `fine` mL around the equivalence."""
    v = set(np.round(np.arange(0, vmax + 0.01, 1.0), 2)) | set(np.round(np.arange(ve - 1, ve + 1.01, fine), 2))
    return np.array(sorted(v))


def ph_figure(f, ve, vmax, ticks=2, tangents=None):
    """pH = f(V) with its measurement points, and dpH/dV computed from these points below (or the tangent
    construction instead)."""
    vs = np.linspace(0, vmax, 4001)
    vm = measure_volumes(ve, vmax)
    if tangents is None:
        fig, (ax, ad) = plt.subplots(2, 1, figsize=(4.2, 3.8), sharex=True, height_ratios=[2.1, 1])
        ad.plot(vm, np.gradient(f(vm), vm), color=PINK_HEX, lw=1.0, marker="+", ms=3.5, mew=0.8, clip_on=False)
        ad.set_ylabel("dpH/dV (mL$^{-1}$)", fontsize=8)
        ad.set_xlabel("V (mL)", fontsize=8)
        graph_style(ad)
    else:
        fig, ax = plt.subplots(figsize=(4.0, 2.6))
        ax.set_xlabel("V (mL)", fontsize=8)
        d = tangents
        slope = (f(np.array([ve - d + 0.01]))[0] - f(np.array([ve - d - 0.01]))[0]) / 0.02
        pts = [(ve - d, f(np.array([ve - d]))[0]), (ve + d, f(np.array([ve + d]))[0])]
        phe = f(np.array([ve]))[0]
        for (x0, y0), name in zip(pts + [(ve, phe)], ["T$_1$", "T$_2$", "D"]):
            xs = np.array([x0 - 4, x0 + 4])
            ax.plot(xs, y0 + slope * (xs - x0), color=PINK_HEX if name == "D" else GREY_HEX,
                    lw=0.9, ls="-" if name == "D" else "--")
            ax.text(x0 - 3.6, y0 - slope * 3.6 + 0.45, name, fontsize=8.5,
                    color=PINK_HEX if name == "D" else GREY_HEX)
        ax.plot([ve, ve], [0, phe], ":", color=PINK_HEX, lw=0.9)
        ax.plot([0, ve], [phe, phe], ":", color=PINK_HEX, lw=0.9)
        ax.plot([ve], [phe], "o", color=PINK_HEX, ms=4)
        ax.annotate("E", (ve, phe), xytext=(5, 2), textcoords="offset points", fontsize=8, color=PINK_HEX)
    ax.plot(vs, f(vs), color=BLUE_HEX, lw=1.0)
    ax.plot(vm, f(vm), "+", color=NAVY_HEX, ms=4.5, mew=0.9, clip_on=False)
    ax.set_xlim(0, vmax)
    ax.set_ylim(0, 14)
    ax.set_yticks(range(0, 15, 2))
    ax.set_xticks(np.arange(0, vmax + 0.1, ticks))
    ax.set_ylabel("pH", fontsize=8)
    graph_style(ax)
    fig.tight_layout(h_pad=0.4)
    return fig


def two_lines(v, s, ve):
    """Straight lines fitted on each side of the equivalence, and the abscissa of their intersection."""
    a = np.polyfit(v[v <= ve - 1], s[v <= ve - 1], 1)
    b = np.polyfit(v[v >= ve + 1], s[v >= ve + 1], 1)
    return a, b, (b[1] - a[1]) / (a[0] - b[0])


def sigma_figure(f, ve, vmax, ymax, solution=False):
    v = np.arange(0, vmax + 0.01, 1.0)
    fig, ax = plt.subplots(figsize=(3.9, 2.5))
    if solution:
        a, b, vi = two_lines(v, f(v), ve)
        xs = np.array([0, vmax])
        ax.plot(xs, np.polyval(a, xs), color=BLUE_HEX, lw=0.9)
        ax.plot(xs, np.polyval(b, xs), color=BLUE_HEX, lw=0.9)
        ax.plot([vi, vi], [0, np.polyval(a, vi)], "--", color=PINK_HEX, lw=0.9)
        ax.annotate("V$_E$", (vi, 0), xytext=(4, 6), textcoords="offset points", fontsize=9, color=PINK_HEX)
    ax.plot(v, f(v), "+", color=NAVY_HEX, ms=5.5, mew=1.0, clip_on=False)
    ax.set_xlim(0, vmax)
    ax.set_ylim(0, ymax)
    ax.set_xticks(np.arange(0, vmax + 0.1, 2))
    ax.set_xlabel("V (mL)", fontsize=8)
    ax.set_ylabel("σ (mS·m$^{-1}$)", fontsize=8)
    graph_style(ax)
    return fig


def fig_setup():
    """Colorimetric titration set-up with numbered parts."""
    fig, ax = plt.subplots(figsize=(2.5, 3.3))
    ax.set_xlim(-2.4, 3.4)
    ax.set_ylim(-0.7, 7.0)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.plot([-1.7, -1.7], [-0.25, 6.8], color=GREY_HEX, lw=2.0)                    # stand
    ax.plot([-1.7, 0], [5.2, 5.2], color=GREY_HEX, lw=1.4)
    ax.add_patch(plt.Rectangle((-0.14, 2.35), 0.28, 4.2, fc="white", ec=NAVY_HEX, lw=1.0))   # burette
    ax.add_patch(plt.Rectangle((-0.14, 2.35), 0.28, 3.2, fc="#e9c46a", ec="none"))
    ax.add_patch(plt.Rectangle((-0.14, 2.35), 0.28, 4.2, fc="none", ec=NAVY_HEX, lw=1.0))
    for y in np.arange(2.7, 6.4, 0.35):
        ax.plot([-0.14, -0.02], [y, y], color=NAVY_HEX, lw=0.5)
    ax.plot([0, 0], [1.95, 2.35], color=NAVY_HEX, lw=1.6)
    ax.plot([-0.22, 0.22], [2.2, 2.2], color=NAVY_HEX, lw=2.0)
    ax.add_patch(plt.Polygon([(-0.3, 1.85), (0.3, 1.85), (0.3, 1.3), (1.05, 0.15), (-1.05, 0.15), (-0.3, 1.3)],
                             closed=True, fc="white", ec=NAVY_HEX, lw=1.0))        # conical flask
    ax.add_patch(plt.Polygon([(-0.62, 0.8), (0.62, 0.8), (1.05, 0.15), (-1.05, 0.15)], closed=True,
                             fc="#f3efd0", ec="none"))
    ax.add_patch(plt.Polygon([(-0.3, 1.85), (0.3, 1.85), (0.3, 1.3), (1.05, 0.15), (-1.05, 0.15), (-0.3, 1.3)],
                             closed=True, fc="none", ec=NAVY_HEX, lw=1.0))
    ax.add_patch(plt.Rectangle((-0.3, 0.2), 0.6, 0.12, fc=NAVY_HEX, ec="none"))    # stir bar
    ax.add_patch(plt.Rectangle((-1.9, -0.45), 3.4, 0.55, fc=BOX_HEX, ec=NAVY_HEX, lw=1.0))   # stirrer
    ax.plot([1.1], [-0.18], "o", color=NAVY_HEX, ms=3)
    for n, (x, y), yt in [(1, (0.14, 4.6), 4.6), (2, (0.8, 0.55), 1.5), (3, (0.3, 0.26), 0.75),
                          (4, (1.5, -0.18), -0.18)]:
        ax.plot([x, 2.55], [y, yt], color=PINK_HEX, lw=0.7)
        ax.text(2.7, yt, str(n), fontsize=8.5, color=PINK_HEX, va="center", fontweight="bold")
    return fig


def species_figure():
    """Amounts of AH, A- and HO- during the ibuprofen titration (mmol), curves numbered for the student."""
    v = np.linspace(0, 16, 161)
    n0, cb, ve = 1.92, 0.200, 9.6
    fig, ax = plt.subplots(figsize=(3.9, 2.4))
    for y, col, lab, pos in [(np.where(v < ve, n0 - cb * v, 0), NAVY_HEX, "1", (1.2, 1.80)),
                             (np.where(v < ve, cb * v, n0), BLUE_HEX, "2", (13.0, 2.02)),
                             (np.where(v < ve, 0, cb * (v - ve)), PINK_HEX, "3", (14.6, 0.72))]:
        ax.plot(v, y, color=col, lw=1.2)
        ax.text(*pos, lab, fontsize=9, color=col, fontweight="bold")
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 2.4)
    ax.set_xticks(range(0, 17, 2))
    ax.set_xlabel("V (mL)", fontsize=8)
    ax.set_ylabel("Quantité de matière (mmol)", fontsize=8)
    graph_style(ax)
    return fig


def drain(v):
    return ph_base_by_acid(v, 1.20e-3, 0.100, 50.0)


def ibuprofen(v):
    return ph_weak_acid_by_base(v, 1.92e-3, 4.5, 0.200, 100.0)


def descaler(v):
    return sigma(v, 1.00e-3, 0.100, 210.0, "sulfamate", 1.00e-3)


def battery(v):
    return sigma(v, 6.6e-4, 0.100, 210.0, "SO4", 3.3e-4)


BOX_HEX = "#eef1f6"
MOLL = "mol·L<super>−1</super>"
GMOL = "g·mol<super>−1</super>"
MGL = "mg·L<super>−1</super>"
H3O = "H<sub>3</sub>O<super>+</super>"
HO = "HO<super>−</super>"
NA = "Na<super>+</super>"
SO4 = "SO<sub>4</sub><super>2−</super>"
SO2 = "SO<sub>2</sub>"
I2 = "I<sub>2</sub>"
H2O = "H<sub>2</sub>O"
H2SO4 = "H<sub>2</sub>SO<sub>4</sub>"
SULF = "NH<sub>2</sub>SO<sub>3</sub>H"
SULFM = "NH<sub>2</sub>SO<sub>3</sub><super>−</super>"
LAM_UNIT = "mS·m<super>2</super>·mol<super>−1</super>"
INDICATORS = [["<b>Indicateur coloré</b>", "<b>Teinte acide</b>", "<b>Zone de virage</b>", "<b>Teinte basique</b>"],
              ["Hélianthine", "rouge", "3,1 – 4,4", "jaune"],
              ["Bleu de bromothymol", "jaune", "6,0 – 7,6", "bleu"],
              ["Phénolphtaléine", "incolore", "8,2 – 10,0", "rose"]]


def content():
    # ---------------------------------------------------------------- numbers
    n1 = 5.00e-3 * 11.6e-3                                      # exercise 1
    assert round(n1 * 1e5, 2) == 5.80 and round(n1 / 25.0e-3 * 1e3, 2) == 2.32
    assert round(n1 / 25.0e-3 * 64.1 * 1e3) == 149 and round(0.1 / 11.6 * 100, 1) == 0.9
    assert round(0.1 / 5.8 * 100, 1) == 1.7

    c0 = 0.20 * 1220 / 40.0                                     # exercise 2
    assert round(c0, 2) == 6.10 and round(c0 * 20.0 / 0.100) == 1220
    assert round(0.100 * 12.0 / 20.0, 4) == 0.0600 and round(6.00 * 40.0) == 240
    assert round(6.00 * 40.0 / 1220 * 100, 1) == 19.7 and round((20 - 19.7) / 20 * 100, 1) == 1.5
    vs = np.linspace(0, 20, 20001)
    assert abs(vs[np.argmin(np.gradient(drain(vs), vs))] - 12.0) < 0.01
    assert round(float(drain(np.array([12.0]))[0]), 1) == 7.0 and round(float(drain(np.array([0.0]))[0]), 1) == 12.4

    v = np.arange(0, 20.01, 1.0)                                # exercise 3
    assert abs(two_lines(v, descaler(v), 10.0)[2] - 10.0) < 0.15
    assert round(0.100 * 10.0e-3 * 10 * 97.1, 3) == 0.971
    assert round(float(descaler(np.array([0.0]))[0])) == 190 and round(float(descaler(np.array([10.0]))[0])) == 45
    assert round(5.0 - 35.0, 1) == -30.0 and round(5.0 + 19.9, 1) == 24.9

    n4 = 0.200 * 9.6e-3                                         # exercise 4
    assert round(n4 * 1e3, 2) == 1.92 and round(n4 * 206 * 1e3) == 396 and round((400 - 396) / 400 * 100, 1) == 1.0
    vs = np.linspace(0, 16, 16001)
    assert abs(vs[np.argmax(np.gradient(ibuprofen(vs), vs))] - 9.6) < 0.01
    assert round(float(ibuprofen(np.array([9.6]))[0]), 1) == 8.4
    assert round((n4 - 0.200 * 4.0e-3) * 1e3, 2) == 1.12 and round((0.200 * 12.0e-3 - n4) * 1e3, 2) == 0.48

    v = np.arange(0, 14.01, 1.0)                                # exercise 5
    assert abs(two_lines(v, battery(v), 6.6)[2] - 6.6) < 0.15
    c5 = 0.100 * 6.6 / 2 / 10.0 * 100
    assert round(c5, 2) == 3.30 and round(c5 * 98.1) == 324 and round(c5 * 98.1 / 1190 * 100, 1) == 27.2
    u5 = c5 * sqrt((0.1 / 6.6) ** 2 + (0.001 / 0.100) ** 2 + (0.02 / 10.0) ** 2)
    assert round(0.1 / 6.6 * 100, 1) == 1.5 and round(u5 / c5 * 100, 1) == 1.8 and round(u5, 2) == 0.06
    assert round(0.27 * 1190 / 98.1, 2) == 3.28 and round(0.32 * 1240 / 98.1, 2) == 4.04
    assert round((3.30 - 3.28) / 0.06, 1) == 0.3 and round((4.04 - 3.30) / 0.06) == 12
    assert round(2 * c5 * 98.1 / 1190 * 100) == 54 and round(0.37 * 1280 / 98.1, 2) == 4.83
    assert round(2 * 0.37 * 1280 / 98.1 / 100 * 10.0 / 0.100, 1) == 9.7

    # ---------------------------------------------------------------- statements

    EX = []

    EX.append(heading("Exercice 1. Le dioxyde de soufre d'un vin blanc",
                      "Titrage colorimétrique, équivalence, concentration en masse et conformité à une norme") + [
        side_by_side(
            [P(f"Le dioxyde de soufre {SO2} est un conservateur ajouté au vin : c'est lui que désigne la mention "
               "« contient des sulfites ». La réglementation européenne limite sa concentration en masse à "
               f"200 {MGL} dans un vin blanc sec."),
             P("Pour contrôler un vin blanc, un laboratoire réalise un titrage colorimétrique (figure 1). Dans un "
               "erlenmeyer, on introduit un volume V<sub>1</sub> = 25,0 mL de vin, un peu d'acide sulfurique et "
               "quelques gouttes d'empois d'amidon. On verse ensuite progressivement une solution de diiode "
               f"{I2} de concentration c<sub>2</sub> = 5,00 × 10<super>−3</super> {MOLL}."),
             P("L'équivalence est obtenue pour un volume versé V<sub>E</sub> = 11,6 mL."),
             donnees([f"Réaction support du titrage : {SO2}(aq) + {I2}(aq) + 2 {H2O}(ℓ) → {SO4}(aq) + "
                      "2 I<super>−</super>(aq) + 4 H<super>+</super>(aq).",
                      "En présence d'empois d'amidon, le diiode donne une coloration bleu foncé. Les autres "
                      "espèces de la réaction sont incolores.",
                      f"M({SO2}) = 64,1 {GMOL}.",
                      "La burette permet de lire un volume à 0,1 mL près."], 11.0 * cm)],
            [img(png(fig_setup()), 4.6 * cm), P("Figure 1. Le montage.", "cap")],
            widths=[11.8 * cm, 4.8 * cm]),
        Q(1, "Nommer les éléments numérotés 1 à 4 du montage. Préciser le contenu des éléments 1 et 2."),
        Q(2, "Identifier le réactif titré et le réactif titrant. Avec quelle verrerie prélève-t-on les 25,0 mL de "
             "vin ? Justifier."),
        Q(3, "Définir l'équivalence d'un titrage."),
        Q(4, "Quel est le réactif limitant avant l'équivalence ? Décrire et expliquer le changement de couleur qui "
             "permet de repérer l'équivalence."),
        Q(5, f"Établir la relation entre la quantité de matière de {SO2} initialement présente dans l'erlenmeyer et "
             "la quantité de diiode versée à l'équivalence. En déduire la concentration c<sub>1</sub> du vin en "
             "dioxyde de soufre."),
        Q(6, f"Calculer la concentration en masse de dioxyde de soufre dans ce vin, en {MGL}. Le vin est-il "
             "conforme à la réglementation ?"),
        Q(7, "On refait le titrage avec une solution de diiode deux fois plus concentrée. Quel volume équivalent "
             "obtient-on ? Le titrage est-il plus précis ou moins précis ? Justifier."),
    ])

    EX.append(heading("Exercice 2. Un déboucheur de canalisations",
                      "Titre massique et densité, dilution, titrage avec suivi pH-métrique et indicateur coloré") + [
        P("L'étiquette d'un déboucheur liquide indique : « solution d'hydroxyde de sodium à 20 % en masse ; densité "
          "1,22 ». On veut vérifier ce pourcentage massique."),
        P("Le déboucheur étant très concentré, on le dilue 100 fois : on obtient une solution S<sub>1</sub> de "
          "concentration c<sub>1</sub>. On prélève V<sub>1</sub> = 20,0 mL de S<sub>1</sub>, on ajoute environ 30 mL "
          f"d'eau distillée pour immerger la sonde, puis on titre par de l'acide chlorhydrique ({H3O}(aq), "
          f"Cl<super>−</super>(aq)) de concentration c<sub>A</sub> = 0,100 {MOLL}, avec un suivi pH-métrique "
          "(figure 2)."),
        side_by_side([img(png(ph_figure(drain, 12.0, 20)), 8.2 * cm),
                      P("Figure 2. Courbe de titrage et courbe dérivée.", "cap")],
                     [donnees([f"M(NaOH) = 40,0 {GMOL}.",
                               "Masse volumique de l'eau : ρ<sub>eau</sub> = 1,00 kg·L<super>−1</super>.",
                               f"Couples acide-base : {H3O} / {H2O} et {H2O} / {HO}.",
                               "Verrerie disponible : pipettes jaugées de 5,0 mL, 10,0 mL et 20,0 mL ; fioles "
                               "jaugées de 100,0 mL, 500,0 mL et 1000,0 mL."], 7.8 * cm)],
                     widths=[8.6 * cm, 8.0 * cm]),
        table(INDICATORS, 4.6 * cm, 3.2 * cm),
        Q(1, "Montrer que, d'après l'étiquette, la concentration en hydroxyde de sodium du déboucheur vaut "
             f"c<sub>0</sub> = 6,1 {MOLL}."),
        Q(2, "Décrire la préparation de la solution S<sub>1</sub> avec la verrerie disponible. Quelles précautions "
             "impose la manipulation du déboucheur ?"),
        Q(3, "Quel volume équivalent obtiendrait-on en titrant directement 20,0 mL de déboucheur ? Conclure sur "
             "l'intérêt de la dilution."),
        Q(4, "Écrire l'équation de la réaction support du titrage. Pourquoi peut-on suivre ce titrage par "
             "pH-métrie ?"),
        Q(5, "Justifier que la courbe pH = f(V) est décroissante. Déterminer le volume équivalent V<sub>E</sub>, en "
             "précisant la méthode utilisée."),
        Q(6, "Calculer la concentration c<sub>1</sub>, puis la concentration c<sub>0</sub> du déboucheur."),
        Q(7, "En déduire le pourcentage massique en hydroxyde de sodium du déboucheur. Calculer l'écart relatif "
             "avec l'indication de l'étiquette."),
        Q(8, "On veut refaire ce titrage sans pH-mètre. Choisir un indicateur coloré adapté dans le tableau, en "
             "justifiant. Quel changement de couleur repère l'équivalence ?"),
    ])

    EX.append(heading("Exercice 3. Un détartrant pour cafetière",
                      "Titrage avec suivi conductimétrique, interprétation des pentes et pureté d'une poudre") + [
        P(f"Un détartrant pour cafetière est vendu en sachets de poudre. Son principe actif est l'acide sulfamique "
          f"{SULF}, un solide blanc ; l'emballage annonce « acide sulfamique : 95 % minimum en masse ». Dans l'eau, "
          f"l'acide sulfamique se comporte comme un acide fort : {SULF}(s) + {H2O}(ℓ) → {SULFM}(aq) + {H3O}(aq)."),
        P("On dissout une masse m = 1,00 g de poudre dans de l'eau distillée pour obtenir 100,0 mL de solution S. On "
          "prélève V<sub>1</sub> = 10,0 mL de S, on ajoute 200 mL d'eau distillée, puis on titre par une solution "
          f"d'hydroxyde de sodium ({NA}(aq), {HO}(aq)) de concentration c<sub>B</sub> = 0,100 {MOLL}, avec un suivi "
          "conductimétrique (figure 3)."),
        side_by_side([img(png(sigma_figure(descaler, 10.0, 20, 200)), 8.0 * cm),
                      P("Figure 3. Conductivité du mélange en fonction du volume versé.", "cap")],
                     [donnees([f"M({SULF}) = 97,1 {GMOL}.",
                               f"Conductivités molaires ioniques λ, en {LAM_UNIT} :<br/>{H3O} 35,0 ; {HO} 19,9 ; "
                               f"{NA} 5,0 ; {SULFM} 4,8.",
                               f"Couples acide-base : {H3O} / {H2O} et {H2O} / {HO}."], 7.8 * cm)],
                     widths=[8.6 * cm, 8.0 * cm]),
        Q(1, "Décrire la préparation de la solution S."),
        Q(2, "Écrire l'équation de la réaction support du titrage. Pourquoi peut-on suivre ce titrage par "
             "conductimétrie ?"),
        Q(3, "Faire l'inventaire des ions présents dans le bécher avant l'équivalence, puis après l'équivalence. "
             "Indiquer comment évolue la quantité de matière de chacun au cours des ajouts."),
        Q(4, "À l'aide des conductivités molaires ioniques, justifier le signe de la pente de chacune des deux "
             "portions de la courbe."),
        Q(5, "Pourquoi ajoute-t-on 200 mL d'eau distillée avant le titrage ? Cet ajout modifie-t-il le volume "
             "équivalent ?"),
        Q(6, "Déterminer le volume équivalent V<sub>E</sub>, en précisant la méthode utilisée."),
        Q(7, "Calculer la quantité de matière d'acide sulfamique contenue dans le prélèvement, puis dans la masse m "
             "de poudre. En déduire le pourcentage massique en acide sulfamique de la poudre. L'indication de "
             "l'emballage est-elle vérifiée ?"),
        Q(8, "On aurait pu suivre ce titrage par pH-métrie. Décrire l'allure de la courbe pH = f(V) que l'on aurait "
             "obtenue."),
    ])

    EX.append(heading("Exercice 4. Un comprimé d'ibuprofène",
                      "Titrage pH-métrique d'un acide faible, méthode de la dérivée, composition du système et "
                      "programme Python") + [
        P("L'ibuprofène est un anti-inflammatoire. C'est un acide carboxylique de formule brute "
          "C<sub>13</sub>H<sub>18</sub>O<sub>2</sub>, noté AH dans la suite. Une boîte indique « ibuprofène 400 mg » "
          "par comprimé."),
        P("Pour contrôler cette indication, on broie un comprimé et on dissout la poudre dans 40 mL d'éthanol, puis "
          "on ajoute 60 mL d'eau distillée. On titre la totalité du mélange par une solution d'hydroxyde de sodium "
          f"({NA}(aq), {HO}(aq)) de concentration c<sub>B</sub> = 0,200 {MOLL}, avec un suivi pH-métrique "
          "(figure 4)."),
        side_by_side([img(png(ph_figure(ibuprofen, 9.6, 16)), 8.2 * cm),
                      P("Figure 4. Courbe de titrage et courbe dérivée.", "cap")],
                     [donnees([f"M(AH) = 206 {GMOL}.",
                               f"Couples acide-base : AH / A<super>−</super> et {H2O} / {HO}.",
                               "L'ibuprofène est très peu soluble dans l'eau et très soluble dans l'éthanol.",
                               "Les autres constituants du comprimé ne réagissent pas avec les ions hydroxyde.",
                               "Zones de virage : bleu de bromothymol 6,0 – 7,6 ; phénolphtaléine 8,2 – 10,0.",
                               "En Python, np.where(condition, a, b) vaut a là où la condition est vraie, et b "
                               "ailleurs."], 7.8 * cm)],
                     widths=[8.6 * cm, 8.0 * cm]),
        P("Partie A. Le titrage", "part"),
        Q(1, "Pourquoi dissout-on la poudre dans l'éthanol avant d'ajouter l'eau ?"),
        Q(2, "Écrire l'équation de la réaction support du titrage. Quelles propriétés doit-elle posséder ?"),
        Q(3, "Déterminer le volume équivalent V<sub>E</sub> et le pH à l'équivalence, en précisant la méthode."),
        Q(4, "Calculer la quantité de matière, puis la masse d'ibuprofène contenue dans le comprimé. Calculer "
             "l'écart relatif avec l'indication de la boîte."),
        Q(5, "Lequel des deux indicateurs colorés des données permettrait de repérer cette équivalence ? Justifier."),
        PageBreak(),
        P("Partie B. La composition du système au cours du titrage", "part"),
        Q(6, f"Déterminer les quantités de matière de AH, A<super>−</super>, {HO} et {NA} présentes dans le bécher "
             "quand on a versé V = 4,0 mL, puis V = 12,0 mL de solution titrante. On pourra s'aider d'un tableau "
             "d'avancement."),
        P("Le programme ci-dessous trace l'évolution des quantités de matière au cours du titrage (figure 5)."),
        code(["import numpy as np",
              "import matplotlib.pyplot as plt",
              "cB, VE = 0.200, 9.6e-3                 # en mol/L et en L",
              "n0 = cB * VE                           # quantité initiale de AH, en mol",
              "V = np.linspace(0, 16e-3, 161)         # volume versé, en L",
              "n_AH = np.where(V &lt; VE, ..., 0)",
              "n_A = np.where(V &lt; VE, cB * V, ...)",
              "n_HO = np.where(V &lt; VE, 0, ...)",
              "plt.plot(V * 1e3, n_AH * 1e3, V * 1e3, n_A * 1e3, V * 1e3, n_HO * 1e3)",
              "plt.show()"]),
        figure(species_figure(), 8.4 * cm, "Figure 5. Quantités de matière calculées par le programme."),
        Q(7, "Compléter les lignes 6, 7 et 8 du programme."),
        Q(8, "Attribuer chaque courbe 1, 2 et 3 de la figure 5 à une espèce chimique, en justifiant. Vérifier sur le "
             "graphique les résultats de la question 6."),
    ])

    EX.append(heading("Exercice 5. L'électrolyte d'une batterie au plomb",
                      "Titrage conductimétrique d'un diacide, titre massique, incertitude et analyse critique") + [
        P("L'électrolyte d'une batterie de voiture est une solution d'acide sulfurique. Quand la batterie se "
          "décharge, l'acide est consommé : le pourcentage massique en acide sulfurique de l'électrolyte renseigne "
          "donc sur l'état de charge."),
        table([["État de charge", "100 %", "75 %", "50 %", "25 %", "0 %"],
               [f"Pourcentage massique en {H2SO4}", "37 %", "32 %", "27 %", "21 %", "15 %"],
               ["Densité de l'électrolyte", "1,28", "1,24", "1,19", "1,15", "1,10"]], 5.6 * cm, 2.0 * cm),
        P("On prélève de l'électrolyte dans une batterie : 10,0 mL de cet électrolyte ont une masse de 11,9 g. On le "
          "dilue 100 fois pour obtenir une solution S<sub>1</sub>. On prélève V<sub>1</sub> = 10,0 mL de "
          "S<sub>1</sub>, on ajoute 200 mL d'eau distillée, puis on titre par une solution d'hydroxyde de sodium "
          f"({NA}(aq), {HO}(aq)) de concentration c<sub>B</sub> = 0,100 {MOLL}, avec un suivi conductimétrique "
          f"(figure 6). On admet que l'acide sulfurique est un diacide fort : {H2SO4}(ℓ) + 2 {H2O}(ℓ) → "
          f"2 {H3O}(aq) + {SO4}(aq)."),
        side_by_side([img(png(sigma_figure(battery, 6.6, 14, 160)), 7.6 * cm),
                      P("Figure 6. Conductivité du mélange en fonction du volume versé.", "cap")],
                     [donnees([f"M({H2SO4}) = 98,1 {GMOL}.",
                               "ρ<sub>eau</sub> = 1,00 g·mL<super>−1</super>.",
                               f"Conductivités molaires ioniques λ, en {LAM_UNIT} :<br/>{H3O} 35,0 ; {HO} 19,9 ;"
                               f"<br/>{SO4} 16,0 ; {NA} 5,0.",
                               "Incertitudes-types : u(V<sub>E</sub>) = 0,1 mL ; u(c<sub>B</sub>) = "
                               f"0,001 {MOLL} ; u(V<sub>1</sub>) = 0,02 mL. On néglige l'incertitude due à la "
                               "dilution.",
                               "Deux valeurs c et c<sub>réf</sub> sont compatibles si |c − c<sub>réf</sub>| / u(c) "
                               "est inférieur à 2."], 8.2 * cm)],
                     widths=[8.2 * cm, 8.4 * cm]),
        P("Partie A. Le titrage", "part"),
        Q(1, "Calculer la densité de l'électrolyte prélevé. Que suggère-t-elle sur l'état de charge de la batterie ?"),
        Q(2, "Proposer un protocole pour diluer 100 fois l'électrolyte, en nommant la verrerie. Quelles précautions "
             "faut-il prendre ?"),
        Q(3, "Écrire l'équation de la réaction support du titrage. Montrer qu'à l'équivalence, la quantité d'acide "
             f"sulfurique apportée par le prélèvement vérifie n({H2SO4}) = c<sub>B</sub>·V<sub>E</sub> / 2."),
        Q(4, "À l'aide des conductivités molaires ioniques, justifier le signe de la pente de chaque portion de la "
             "courbe. Expliquer pourquoi la pente est plus forte, en valeur absolue, avant l'équivalence qu'après."),
        Q(5, "Déterminer le volume équivalent V<sub>E</sub>. En déduire la concentration c<sub>1</sub> de "
             "S<sub>1</sub>, puis la concentration c<sub>0</sub> de l'électrolyte en acide sulfurique."),
        Q(6, "Calculer le pourcentage massique en acide sulfurique de l'électrolyte. Conclure sur l'état de charge "
             "de la batterie."),
        PageBreak(),
        P("Partie B. Incertitude et regard critique", "part"),
        Q(7, "Calculer la concentration en acide sulfurique attendue pour une batterie chargée à 50 %, puis à 75 %. "
             "Calculer ensuite l'incertitude-type u(c<sub>0</sub>), qui vérifie la relation ci-dessous. Avec lequel "
             "de ces deux états de charge le résultat du titrage est-il compatible ?"),
        F(r"\dfrac{u(c_0)}{c_0} = \sqrt{\left(\dfrac{u(V_E)}{V_E}\right)^{2} + \left(\dfrac{u(c_B)}{c_B}\right)^{2}"
          r" + \left(\dfrac{u(V_1)}{V_1}\right)^{2}}"),
        Q(8, "Un élève écrit, à l'équivalence, c<sub>1</sub>·V<sub>1</sub> = c<sub>B</sub>·V<sub>E</sub>. Quel "
             "pourcentage massique trouve-t-il ? Montrer que ce résultat aurait dû l'alerter."),
        Q(9, "Avec le même protocole, quel volume équivalent obtiendrait-on pour une batterie complètement "
             "chargée ?"),
    ])

    # ---------------------------------------------------------------- corrections

    CO = []

    CO.append(heading("Corrigé de l'exercice 1",
                      "Titrage colorimétrique, équivalence, concentration en masse et conformité à une norme") + [
        Q(1, "1 : burette graduée, qui contient la solution titrante de diiode. 2 : erlenmeyer, qui contient la "
             "solution titrée, c'est-à-dire le vin, l'acide et l'empois d'amidon. 3 : barreau aimanté. "
             "4 : agitateur magnétique."),
        Q(2, f"Le réactif titré est le dioxyde de soufre {SO2}, dont on cherche la concentration ; le réactif titrant "
             f"est le diiode {I2}, apporté par la solution de concentration connue. Le vin se prélève avec une "
             "pipette jaugée de 25,0 mL : V<sub>1</sub> intervient dans le calcul de c<sub>1</sub>, il doit être "
             "connu avec précision. L'acide et l'empois d'amidon, eux, n'ont pas besoin d'être mesurés précisément."),
        Q(3, "À l'équivalence, les réactifs titrant et titré ont été introduits dans les proportions "
             "stœchiométriques de la réaction support : ils sont tous deux entièrement consommés."),
        Q(4, f"Avant l'équivalence, le réactif limitant est le réactif titrant, {I2} : chaque goutte de diiode versée "
             f"est aussitôt consommée par {SO2} et le mélange garde la teinte pâle du vin. À l'équivalence, il n'y a "
             f"plus de {SO2} : la première goutte de diiode en excès n'est plus consommée et donne, avec l'empois "
             "d'amidon, une coloration bleu foncé persistante. C'est l'apparition de cette couleur qui repère "
             "l'équivalence."),
        Q(5, f"D'après l'équation, une mole de {SO2} réagit avec une mole de {I2}. À l'équivalence : "
             f"n({SO2}) = n({I2}), soit c<sub>1</sub>·V<sub>1</sub> = c<sub>2</sub>·V<sub>E</sub>."),
        F(r"c_1 = \dfrac{c_2\,V_E}{V_1} = \dfrac{5{,}00 \times 10^{-3} \times 11{,}6}{25{,}0} = "
          r"2{,}32 \times 10^{-3}\ \mathrm{mol \cdot L^{-1}}"),
        QC("Les deux volumes peuvent rester en millilitres, car seul leur rapport intervient. Cette relation n'est "
           "valable que parce que les nombres stœchiométriques des deux réactifs sont égaux à 1."),
        Q(6, f"C<sub>m</sub> = c<sub>1</sub>·M = 2,32 × 10<super>−3</super> × 64,1 = 0,149 g·L<super>−1</super>, "
             f"soit 149 {MGL}. C'est inférieur à la limite de 200 {MGL} : le vin est conforme."),
        Q(7, "La quantité de dioxyde de soufre à titrer est la même : il faut la même quantité de diiode, donc un "
             "volume deux fois plus petit d'une solution deux fois plus concentrée, V'<sub>E</sub> = 5,8 mL."),
        QC("Le titrage est moins précis : l'incertitude de lecture de la burette, 0,1 mL, représente 1,7 % de "
           "5,8 mL, contre 0,9 % de 11,6 mL. Un volume équivalent trop petit dégrade la précision relative ; on "
           "choisit la concentration de la solution titrante pour obtenir un volume équivalent d'une dizaine de "
           "millilitres au moins."),
    ])

    CO.append(heading("Corrigé de l'exercice 2",
                      "Titre massique et densité, dilution, titrage avec suivi pH-métrique et indicateur coloré") + [
        Q(1, "Un litre de déboucheur a une masse m = d × ρ<sub>eau</sub> × 1 L = 1,22 kg = 1220 g. Il contient "
             "20 % d'hydroxyde de sodium, soit 0,20 × 1220 = 244 g, c'est-à-dire n = 244 / 40,0 = 6,1 mol. Donc "
             f"c<sub>0</sub> = 6,1 {MOLL}. Prendre 1000 g pour la masse d'un litre, c'est oublier la densité."),
        Q(2, "Le facteur de dilution est le rapport du volume de la fiole au volume de la pipette : on prélève "
             "10,0 mL de déboucheur avec une pipette jaugée, on les verse dans une fiole jaugée de 1000,0 mL "
             "contenant déjà de l'eau distillée, on complète jusqu'au trait de jauge, on bouche et on homogénéise "
             "(ou 5,0 mL dans une fiole de 500,0 mL). L'hydroxyde de sodium concentré est corrosif : blouse, gants, "
             "lunettes de protection, et prélèvement avec une propipette."),
        Q(3, "Il faudrait autant d'ions oxonium que d'ions hydroxyde : V<sub>E</sub> = c<sub>0</sub>·V<sub>1</sub> / "
             "c<sub>A</sub> = 6,1 × 20,0 / 0,100 = 1220 mL, soit plus d'un litre : impossible avec une burette de "
             "25 mL. Après dilution au centième, le volume équivalent attendu est d'environ 12 mL."),
        Q(4, f"{H3O}(aq) + {HO}(aq) → 2 {H2O}(ℓ). C'est une réaction acide-base : le pH du mélange varie au cours "
             "des ajouts, et fortement au voisinage de l'équivalence."),
        Q(5, "Le bécher contient une base : le pH initial est élevé (12,4). On y verse un acide, qui consomme les "
             "ions hydroxyde : le pH diminue."),
        QC("Méthode de la dérivée : le volume équivalent est l'abscisse de l'extremum de la courbe dpH/dV, ici un "
           "minimum puisque le pH décroît. On lit V<sub>E</sub> = 12,0 mL. La méthode des tangentes donne le même "
           "résultat, et pH<sub>E</sub> = 7,0."),
        figure(ph_figure(drain, 12.0, 20, tangents=1.5), 8.0 * cm,
               "Méthode des tangentes : deux tangentes parallèles T<sub>1</sub> et T<sub>2</sub>, puis la droite D "
               "équidistante, qui coupe la courbe au point d'équivalence E."),
        Q(6, "À l'équivalence, n(HO<super>−</super>) initial = n(H<sub>3</sub>O<super>+</super>) versé, soit "
             "c<sub>1</sub>·V<sub>1</sub> = c<sub>A</sub>·V<sub>E</sub>, donc c<sub>1</sub> = 0,100 × 12,0 / 20,0 = "
             f"6,00 × 10<super>−2</super> {MOLL}. Le déboucheur est 100 fois plus concentré : c<sub>0</sub> = "
             f"6,00 {MOLL}. L'eau ajoutée pour immerger la sonde n'intervient pas : elle ne change pas la quantité "
             "d'ions hydroxyde."),
        Q(7, "Un litre de déboucheur contient 6,00 × 40,0 = 240 g d'hydroxyde de sodium pour une masse de 1220 g : "
             "le pourcentage massique vaut 240 / 1220 = 0,197, soit 19,7 %. Écart relatif : (20 − 19,7) / 20 = "
             "1,5 %. L'indication de l'étiquette est vérifiée."),
        Q(8, "Un indicateur convient si sa zone de virage contient le pH à l'équivalence, ici 7,0 : c'est le bleu de "
             "bromothymol (6,0 – 7,6). Le mélange, basique au départ, est bleu ; il devient jaune quand le pH "
             "chute à l'équivalence, en passant par le vert."),
    ])

    CO.append(heading("Corrigé de l'exercice 3",
                      "Titrage avec suivi conductimétrique, interprétation des pentes et pureté d'une poudre") + [
        Q(1, "On pèse 1,00 g de poudre dans une coupelle, on l'introduit dans une fiole jaugée de 100,0 mL avec un "
             "entonnoir, en rinçant la coupelle et l'entonnoir à l'eau distillée. On remplit la fiole aux deux "
             "tiers, on agite jusqu'à dissolution complète, on complète jusqu'au trait de jauge, on bouche et on "
             "homogénéise."),
        Q(2, f"{H3O}(aq) + {HO}(aq) → 2 {H2O}(ℓ). La réaction consomme des ions et la solution titrante en apporte "
             "d'autres : la conductivité du mélange évolue au cours des ajouts, ce qui permet un suivi "
             "conductimétrique."),
        Q(3, "Les réponses sont regroupées dans le tableau ci-dessous."),
        table([["", "<b>Avant l'équivalence</b>", "<b>Après l'équivalence</b>"],
               [f"{H3O}", "diminue (consommé)", "absent"],
               [f"{SULFM} (spectateur)", "constante", "constante"],
               [f"{NA} (spectateur)", "augmente", "augmente"],
               [f"{HO}", "absent (consommé dès qu'il est versé)", "augmente"]], 4.4 * cm, 5.6 * cm),
        Q(4, f"Avant l'équivalence, chaque ion {HO} versé consomme un ion {H3O} et s'accompagne d'un ion {NA} : "
             f"dans le bécher, un ion {H3O} (λ = 35,0) est remplacé par un ion {NA} (λ = 5,0), sept fois moins "
             "conducteur. La conductivité diminue : la pente est négative."),
        QC(f"Après l'équivalence, les ions {NA} et {HO} versés s'accumulent sans réagir : la conductivité augmente, "
           "la pente est positive. Les ions spectateurs ne réagissent pas, mais il faut les compter : ils "
           "participent à la conductivité."),
        Q(5, "Chaque ajout de solution titrante augmente le volume du mélange et dilue tous les ions. Avec un grand "
             "volume initial (210 mL), cette dilution est négligeable et les points s'alignent sur deux portions de "
             "droite. L'eau ne change pas la quantité d'acide dans le bécher : le volume équivalent n'est pas "
             "modifié."),
        Q(6, "On trace la droite qui modélise les points avant la rupture de pente, puis celle qui modélise les "
             "points après : le volume équivalent est l'abscisse de leur point d'intersection, V<sub>E</sub> = "
             "10,0 mL."),
        figure(sigma_figure(descaler, 10.0, 20, 200, solution=True), 7.0 * cm,
               "Détermination graphique du volume équivalent."),
        Q(7, f"À l'équivalence, n({H3O}) initial = n({HO}) versé = c<sub>B</sub>·V<sub>E</sub> = 0,100 × "
             "10,0 × 10<super>−3</super> = 1,00 × 10<super>−3</super> mol. L'acide sulfamique étant un acide fort, "
             f"c'est aussi la quantité d'acide sulfamique dans le prélèvement de 10,0 mL."),
        QC("La solution S a un volume de 100,0 mL, dix fois plus grand : la poudre contenait "
           "n = 1,00 × 10<super>−2</super> mol d'acide sulfamique, soit une masse n·M = 1,00 × 10<super>−2</super> "
           "× 97,1 = 0,971 g."),
        QC("Pourcentage massique : 0,971 / 1,00 = 0,971, soit 97,1 %. C'est supérieur à 95 % : l'indication est "
           "vérifiée. Oublier le facteur 10 entre le prélèvement et la solution S est l'erreur classique : elle "
           "donnerait 9,7 %."),
        Q(8, "Le bécher contient un acide fort et on y verse une base : la courbe pH = f(V) serait croissante, avec "
             "un pH initial faible, un saut de pH marqué à l'équivalence, pour V = 10,0 mL, puis un pH élevé."),
    ])

    CO.append(heading("Corrigé de l'exercice 4",
                      "Titrage pH-métrique d'un acide faible, méthode de la dérivée, composition du système et "
                      "programme Python") + [
        Q(1, "L'ibuprofène est très peu soluble dans l'eau : sans éthanol, une partie resterait à l'état solide et "
             "ne réagirait pas rapidement avec les ions hydroxyde. Le titrage ne porterait pas sur la totalité de "
             "l'ibuprofène."),
        Q(2, f"AH(aq) + {HO}(aq) → A<super>−</super>(aq) + {H2O}(ℓ). La réaction support d'un titrage doit être "
             "totale, rapide et unique : seul l'ibuprofène doit réagir avec les ions hydroxyde, ce que garantit "
             "l'énoncé pour les autres constituants."),
        Q(3, "Méthode de la dérivée : le volume équivalent est l'abscisse du maximum de la courbe dpH/dV, soit "
             "V<sub>E</sub> = 9,6 mL. On reporte cette abscisse sur la courbe de titrage : pH<sub>E</sub> ≈ 8,4."),
        Q(4, f"À l'équivalence, n(AH) initial = n({HO}) versé = c<sub>B</sub>·V<sub>E</sub> = 0,200 × "
             "9,6 × 10<super>−3</super> = 1,92 × 10<super>−3</super> mol."),
        QC("Masse : m = n·M = 1,92 × 10<super>−3</super> × 206 = 0,396 g, soit 396 mg. Écart relatif : "
           "(400 − 396) / 400 = 1,0 %. L'indication de la boîte est vérifiée. Comme on a titré la totalité du "
           "comprimé, aucun facteur de dilution n'intervient."),
        Q(5, "La zone de virage doit contenir pH<sub>E</sub> = 8,4 : c'est le cas de la phénolphtaléine "
             "(8,2 – 10,0), pas du bleu de bromothymol (6,0 – 7,6), qui virerait avant l'équivalence. Le pH à "
             "l'équivalence n'est pas 7 quand on titre un acide faible par une base forte."),
        Q(6, f"Pour V = 4,0 mL, avant l'équivalence : n({HO}) versé = 0,200 × 4,0 × 10<super>−3</super> = "
             f"8,0 × 10<super>−4</super> mol. {HO} est le réactif limitant, il est entièrement consommé : il reste "
             "1,92 − 0,80 = 1,12 mmol de AH et il s'est formé 0,80 mmol de A<super>−</super>."),
        table([["", "<b>AH</b>", "<b>HO<super>−</super></b>", "<b>A<super>−</super></b>",
                "<b>Na<super>+</super></b>"],
               ["V = 4,0 mL (en mmol)", "1,12", "0", "0,80", "0,80"],
               ["V = 12,0 mL (en mmol)", "0", "0,48", "1,92", "2,40"]], 4.4 * cm, 2.6 * cm),
        QC(f"Pour V = 12,0 mL, après l'équivalence : n({HO}) versé = 2,40 × 10<super>−3</super> mol. AH est le "
           f"réactif limitant : il a disparu, et il reste 2,40 − 1,92 = 0,48 mmol d'ions {HO}, ceux versés après "
           "l'équivalence. "
           f"Les ions {NA}, spectateurs, s'accumulent depuis le début : leur quantité est toujours "
           "c<sub>B</sub>·V."),
        Q(7, "Ligne 6 : n0 - cB * V. Ligne 7 : n0. Ligne 8 : cB * (V - VE)."),
        Q(8, f"La courbe 1 décroît jusqu'à s'annuler à l'équivalence : c'est AH, le réactif titré. La courbe 2 "
             "augmente puis reste constante après l'équivalence : c'est A<super>−</super>, qui ne se forme plus "
             f"quand il n'y a plus de AH. La courbe 3 est nulle jusqu'à l'équivalence puis augmente : c'est {HO}, "
             "limitant avant l'équivalence, en excès après."),
        QC("Vérification : pour V = 4,0 mL, on lit 1,12 mmol sur la courbe 1 et 0,80 mmol sur la courbe 2 ; pour "
           "V = 12,0 mL, 1,92 mmol sur la courbe 2 et 0,48 mmol sur la courbe 3."),
    ])

    CO.append(heading("Corrigé de l'exercice 5",
                      "Titrage conductimétrique d'un diacide, titre massique, incertitude et analyse critique") + [
        Q(1, "ρ = m / V = 11,9 / 10,0 = 1,19 g·mL<super>−1</super>, donc d = ρ / ρ<sub>eau</sub> = 1,19. D'après le "
             "tableau, cette densité correspond à une batterie chargée à 50 % environ. Le titrage va permettre de "
             "le vérifier."),
        Q(2, "On verse d'abord de l'eau distillée dans une fiole jaugée de 1000,0 mL. On prélève 10,0 mL "
             "d'électrolyte avec une pipette jaugée munie d'une propipette et on les verse dans la fiole. On "
             "complète jusqu'au trait de jauge avec de l'eau distillée, on bouche et on homogénéise."),
        QC("L'acide sulfurique concentré est corrosif et sa dilution dégage de la chaleur : blouse, gants, lunettes, "
           "et toujours verser l'acide dans l'eau, jamais l'inverse."),
        Q(3, f"{H3O}(aq) + {HO}(aq) → 2 {H2O}(ℓ). À l'équivalence, n({H3O}) initial = n({HO}) versé = "
             f"c<sub>B</sub>·V<sub>E</sub>. Or chaque molécule d'acide sulfurique a libéré deux ions {H3O} : "
             f"n({H3O}) = 2·n({H2SO4}). Donc n({H2SO4}) = c<sub>B</sub>·V<sub>E</sub> / 2."),
        Q(4, f"Avant l'équivalence, chaque ion {H3O} consommé (λ = 35,0) est remplacé par un ion {NA} (λ = 5,0) ; "
             f"les ions {SO4}, spectateurs, restent en quantité constante. La conductivité diminue. Après "
             f"l'équivalence, les ions {NA} et {HO} (λ = 19,9) s'accumulent : la conductivité augmente."),
        QC("Pour une même quantité de solution titrante versée, la variation est proportionnelle à 5,0 − 35,0 = "
           f"−30,0 {LAM_UNIT} avant l'équivalence, et à 5,0 + 19,9 = 24,9 {LAM_UNIT} après : la pente est plus "
           "forte, en valeur absolue, avant l'équivalence."),
        figure(sigma_figure(battery, 6.6, 14, 160, solution=True), 6.6 * cm,
               "Détermination graphique du volume équivalent."),
        Q(5, "Les deux droites se coupent en V<sub>E</sub> = 6,6 mL. Donc n(H<sub>2</sub>SO<sub>4</sub>) = "
             "0,100 × 6,6 × 10<super>−3</super> / 2 = 3,3 × 10<super>−4</super> mol dans les 10,0 mL de "
             f"S<sub>1</sub> prélevés. Donc c<sub>1</sub> = 3,30 × 10<super>−2</super> {MOLL}, et c<sub>0</sub> = 100 × "
             f"c<sub>1</sub> = 3,30 {MOLL}."),
        Q(6, "Un litre d'électrolyte a une masse de 1190 g et contient 3,30 × 98,1 = 324 g d'acide sulfurique : le "
             "pourcentage massique vaut 324 / 1190 = 0,272, soit 27,2 %. D'après le tableau, la batterie est "
             "chargée à 50 % environ, ce qui confirme l'indication de la densité : il faut la recharger."),
        Q(7, "Un litre d'électrolyte d'une batterie chargée à 50 % a une masse de 1190 g, dont 27 % d'acide "
             f"sulfurique : c<sub>réf</sub> = 0,27 × 1190 / 98,1 = 3,28 {MOLL}. De même, à 75 % : c<sub>réf</sub> = "
             f"0,32 × 1240 / 98,1 = 4,04 {MOLL}."),
        QC("u(c<sub>0</sub>) / c<sub>0</sub> = √(0,015<super>2</super> + 0,010<super>2</super> + "
             f"0,002<super>2</super>) = 0,018, donc u(c<sub>0</sub>) = 0,018 × 3,30 = 0,06 {MOLL} : "
             f"c<sub>0</sub> = 3,30 ± 0,06 {MOLL}. La lecture du volume équivalent est la première source "
             "d'incertitude."),
        QC("Compatibilité : |3,30 − 3,28| / 0,06 ≈ 0,3, inférieur à 2, donc le résultat est compatible avec une "
           "batterie chargée à 50 % ; |3,30 − 4,04| / 0,06 ≈ 12, donc il est incompatible avec une batterie "
           "chargée à 75 %."),
        Q(8, f"En oubliant le nombre stœchiométrique 2, l'élève trouve c<sub>0</sub> = 6,6 {MOLL}, le double de la "
             "valeur correcte, donc un pourcentage massique de 54 %. Or l'électrolyte d'une batterie complètement "
             "chargée ne dépasse pas 37 % : le résultat est impossible, et il contredit la densité mesurée. "
             "Confronter un résultat à une valeur de référence permet de repérer ce type d'erreur."),
        Q(9, f"Batterie chargée à 100 % : c<sub>0</sub> = 0,37 × 1280 / 98,1 = 4,83 {MOLL}, donc c<sub>1</sub> = "
             f"4,83 × 10<super>−2</super> {MOLL}. Alors V<sub>E</sub> = 2·c<sub>1</sub>·V<sub>1</sub> / "
             "c<sub>B</sub> = 2 × 4,83 × 10<super>−2</super> × 10,0 / 0,100 = 9,7 mL."),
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
