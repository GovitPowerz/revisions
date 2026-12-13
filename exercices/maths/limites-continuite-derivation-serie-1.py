# Builds the PDF of the same name next to this file:
#   uv run --with reportlab --with matplotlib python exercices/maths/limites-continuite-derivation-serie-1.py
import io
import re
import os
import numpy as np

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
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
                                Paragraph, Spacer, Table, TableStyle, XPreformatted)
from reportlab.platypus.flowables import HRFlowable

OUT = os.path.splitext(os.path.abspath(__file__))[0] + ".pdf"
TITLE = "Limites, continuité et dérivation"
LEVEL = "Terminale, spécialité maths"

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


def nb(s):
    """Interval or short formula kept on one line."""
    return s.replace(" ", " ")


def bullet(text):
    return Paragraph(fr(text), S["bul"], bulletText="•")


def vartable(name, xs, vals, signs=None, dname=None, zeros=(), bars=(), step=1.6):
    """Variation table. vals[i] is (label, level), or a pair of them on each side of a forbidden value;
    level is "t", "m" or "b". Labels are mathtext."""
    n, x0, hx = len(xs), 1.5, 0.8
    X = [x0 + 0.6 + i * step for i in range(n)]
    W = X[-1] + 0.6
    hs = hx if signs else 0
    hv = 1.9
    H = hx + hs + hv
    fig = plt.figure(figsize=(W * 0.5, H * 0.5))
    ax = fig.add_axes([0.005, 0.01, 0.99, 0.98])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    line = lambda xx, yy, c=GREY_HEX: ax.plot(xx, yy, color=c, lw=0.8, clip_on=False)
    line([0, W, W, 0, 0], [0, 0, H, H, 0])
    line([x0, x0], [0, H])
    line([0, W], [H - hx, H - hx])
    text = lambda x, y, s, ha="center": ax.text(x, y, f"${s}$", ha=ha, va="center", fontsize=10, color=NAVY_HEX)
    text(x0 / 2, H - hx / 2, "x")
    for xi, lab in zip(X, xs):
        text(xi, H - hx / 2, lab)
    if signs:
        line([0, W], [hv, hv])
        text(x0 / 2, hv + hs / 2, dname)
        for i, s in enumerate(signs):
            text((X[i] + X[i + 1]) / 2, hv + hs / 2, s)
        for i in zeros:
            text(X[i], hv + hs / 2, "0")
    text(x0 / 2, hv / 2, name)
    for i in bars:
        for dx in (-0.04, 0.04):
            line([X[i] + dx, X[i] + dx], [0, hv + hs], NAVY_HEX)
    Y = {"t": hv - 0.32, "m": hv / 2, "b": 0.32}
    width = lambda s: 0.2 * len(s.replace(r"\infty", "8").replace("{,}", ","))
    ends = []
    for i, v in enumerate(vals):
        if isinstance(v[0], tuple):
            (l, ll), (r, rl) = v
            text(X[i] - 0.12, Y[ll], l, "right")
            text(X[i] + 0.12, Y[rl], r, "left")
            ends.append(((X[i] - 0.24 - width(l), Y[ll]), (X[i] + 0.24 + width(r), Y[rl])))
        else:
            lab, lev = v
            text(X[i], Y[lev], lab)
            w = width(lab) / 2 + 0.14
            ends.append(((X[i] - w, Y[lev]), (X[i] + w, Y[lev])))
    for i in range(n - 1):
        ax.annotate("", xy=ends[i + 1][0], xytext=ends[i][1],
                    arrowprops=dict(arrowstyle="->", color=NAVY_HEX, lw=0.9, shrinkA=0, shrinkB=0, mutation_scale=9))
    im = img(png(fig), dpi=220)
    im.spaceBefore, im.spaceAfter = 2, 8
    return im


def curve_axes(w, h, xlim, ylim):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.axhline(0, color=GREY_HEX, lw=0.8)
    ax.axvline(0, color=GREY_HEX, lw=0.8)
    ax.grid(color="#dfe4ee", lw=0.6)
    ax.set_axisbelow(True)
    ax.xaxis.set_major_formatter(FuncFormatter(comma))
    ax.yaxis.set_major_formatter(FuncFormatter(comma))
    ax.tick_params(labelsize=7.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    return fig, ax


def fig_rational():
    fig, ax = curve_axes(5.6, 3.3, (-8, 10), (-5, 7))
    for a, b in [(-8, -2.02), (-1.98, 1.98), (2.02, 10)]:
        x = np.linspace(a, b, 600)
        ax.plot(x, (x - 1) ** 2 / (x ** 2 - 4), color=BLUE_HEX, lw=1.4)
    for v in (-2, 2):
        ax.axvline(v, color=PINK_HEX, lw=0.9, ls="--")
    ax.axhline(1, color=PINK_HEX, lw=0.9, ls="--")
    ax.plot([1, 4, 2.5], [0, 0.75, 1], "o", color=NAVY_HEX, ms=3)
    ax.set_xticks(range(-8, 11, 2))
    ax.text(9.9, 1.25, "y = 1", color=PINK_HEX, fontsize=8, ha="right")
    ax.text(-2.9, 6.1, "x = −2", color=PINK_HEX, fontsize=8, ha="right")
    ax.text(2.2, -4.6, "x = 2", color=PINK_HEX, fontsize=8)
    return fig


def fig_aux():
    fig, ax = curve_axes(5.2, 3.4, (-1.6, 5), (-3, 6.5))
    x = np.linspace(-1.6, 5, 500)
    ax.plot(x, x + 1, color=GREY_HEX, lw=1, ls="--")
    ax.plot(x, 2 * x + 1, color=PINK_HEX, lw=1)
    ax.plot(x, x + 1 + x * np.exp(-x), color=BLUE_HEX, lw=1.4)
    ax.plot([0, 1, -0.401], [1, 2 + np.exp(-1), 0], "o", color=NAVY_HEX, ms=3)
    ax.text(-0.12, 1.25, "A", fontsize=8.5, color=NAVY_HEX, ha="right")
    ax.text(0.95, 2.75, "B", fontsize=8.5, color=NAVY_HEX, ha="right")
    ax.text(-0.5, 0.25, "α", fontsize=8.5, color=NAVY_HEX, ha="right")
    ax.text(4.55, 4.75, "d", fontsize=8.5, color=GREY_HEX)
    ax.text(2.2, 6.0, "T", fontsize=8.5, color=PINK_HEX)
    ax.text(3.1, 4.75, "C", fontsize=8.5, color=BLUE_HEX)
    return fig


def fig_slide(other=False):
    fig, ax = curve_axes(5.4, 2.3 if other else 3.0, (0, 3.2 if other else 5.2), (0, 3.3))
    x1 = np.linspace(0, 1, 100)
    x2 = np.linspace(1, 5.2, 400)
    ax.plot(x1, 3 - x1 ** 2, color=BLUE_HEX, lw=1.6, clip_on=False)
    ax.plot(x2, 2 * np.exp(1 - x2), color=BLUE_HEX if other else PINK_HEX, lw=1.6)
    if other:
        ax.plot(x2, 2 / x2 ** 2, color=PINK_HEX, lw=1.4, ls="--")
        ax.plot([0.55, 1.75], [2.9, 0.5], color=GREY_HEX, lw=0.8, ls=":")
        ax.text(2.2, 0.72, "f", fontsize=9, color=BLUE_HEX)
        ax.text(1.12, 0.8, "g", fontsize=9, color=PINK_HEX)
    else:
        ax.text(0.8, 2.75, "arc de parabole", fontsize=8, color=BLUE_HEX)
        ax.text(2.1, 0.9, "arc d'exponentielle", fontsize=8, color=PINK_HEX)
    ax.plot([1], [2], "o", color=NAVY_HEX, ms=3.5)
    ax.text(1.08, 2.08, "A", fontsize=9, color=NAVY_HEX)
    if not other:
        ax.set_aspect("equal")
    ax.set_xlabel("x (m)", fontsize=8)
    ax.set_ylabel("hauteur (m)", fontsize=8)
    return fig


INF_M, INF_P = r"-\infty", r"+\infty"


def content():
    # ---------------------------------------------------------------- statements

    EX = []

    EX.append(heading("Exercice 1. Une fonction rationnelle",
                      "Limites en l'infini et en un point, termes dominants, asymptotes, dérivée d'un quotient, "
                      "variations, composition") + [
        P(f"On considère la fonction f définie sur D = {nb(']−∞ ; −2[ ∪ ]−2 ; 2[ ∪ ]2 ; +∞[')} par :"),
        F(r"f(x) = \dfrac{(x - 1)^2}{x^2 - 4}"),
        P("On note C sa courbe représentative dans un repère orthogonal."),
        P("Partie A. Limites et asymptotes", "part"),
        Q(1, "Développer (x − 1)<super>2</super>, puis déterminer la limite de f en +∞ et en −∞ en mettant en "
             "facteur les termes de plus haut degré. Interpréter graphiquement."),
        Q(2, "Étudier le signe de x<super>2</super> − 4 selon les valeurs de x."),
        Q(3, "Déterminer les limites de f en 2, à gauche et à droite, puis en −2, à gauche et à droite. Interpréter "
             "graphiquement."),
        P("Partie B. Variations et position de la courbe", "part"),
        Q(4, "Montrer que, pour tout x de D :"),
        F(r"f′(x) = \dfrac{2(x - 1)(x - 4)}{(x^2 - 4)^2}"),
        Q(5, "Étudier le signe de f′(x) et dresser le tableau de variations complet de f sur D."),
        Q(6, "a. Montrer que, pour tout x de D :"),
        F(r"f(x) - 1 = \dfrac{5 - 2x}{x^2 - 4}"),
        QC("b. Étudier la position de C par rapport à la droite Δ d'équation y = 1."),
        Q(7, "a. À l'aide du tableau de variations, déterminer le nombre de solutions de l'équation f(x) = 2."),
        QC("b. Retrouver ce résultat en résolvant cette équation."),
        P("Partie C. Une fonction composée", "part"),
        P("On considère la fonction h définie sur D par h(x) = e<super>f(x)</super>."),
        Q(8, "a. Déterminer la limite de h en +∞, puis les limites de h en 2, à gauche et à droite."),
        QC("b. La droite d'équation x = 2 est-elle asymptote à la courbe de h ?"),
        QC("c. Exprimer h′(x) en fonction de f′(x) et de f(x). En déduire que h a le même sens de variation que f "
           "sur chaque intervalle de D."),
    ])

    EX.append(heading("Exercice 2. Une fonction auxiliaire",
                      "Fonction exponentielle, croissances comparées, signe d'une dérivée, tangentes, théorème des "
                      "valeurs intermédiaires") + [
        P("Partie A. Étude d'une fonction auxiliaire", "part"),
        P("On considère la fonction g définie sur ℝ par g(x) = e<super>x</super> − x + 1."),
        Q(1, "Déterminer la limite de g en −∞."),
        Q(2, f"Vérifier que, pour tout {nb('x &gt; 0')} :"),
        F(r"g(x) = x\left(\dfrac{e^x}{x} - 1 + \dfrac{1}{x}\right)"),
        QC("En déduire la limite de g en +∞."),
        Q(3, "Calculer g′(x) et dresser le tableau de variations de g."),
        Q(4, "En déduire que, pour tout réel x, g(x) &gt; 0."),
        P("Partie B. Étude de la fonction f", "part"),
        P("On considère la fonction f définie sur ℝ par f(x) = x + 1 + x e<super>−x</super>. On note C sa courbe "
          "représentative dans un repère orthogonal et d la droite d'équation y = x + 1."),
        Q(5, "a. Déterminer la limite de f en −∞."),
        QC("b. Vérifier que, pour tout réel x, x e<super>−x</super> = x / e<super>x</super>. En déduire la limite "
           "de f en +∞."),
        Q(6, "Montrer que, pour tout réel x, f′(x) = e<super>−x</super> × g(x). En déduire le sens de variation "
             "de f sur\u00a0ℝ."),
        Q(7, "Étudier la position de C par rapport à la droite d. Déterminer la limite de f(x) − (x + 1) en +∞ et "
             "interpréter graphiquement."),
        Q(8, "a. Déterminer une équation de la tangente T à C au point A d'abscisse 0."),
        QC("b. Existe-t-il un point de C en lequel la tangente est parallèle à la droite d ?"),
        Q(9, "a. Montrer que l'équation f(x) = 0 admet une unique solution α sur ℝ, puis que " + nb("−1 &lt; α &lt; 0.")),
        QC("b. À l'aide de la calculatrice, donner un encadrement de α d'amplitude 10<super>−2</super>."),
        QC("c. En déduire le signe de f(x) selon les valeurs de x."),
    ])

    EX.append(heading("Exercice 3. Le profil d'un toboggan",
                      "Taux d'accroissement, nombre dérivé, continuité et dérivabilité en un point, théorème des "
                      "valeurs intermédiaires") + [
        P("Partie A. Trois limites", "part"),
        P("On rappelle qu'une fonction u est dérivable en a lorsque son taux d'accroissement entre a et a + h admet "
          "une limite finie quand h tend vers 0. Cette limite est le nombre dérivé de u en a :"),
        F(r"u′(a) = \lim_{h \to 0} \dfrac{u(a + h) - u(a)}{h}"),
        Q(1, "En appliquant cette définition à la fonction exponentielle en 0, montrer que :"),
        F(r"\lim_{h \to 0} \dfrac{e^h - 1}{h} = 1"),
        Q(2, "En posant X = −h, en déduire la limite, quand h tend vers 0, de :"),
        F(r"\dfrac{e^{-h} - 1}{h}"),
        Q(3, f"Soit u la fonction définie sur {nb('[−3 ; +∞[')} par u(x) = √(x + 3). Calculer u′(x) pour "
             + nb("x &gt; −3") + ", puis déterminer :"),
        F(r"\lim_{x \to 1} \dfrac{\sqrt{x + 3} - 2}{x - 1}"),
        PageBreak(),
        P("Partie B. Le toboggan", "part"),
        P("Un fabricant de jeux de plein air dessine le profil d'un toboggan. Dans un repère orthonormé d'unité "
          "1 m, le sol est l'axe des abscisses et le profil est la courbe de la fonction f définie sur "
          f"{nb('[0 ; +∞[')} par :"),
        bullet(f"f(x) = 3 − x<super>2</super> si {nb('0 ≤ x ≤ 1')} ;"),
        bullet(f"f(x) = a e<super>1−x</super> si {nb('x &gt; 1')}, où a est un nombre réel."),
        Spacer(1, 6),
        figure(fig_slide(), 10.5 * cm,"Figure 1. Allure du profil souhaité : les deux arcs se rejoignent au "
                                       "point A d'abscisse 1."),
        Q(4, "Calculer f(1), puis déterminer les limites de f en 1 à gauche et à droite. Pour quelle valeur de a "
             "la fonction f est-elle continue en 1 ?"),
        P(f"Dans toute la suite, a = 2. Pour {nb('h ≥ −1')} et {nb('h ≠ 0')}, on note τ(h) le taux "
          "d'accroissement de f entre 1 et 1 + h :"),
        F(r"\tau(h) = \dfrac{f(1 + h) - f(1)}{h}"),
        Q(5, f"a. Montrer que, pour {nb('−1 ≤ h &lt; 0')}, τ(h) = −2 − h. En déduire la limite de τ(h) quand h "
             "tend vers 0 par valeurs négatives."),
        QC(f"b. Exprimer τ(h) pour {nb('h &gt; 0')}. À l'aide de la partie A, en déduire la limite de τ(h) quand h "
           "tend vers 0 par valeurs positives."),
        QC("c. La fonction f est-elle dérivable en 1 ? Qu'est-ce que cela signifie pour le toboggan ?"),
        Q(6, f"Étudier le sens de variation de f sur {nb('[0 ; +∞[')} et déterminer sa limite en +∞. Interpréter "
             "cette limite pour le toboggan."),
        Q(7, f"Montrer que, pour tout {nb('x ≥ 0')}, {nb('−2 ≤ f′(x) ≤ 0')}. En quel point le toboggan est-il le "
             "plus raide ?"),
        Q(8, "Le toboggan s'arrête au point où sa hauteur vaut 0,1 m. Montrer que l'équation " + nb("f(x) = 0,1")
             + f" admet une unique solution α sur {nb('[1 ; +∞[')} et donner un encadrement de α d'amplitude "
             "10<super>−2</super>."),
        Q(9, "Un autre projet garde le même arc de parabole mais remplace le second arc : on note g la fonction "
             f"définie sur {nb('[0 ; +∞[')} par g(x) = 3 − x<super>2</super> si {nb('0 ≤ x ≤ 1')} et "
             f"{nb('g(x) = 2 / x<super>2</super>')} si {nb('x &gt; 1')}. Montrer que g est continue en 1 mais "
             "n'est pas dérivable en 1. Quel défaut présente ce toboggan ?"),
    ])

    # ---------------------------------------------------------------- corrections

    CO = []
    et = r" \quad \mathrm{et} \quad "

    CO.append(heading("Corrigé de l'exercice 1", "Limites en l'infini et en un point, termes dominants, "
                                                 "asymptotes, dérivée d'un quotient, variations, composition") + [
        Q(1, "(x − 1)<super>2</super> = x<super>2</super> − 2x + 1. Pour x ≠ 0, on met x<super>2</super> en "
             "facteur au numérateur et au dénominateur :"),
        F(r"f(x) = \dfrac{x^2\left(1 - \frac{2}{x} + \frac{1}{x^2}\right)}{x^2\left(1 - \frac{4}{x^2}\right)} "
          r"= \dfrac{1 - \frac{2}{x} + \frac{1}{x^2}}{1 - \frac{4}{x^2}}"),
        QC("Quand x tend vers +∞ ou vers −∞, 2/x, 1/x<super>2</super> et 4/x<super>2</super> tendent vers 0 : le "
           "numérateur et le dénominateur tendent vers 1. Par quotient :"),
        F(r"\lim_{x \to +\infty} f(x) = 1" + et + r"\lim_{x \to -\infty} f(x) = 1"),
        QC("La droite d'équation y = 1 est asymptote horizontale à C en +∞ et en −∞. « ∞ / ∞ » est une forme "
           "indéterminée : on ne conclut pas sans factoriser. La règle du quotient des termes dominants, ici "
           "x<super>2</super> / x<super>2</super> = 1, ne vaut qu'en +∞ et en −∞, jamais en un réel."),
        Q(2, "x<super>2</super> − 4 = (x − 2)(x + 2) est un trinôme de racines −2 et 2, dont le coefficient de "
             "x<super>2</super> est positif. Il est strictement positif sur "
             f"{nb(']−∞ ; −2[')} et sur {nb(']2 ; +∞[')}, strictement négatif sur {nb(']−2 ; 2[')}."),
        Q(3, "Quand x tend vers 2, le numérateur (x − 1)<super>2</super> tend vers 1, strictement positif, et le "
             "dénominateur tend vers 0 : la limite est infinie, et son signe est celui du dénominateur. Or "
             f"x<super>2</super> − 4 est positif pour {nb('x &gt; 2')} et négatif pour {nb('x &lt; 2')} proche "
             "de 2. Donc :"),
        F(r"\lim_{x \to 2,\ x > 2} f(x) = +\infty" + et + r"\lim_{x \to 2,\ x < 2} f(x) = -\infty"),
        QC("Quand x tend vers −2, le numérateur tend vers (−3)<super>2</super> = 9, strictement positif. Le "
           f"dénominateur est positif pour {nb('x &lt; −2')} et négatif pour {nb('x &gt; −2')} proche de −2. "
           "Donc :"),
        F(r"\lim_{x \to -2,\ x < -2} f(x) = +\infty" + et + r"\lim_{x \to -2,\ x > -2} f(x) = -\infty"),
        QC("Les droites d'équations x = 2 et x = −2 sont asymptotes verticales à C. Écrire «\u00a01/0\u00a0=\u00a0∞\u00a0» sans "
           "étudier le signe du dénominateur est l'erreur classique."),
        Q(4, "Avec u(x) = (x − 1)<super>2</super>, v(x) = x<super>2</super> − 4, u′(x) = 2(x − 1) et "
             "v′(x) = 2x :"),
        F(r"f′(x) = \dfrac{2(x - 1)(x^2 - 4) - (x - 1)^2 \times 2x}{(x^2 - 4)^2} "
          r"= \dfrac{2(x - 1)\left[(x^2 - 4) - x(x - 1)\right]}{(x^2 - 4)^2} = \dfrac{2(x - 1)(x - 4)}{(x^2 - 4)^2}"),
        QC("car (x<super>2</super> − 4) − x(x − 1) = x − 4. Mettre 2(x − 1) en facteur évite de développer un "
           "polynôme de degré 3 et donne directement une forme dont on sait étudier le signe."),
        Q(5, "Sur D, (x<super>2</super> − 4)<super>2</super> &gt; 0 : f′(x) a le signe de (x − 1)(x − 4), trinôme "
             "de racines 1 et 4, positif à l'extérieur des racines et négatif entre. De plus f(1) = 0 et "
             "f(4) = 9/12 = 0,75. Avec les limites des questions 1 et 3 :"),
        vartable("f(x)", [INF_M, "-2", "1", "2", "4", INF_P],
                 [("1", "b"), ((INF_P, "t"), (INF_M, "b")), ("0", "t"), ((INF_M, "b"), (INF_P, "t")),
                  ("0{,}75", "b"), ("1", "t")],
                 signs=["+", "+", "-", "-", "+"], dname="f′(x)", zeros=(2, 4), bars=(1, 3)),
        Q(6, "a. On réduit au même dénominateur :"),
        F(r"f(x) - 1 = \dfrac{(x - 1)^2 - (x^2 - 4)}{x^2 - 4} = \dfrac{x^2 - 2x + 1 - x^2 + 4}{x^2 - 4} "
          r"= \dfrac{5 - 2x}{x^2 - 4}"),
        QC(f"b. 5 − 2x est positif pour {nb('x &lt; 2,5')} et négatif pour {nb('x &gt; 2,5')} ; le signe de "
           f"x<super>2</super> − 4 est connu (question 2). Sur {nb(']−∞ ; −2[')} et sur {nb(']2 ; 2,5[')}, "
           f"{nb('f(x) − 1 &gt; 0')} : C est au-dessus de Δ. Sur {nb(']−2 ; 2[')} et sur {nb(']2,5 ; +∞[')}, "
           f"{nb('f(x) − 1 &lt; 0')} : C est en dessous de Δ. C coupe Δ au point de coordonnées "
           f"{nb('(2,5 ; 1)')} : une courbe peut couper son asymptote."),
        figure(fig_rational(), 12 * cm, "Courbe C, ses trois asymptotes et les points d'abscisses 1, 4 et 2,5."),
        Q(7, f"a. Sur {nb(']−∞ ; −2[')}, f est continue et strictement croissante, et prend toutes les valeurs de "
             f"{nb(']1 ; +∞[')} : l'équation {nb('f(x) = 2')} y a une solution, et une seule. Sur "
             f"{nb(']2 ; 4]')}, f est continue et strictement décroissante, et prend toutes les valeurs de "
             f"{nb('[0,75 ; +∞[')} : une solution, et une seule. Sur {nb(']−2 ; 2[')}, {nb('f(x) ≤ 0')}, et sur "
             f"{nb('[4 ; +∞[')}, {nb('f(x) &lt; 1')} : aucune solution. L'équation {nb('f(x) = 2')} a donc "
             "exactement deux solutions."),
        QC(f"b. Pour x dans D, {nb('f(x) = 2')} ⟺ (x − 1)<super>2</super> = 2(x<super>2</super> − 4) ⟺ "
           "x<super>2</super> + 2x − 9 = 0. Le discriminant vaut 4 + 36 = 40 &gt; 0 : les solutions sont "
           f"{nb('−1 − √10 ≈ −4,16')} et {nb('−1 + √10 ≈ 2,16')}. Elles appartiennent bien à D, l'une à "
           f"{nb(']−∞ ; −2[')} et l'autre à {nb(']2 ; 4]')}."),
        PageBreak(),
        Q(8, "a. On pose X = f(x) et on compose les limites :"),
        QC("• en +∞, f(x) tend vers 1, et e<super>X</super> tend vers e quand X tend vers 1 ;"),
        QC("• en 2 à gauche, f(x) tend vers −∞, et e<super>X</super> tend vers 0 quand X tend vers −∞ ;"),
        QC("• en 2 à droite, f(x) tend vers +∞, et e<super>X</super> tend vers +∞ quand X tend vers +∞. Donc :"),
        F(r"\lim_{x \to +\infty} h(x) = e \qquad \lim_{x \to 2,\ x < 2} h(x) = 0 \qquad "
          r"\lim_{x \to 2,\ x > 2} h(x) = +\infty"),
        QC("b. Oui : il suffit qu'une des deux limites en 2, à gauche ou à droite, soit infinie. Ici, la courbe "
           "de h longe la droite d'équation x = 2 du côté droit seulement ; du côté gauche, elle se rapproche du "
           f"point de coordonnées {nb('(2 ; 0)')}."),
        QC("c. h = e<super>u</super> avec u = f, donc h′ = u′ e<super>u</super> : h′(x) = f′(x) × "
           "e<super>f(x)</super>. Comme e<super>f(x)</super> &gt; 0, h′(x) a le signe de f′(x) : h a les mêmes "
           "variations que f. L'erreur classique est d'oublier le facteur u′ et d'écrire h′ = e<super>u</super>."),
    ])

    CO.append(heading("Corrigé de l'exercice 2", "Fonction exponentielle, croissances comparées, signe d'une "
                                                 "dérivée, tangentes, théorème des valeurs intermédiaires") + [
        Q(1, "Quand x tend vers −∞, e<super>x</super> tend vers 0 et −x + 1 tend vers +∞. Par somme, g(x) tend "
             "vers +∞ en −∞. Il n'y a pas de forme indéterminée ici."),
        Q(2, f"Pour {nb('x &gt; 0')}, en développant : x × e<super>x</super>/x − x × 1 + x × 1/x = "
             f"{nb('e<super>x</super> − x + 1 = g(x).')}"),
        QC("En +∞, 1/x tend vers 0 et, par croissances comparées :"),
        F(r"\lim_{x \to +\infty} \dfrac{e^x}{x} = +\infty"),
        QC("La parenthèse tend donc vers +∞. Par produit avec x, g(x) tend vers +∞ en +∞."),
        QC("En +∞, e<super>x</super> − x est une forme indéterminée « ∞ − ∞ » : la factorisation par x fait "
           "apparaître le quotient e<super>x</super>/x, que les croissances comparées permettent de traiter."),
        Q(3, "g′(x) = e<super>x</super> − 1. Comme la fonction exponentielle est strictement croissante, "
             f"{nb('e<super>x</super> − 1 ≥ 0')} ⟺ {nb('e<super>x</super> ≥ e<super>0</super>')} ⟺ "
             f"{nb('x ≥ 0')}. De plus g(0) = 1 − 0 + 1 = 2. D'où le tableau :"),
        vartable("g(x)", [INF_M, "0", INF_P], [(INF_P, "t"), ("2", "b"), (INF_P, "t")], signs=["-", "+"],
                 dname="g′(x)", zeros=(1,), step=2.6),
        Q(4, f"D'après le tableau, g admet un minimum en 0, égal à 2. Pour tout réel x, {nb('g(x) ≥ 2')}, donc "
             f"{nb('g(x) &gt; 0.')}"),
        Q(5, "a. Quand x tend vers −∞, −x tend vers +∞, donc par composition e<super>−x</super> tend vers +∞. "
             "Comme x tend vers −∞, par produit x e<super>−x</super> tend vers −∞. Enfin x + 1 tend vers −∞. "
             "Par somme, f(x) tend vers −∞ en −∞."),
        QC("b. e<super>−x</super> = 1 / e<super>x</super>, donc x e<super>−x</super> = x / e<super>x</super>. Par "
           "croissances comparées, e<super>x</super>/x tend vers +∞ en +∞, donc son inverse tend vers 0 :"),
        F(r"\lim_{x \to +\infty} x\,e^{-x} = \lim_{x \to +\infty} \dfrac{x}{e^x} = 0"),
        QC("Comme x + 1 tend vers +∞, par somme f(x) tend vers +∞ en +∞. Sans cette réécriture, "
           "x e<super>−x</super> est en +∞ une forme indéterminée « ∞ × 0 »."),
        Q(6, "On dérive x e<super>−x</super> comme un produit, avec (e<super>−x</super>)′ = −e<super>−x</super> : "
             f"{nb('f′(x) = 1 + e<super>−x</super> − x e<super>−x</super>.')} Par ailleurs, "
             "e<super>−x</super> × g(x) = e<super>−x</super> × e<super>x</super> − x e<super>−x</super> + "
             f"e<super>−x</super> = {nb('1 − x e<super>−x</super> + e<super>−x</super>.')} Les deux "
             "expressions sont égales."),
        QC(f"Pour tout réel x, {nb('e<super>−x</super> &gt; 0')} et {nb('g(x) &gt; 0')} (partie A), donc "
           f"{nb('f′(x) &gt; 0')} : f est strictement croissante sur ℝ. L'erreur classique est d'oublier le "
           "signe − en dérivant e<super>−x</super>."),
        Q(7, f"{nb('f(x) − (x + 1) = x e<super>−x</super>')}, qui a le signe de x puisque "
             f"{nb('e<super>−x</super> &gt; 0')}. Sur {nb(']−∞ ; 0[')}, C est en dessous de d ; sur {nb(']0 ; +∞[')}, "
             f"C est au-dessus de d ; C et d se coupent au point {nb('A(0 ; 1)')}."),
        QC("D'après la question 5b, f(x) − (x + 1) = x e<super>−x</super> tend vers 0 en +∞ : l'écart vertical "
           "entre C et d tend vers 0. En +∞, la courbe C se rapproche de la droite d autant que l'on veut, en "
           "restant au-dessus."),
        Q(8, "a. f(0) = 1 et f′(0) = e<super>0</super> × g(0) = 2. T a pour équation "
             f"{nb('y = f′(0)(x − 0) + f(0)')}, soit {nb('y = 2x + 1')}."),
        QC("b. La droite d a pour coefficient directeur 1. On cherche x tel que f′(x) = 1 : "
           f"{nb('1 + (1 − x)e<super>−x</super> = 1')} ⟺ {nb('(1 − x)e<super>−x</super> = 0')} ⟺ "
           f"{nb('x = 1')}, car {nb('e<super>−x</super> ≠ 0')}. Il existe un seul point : B, d'abscisse 1 et "
           f"d'ordonnée {nb('f(1) = 2 + e<super>−1</super> ≈ 2,37')}."),
        figure(fig_aux(), 11 * cm, "Courbe C, droite d (en pointillés) et tangente T au point A."),
        Q(9, "a. f est continue (car dérivable) et strictement croissante sur ℝ ; f(x) tend vers −∞ en −∞ et "
             "vers +∞ en +∞ (question 5). D'après le corollaire du théorème des valeurs intermédiaires, "
             f"l'équation {nb('f(x) = 0')} admet une unique solution α sur ℝ. Comme "
             f"{nb('f(−1) = −e ≈ −2,72 &lt; 0')} et {nb('f(0) = 1 &gt; 0')}, on a {nb('−1 &lt; α &lt; 0')}."),
        QC("Les trois hypothèses sont à citer : continuité, stricte monotonie, et 0 compris entre les limites. "
           "Sans la stricte monotonie, on obtient l'existence d'une solution, mais pas son unicité."),
        QC(f"b. À la calculatrice, avec un pas de 0,01 : {nb('f(−0,41) ≈ −0,028 &lt; 0')} et "
           f"{nb('f(−0,40) ≈ 0,003 &gt; 0')}. Donc {nb('−0,41 &lt; α &lt; −0,40')}."),
        QC(f"c. f est strictement croissante et f(α) = 0 : {nb('f(x) &lt; 0')} sur {nb(']−∞ ; α[')} et "
           f"{nb('f(x) &gt; 0')} sur {nb(']α ; +∞[')}."),
    ])

    CO.append(heading("Corrigé de l'exercice 3", "Taux d'accroissement, nombre dérivé, continuité et "
                                                 "dérivabilité en un point, théorème des valeurs "
                                                 "intermédiaires") + [
        Q(1, "La fonction exponentielle est dérivable en 0 et son nombre dérivé en 0 vaut e<super>0</super> = 1. "
             "Son taux d'accroissement entre 0 et h est (e<super>0+h</super> − e<super>0</super>) / h = "
             "(e<super>h</super> − 1) / h. Par définition du nombre dérivé, ce quotient tend vers 1 quand h tend "
             "vers 0."),
        QC("Cette limite est une forme indéterminée « 0 / 0 » : reconnaître un taux d'accroissement est la "
           "méthode pour la lever."),
        Q(2, "Avec X = −h, on a h = −X, donc :"),
        F(r"\dfrac{e^{-h} - 1}{h} = \dfrac{e^X - 1}{-X} = -\,\dfrac{e^X - 1}{X}"),
        QC("Quand h tend vers 0, X tend vers 0 et (e<super>X</super> − 1) / X tend vers 1 (question 1). Par "
           "composition, (e<super>−h</super> − 1) / h tend vers −1 quand h tend vers 0. On retrouve le nombre "
           "dérivé en 0 de la fonction qui à x associe e<super>−x</super>, de dérivée −e<super>−x</super>."),
        Q(3, f"u = √v avec v(x) = x + 3 et v′(x) = 1, donc u′ = v′ / (2√v). Pour {nb('x &gt; −3')} :"),
        F(r"u′(x) = \dfrac{1}{2\sqrt{x + 3}}"),
        QC("Comme u(1) = √4 = 2, le quotient (√(x + 3) − 2) / (x − 1) est le taux d'accroissement de u entre 1 "
           f"et x. Sa limite quand x tend vers 1 est {nb('u′(1) = 1 / (2 × 2) = 1/4')}."),
        Q(4, "f(1) = 3 − 1<super>2</super> = 2. À gauche de 1, f(x) = 3 − x<super>2</super>, qui tend vers 2 "
             "quand x tend vers 1. À droite de 1, f(x) = a e<super>1−x</super>, qui tend vers "
             f"{nb('a e<super>0</super> = a')}."),
        QC("f est continue en 1 si et seulement si ces deux limites sont égales à f(1), c'est-à-dire si "
           f"{nb('a = 2')}."),
        Q(5, f"a. Pour {nb('−1 ≤ h &lt; 0')}, 1 + h appartient à {nb('[0 ; 1[')}, donc "
             f"{nb('f(1 + h) = 3 − (1 + h)<super>2</super> = 2 − 2h − h<super>2</super>')}. Alors "
             f"τ(h) = (2 − 2h − h<super>2</super> − 2) / h = {nb('−2 − h')}, qui tend vers −2 quand h tend "
             "vers 0 par valeurs négatives."),
        QC(f"b. Pour {nb('h &gt; 0')}, {nb('1 + h &gt; 1')}, donc f(1 + h) = 2e<super>1−(1+h)</super> = "
           "2e<super>−h</super> et :"),
        F(r"\tau(h) = \dfrac{2e^{-h} - 2}{h} = 2 \times \dfrac{e^{-h} - 1}{h}"),
        QC("D'après la question 2, τ(h) tend vers 2 × (−1) = −2 quand h tend vers 0 par valeurs positives."),
        QC("c. Les limites à gauche et à droite de τ(h) sont égales : τ(h) tend vers −2 quand h tend vers 0. "
           f"f est dérivable en 1 et {nb('f′(1) = −2')}. Les deux arcs ont la même tangente au point "
           f"{nb('A(1 ; 2)')}, de pente −2 : le toboggan ne présente pas d'angle au raccord."),
        Q(6, f"Sur {nb('[0 ; 1]')}, {nb('f′(x) = −2x ≤ 0')}, et f′ ne s'annule qu'en 0. Sur {nb(']1 ; +∞[')}, "
             f"{nb('f′(x) = −2e<super>1−x</super> &lt; 0')}. Comme f est continue en 1, f est strictement "
             f"décroissante sur {nb('[0 ; +∞[')}."),
        QC("Quand x tend vers +∞, 1 − x tend vers −∞, et e<super>X</super> tend vers 0 quand X tend vers −∞ : "
           "par composition, f(x) tend vers 0 en +∞. D'où le tableau :"),
        vartable("f(x)", ["0", "1", INF_P], [("3", "t"), ("2", "m"), ("0", "b")], signs=["-", "-"], dname="f′(x)",
                 zeros=(0,), step=2.6),
        QC("L'axe des abscisses est asymptote horizontale à la courbe en +∞ : le toboggan se rapproche du sol "
           "sans jamais le toucher."),
        Q(7, f"Sur {nb('[0 ; 1]')} : {nb('0 ≤ x ≤ 1')} donne {nb('−2 ≤ −2x ≤ 0')}. Sur {nb(']1 ; +∞[')} : "
             f"{nb('1 − x &lt; 0')}, donc {nb('0 &lt; e<super>1−x</super> &lt; 1')} et "
             f"{nb('−2 &lt; −2e<super>1−x</super> &lt; 0')}. Dans tous les cas, {nb('−2 ≤ f′(x) ≤ 0')}."),
        QC("La pente −2 n'est atteinte qu'en x = 1 : le toboggan est le plus raide au point de raccord A, où "
           "l'on descend de 2 m pour 1 m parcouru horizontalement."),
        Q(8, f"Sur {nb('[0 ; 1]')}, {nb('f(x) ≥ f(1) = 2')} : l'équation {nb('f(x) = 0,1')} n'a pas de "
             f"solution. Sur {nb('[1 ; +∞[')}, f est continue et strictement décroissante, f(1) = 2 et f(x) tend "
             f"vers 0 en +∞. Comme 0,1 appartient à {nb(']0 ; 2]')}, d'après le corollaire du théorème des "
             f"valeurs intermédiaires, l'équation {nb('f(x) = 0,1')} admet une unique solution α sur "
             f"{nb('[1 ; +∞[')}."),
        QC(f"À la calculatrice : {nb('f(3,99) ≈ 0,1006 &gt; 0,1')} et {nb('f(4,00) ≈ 0,0996 &lt; 0,1')}, donc "
           f"{nb('3,99 &lt; α &lt; 4,00')}. Le toboggan occupe environ 4 m au sol."),
        Q(9, "g(1) = 2. À gauche de 1, g(x) = 3 − x<super>2</super> tend vers 2 ; à droite, "
             f"{nb('g(x) = 2 / x<super>2</super>')} tend vers {nb('2 / 1<super>2</super> = 2')}. Les deux limites sont "
             "égales à g(1) : g est continue en 1."),
        QC(f"À gauche de 1, g = f : le taux d'accroissement tend vers −2. À droite, pour {nb('h &gt; 0')} :"),
        F(r"\dfrac{g(1 + h) - g(1)}{h} = \dfrac{1}{h}\left(\dfrac{2}{(1 + h)^2} - 2\right) "
          r"= \dfrac{2\left(1 - (1 + h)^2\right)}{h(1 + h)^2} = \dfrac{-2(2 + h)}{(1 + h)^2}"),
        QC("qui tend vers −4 quand h tend vers 0. Les limites à gauche (−2) et à droite (−4) sont différentes : "
           "le taux d'accroissement n'a pas de limite en 0, g n'est pas dérivable en 1."),
        figure(fig_slide(other=True), 10 * cm, "Les deux projets : f garde la tangente de la parabole en A "
                                                "(en pointillés gris), g présente un point anguleux."),
        QC("La courbe de g a un point anguleux en A : la pente passe brutalement de −2 à −4, d'où une cassure "
           "dans la glissière. Une fonction dérivable en un point y est continue ; la réciproque est fausse."),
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
    out = [P(TITLE, "title"), P(f"{LEVEL}. Trois exercices type bac et leurs corrigés.", "sub"),
           P(f"Environ 30 minutes par exercice. Calculatrice autorisée. Corrigés à partir de la page {corr_page}.",
             "intro")]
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
