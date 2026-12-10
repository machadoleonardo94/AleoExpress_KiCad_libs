"""Build the 16:9 abstract-showcase deck for the PMOS load switcher study.

Output:
    showcase/PMOS load switcher - abstract showcase.pdf
Previews (for layout proofing only):
    showcase/_preview/slide-XX.png

The deck reads the generated report data; it does not re-derive any physics.
Every number traces to report/data/*.json or to the 05D summary.
"""
from __future__ import annotations

import json
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SHOW = ROOT / "showcase"
FIG = SHOW / "figures"
PREVIEW = SHOW / "_preview"
PDF = SHOW / "PMOS load switcher - abstract showcase.pdf"

PAGE_W, PAGE_H = 13.333, 7.5
M_L, M_R = 0.065, 0.935

INK = "#1b1b1f"
MUTED = "#5c5c66"
FAINT = "#8a8a94"
RULE = "#dcdce3"
PAPER = "#fdfdfb"
TEAL = "#1f6f8b"
TEAL_BG = "#eaf3f6"
RED = "#a33a2b"
RED_BG = "#faeeeb"
GREEN = "#2f7a4f"
GREEN_BG = "#edf5f0"
GOLD = "#b07a2e"
GOLD_BG = "#fbf3e5"
NAVY = "#22303c"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "figure.facecolor": PAPER,
    "axes.facecolor": PAPER,
    "savefig.facecolor": PAPER,
})

# ------------------------------------------------------------------------ data
SHIP = json.loads((ROOT / "report" / "data" / "05_combined_shipped.json").read_text())
BLEED = json.loads((ROOT / "report" / "data" / "05_combined_bleed.json").read_text())
USB = json.loads((ROOT / "report" / "data" / "05_combined_usb_order.json").read_text())
B5 = json.loads((ROOT / "report" / "data" / "05_combined_05b.json").read_text())
SWAP = json.loads((ROOT / "report" / "data" / "05_combined_partswap.json").read_text())
D05 = json.loads((ROOT / "schematics" / "05D_overheating_performance_degradation"
                  / "results" / "05D_summary.json").read_text())

ROWS = {r["T"]: r for r in SHIP["rows"]}
CORNERS = {c["T"]: c for c in SHIP["corners_1A"]}
U = {(u["Iload"], u["T"]): u for u in USB["usb"]}
EV = {e["T"]: e for e in USB["events"]}
B5ROW = {r["T"]: r for r in B5["rows"]}
RB, RC = 0.101, 0.301


def circ_batt(r: dict) -> float:
    return r["Pout"] / (r["Pcell"] - RB * r["Ibatt"] ** 2)


def usb_circ(i: float, t: int) -> float:
    u = U[(i, t)]
    return u["Pout"] / (u["Pusb5"] - RC * u["Iv2"] ** 2)


def bleed_tj(r1: int, model: str, t: int) -> float:
    return next(r["TjQ4"] for r in BLEED["rows"]
                if r["R1"] == r1 and r["model"] == model and r["T"] == t)


C25, C50 = CORNERS[25], CORNERS[50]
R25, R50 = ROWS[25], ROWS[50]
E25, E50 = EV[25], EV[50]

# --------------------------------------------------------------------- helpers
_PAGE = [0]


def slide():
    fig = plt.figure(figsize=(PAGE_W, PAGE_H), dpi=120)
    fig.patch.set_facecolor(PAPER)
    return fig


def wrap(text: str, width_in: float, size: float, factor: float = 0.50) -> list[str]:
    chars = max(12, int(width_in * 72.0 / (size * factor)))
    return textwrap.wrap(text, chars)


def header(fig, title: str, kicker: str = "", sub: str = "", title_size: float = 25):
    if kicker:
        fig.text(M_L, 0.943, kicker.upper(), fontsize=8.4, color=TEAL,
                 fontweight="bold", va="top")
    fig.text(M_L, 0.888, title, fontsize=title_size, color=INK, fontweight="bold",
             va="top")
    if sub:
        fig.text(M_L, 0.815, sub, fontsize=12.2, color=MUTED, va="top")
    fig.add_artist(Line2D([M_L, M_R], [0.79, 0.79], transform=fig.transFigure,
                          color=RULE, lw=1.0))


def footer(fig, label: str = "PMOS load switcher · abstract showcase"):
    _PAGE[0] += 1
    fig.add_artist(Line2D([M_L, M_R], [0.052, 0.052], transform=fig.transFigure,
                          color=RULE, lw=0.7))
    fig.text(M_L, 0.028, label, fontsize=8.2, color=FAINT, va="bottom")
    fig.text(M_R, 0.028, f"{_PAGE[0]:02d}", fontsize=8.8, color=FAINT,
             va="bottom", ha="right", fontweight="bold")


def body(fig, text: str, x: float, y: float, width_in: float, size: float = 12,
         leading: float = 0.0215, color: str = INK, weight: str = "normal"):
    lines = wrap(text, width_in, size)
    for i, line in enumerate(lines):
        fig.text(x, y - i * leading, line, fontsize=size, color=color,
                 fontweight=weight, va="top")
    return y - len(lines) * leading


def bullets(fig, items, x: float, y: float, width_in: float, size: float = 12,
            gap: float = 0.018, leading: float = 0.0205, dot_color: str = TEAL):
    for item in items:
        fig.add_artist(Line2D([x, x + 0.013], [y - 0.006, y - 0.006],
                              transform=fig.transFigure, color=dot_color, lw=2.4,
                              solid_capstyle="round"))
        lines = wrap(item, width_in, size)
        for i, line in enumerate(lines):
            fig.text(x + 0.022, y - i * leading, line, fontsize=size, color=INK,
                     va="top")
        y -= len(lines) * leading + gap
    return y


def kpi(fig, x: float, y: float, value: str, label: str, color: str = TEAL,
        value_size: float = 30, label_size: float = 9.8, width_in: float = 3.4):
    fig.text(x, y, value, fontsize=value_size, color=color, fontweight="bold",
             va="top")
    lines = wrap(label, width_in, label_size)
    for i, line in enumerate(lines):
        fig.text(x, y - 0.052 - i * 0.0175, line, fontsize=label_size, color=MUTED,
                 va="top")


def card(fig, x: float, y: float, w: float, h: float, title: str, text: str,
         ec: str = RULE, fc: str = "white", accent: str = TEAL,
         title_size: float = 12.5, text_size: float = 10.4):
    fig.add_artist(FancyBboxPatch((x, y - h), w, h, transform=fig.transFigure,
                                  boxstyle="round,pad=0.006,rounding_size=0.012",
                                  linewidth=1.0, edgecolor=ec, facecolor=fc,
                                  zorder=1))
    fig.add_artist(Line2D([x + 0.012, x + 0.045], [y - 0.022, y - 0.022],
                          transform=fig.transFigure, color=accent, lw=3.2,
                          solid_capstyle="round"))
    fig.text(x + 0.055, y - 0.016, title, fontsize=title_size, color=INK,
             fontweight="bold", va="top")
    yy = y - 0.052
    for line in wrap(text, (w - 0.04) * PAGE_W, text_size, 0.49):
        fig.text(x + 0.018, yy, line, fontsize=text_size, color=MUTED, va="top")
        yy -= 0.0185


def takeaway(fig, text: str, color: str = TEAL_BG, edge: str = TEAL, y: float = 0.085):
    fig.add_artist(FancyBboxPatch((M_L, y), M_R - M_L, 0.058,
                                  transform=fig.transFigure,
                                  boxstyle="round,pad=0.003,rounding_size=0.008",
                                  linewidth=0, facecolor=color, zorder=1))
    fig.add_artist(Line2D([M_L + 0.012, M_L + 0.012], [y + 0.008, y + 0.050],
                          transform=fig.transFigure, color=edge, lw=3.0,
                          solid_capstyle="round"))
    fig.text(M_L + 0.028, y + 0.029, text, fontsize=11.8, color=INK,
             fontweight="bold", va="center")


def table(fig, x: float, y_top: float, widths, rows, row_h: float = 0.043,
          size: float = 9.6, aligns=None, header_bg: str = "#f1f1f4",
          header_fg: str = INK, zebra: bool = True):
    total = sum(widths)
    aligns = aligns or ["left"] * len(widths)
    if zebra:
        for r in range(0, len(rows) - 1, 2):
            fig.add_artist(Rectangle((x, y_top - row_h * (r + 2)), total, row_h,
                                     transform=fig.transFigure, facecolor="#fafafb",
                                     edgecolor="none", zorder=0))
    fig.add_artist(Rectangle((x, y_top - row_h), total, row_h,
                             transform=fig.transFigure, facecolor=header_bg,
                             edgecolor="none", zorder=1))
    for r, row in enumerate(rows):
        yy = y_top - row_h * (r + 1)
        fig.add_artist(Line2D([x, x + total], [yy, yy], transform=fig.transFigure,
                              color=RULE, lw=0.6))
        xx = x
        for c, cell in enumerate(row):
            ha = {"left": "left", "right": "right", "center": "center"}[aligns[c]]
            tx = xx + (0.008 if ha == "left" else -0.008 if ha == "right" else widths[c] / 2)
            fig.text(tx, yy - row_h / 2, str(cell), fontsize=size,
                     color=header_fg if r == 0 else INK,
                     fontweight="bold" if r == 0 else "normal",
                     ha=ha, va="center", zorder=3)
            xx += widths[c]
    fig.add_artist(Line2D([x, x + total], [y_top - row_h * len(rows)] * 2,
                          transform=fig.transFigure, color=INK, lw=1.0, zorder=2))
    return y_top - row_h * len(rows)


def picture(fig, path: Path, x: float, y_top: float, width_in: float,
            max_h_in: float, border: bool = False, pad: float = 0.0):
    """Place an image with correct aspect ratio using a dedicated axes."""
    with Image.open(path) as im:
        iw, ih = im.size
    aspect = ih / iw
    w_in, h_in = width_in, width_in * aspect
    if h_in > max_h_in:
        h_in = max_h_in
        w_in = h_in / aspect
    w, h = w_in / PAGE_W, h_in / PAGE_H
    ax = fig.add_axes([x, y_top - h, w, h], zorder=2)
    ax.imshow(plt.imread(path), interpolation="lanczos")
    ax.set_axis_off()
    if border:
        for s in ax.spines.values():
            s.set_visible(True)
            s.set_color(RULE)
            s.set_linewidth(0.8)
    return y_top - h


# ------------------------------------------------------------------ page 1
def page_cover():
    fig = slide()
    fig.add_artist(Rectangle((0, 0), 0.020, 1, transform=fig.transFigure,
                             facecolor=TEAL, edgecolor="none", zorder=0))
    fig.add_artist(Rectangle((0.020, 0.905), M_R - 0.020, 0.004,
                             transform=fig.transFigure, facecolor=INK,
                             edgecolor="none"))

    fig.text(0.085, 0.862, "ABSTRACT SHOWCASE  ·  12 NOVEMBER 2026  ·  CIRCUITS 05 / 05B / 05C / 05D",
             fontsize=9.2, color=TEAL, fontweight="bold")
    fig.text(0.082, 0.735, "A discrete PMOS power mux,", fontsize=38, color=INK,
             fontweight="bold", va="top")
    fig.text(0.082, 0.640, "qualified at 470 Ω", fontsize=38, color=TEAL,
             fontweight="bold", va="top")
    fig.text(0.085, 0.515,
             "Echoes_V2  ·  hot-swappable load decoupler and voltage source selector",
             fontsize=15.5, color=INK, va="top")
    fig.text(0.085, 0.466,
             "4.2 V Li-ion cell  /  5 V USB  ·  1–2 A  ·  0–50 °C  ·  no comparator, no firmware",
             fontsize=13, color=MUTED, va="top")

    for i, (v, lab, col) in enumerate((
        ("193 mW", "battery path at\n1 A / 25 °C", TEAL),
        ("87.3 °C", "Q4 junction at\n2 A / 50 °C", GOLD),
        ("5.4 nA", "standby battery\ndrain, latch off", GREEN),
    )):
        x = 0.085 + i * 0.285
        fig.add_artist(Line2D([x, x + 0.045], [0.318, 0.318],
                              transform=fig.transFigure, color=col, lw=3.0,
                              solid_capstyle="round"))
        fig.text(x, 0.278, v, fontsize=25, color=col, fontweight="bold", va="top")
        fig.text(x, 0.218, lab, fontsize=9.8, color=MUTED, va="top")

    fig.text(M_L, 0.075,
             "The combined report holds the full argument, the 15 pages and every source number. "
             "This deck is the short version.",
             fontsize=9.2, color=FAINT)
    footer(fig, "PMOS load switcher · abstract showcase · 12 Nov 2026")
    return fig


# ------------------------------------------------------------------ page 2
def page_circuit():
    fig = slide()
    header(fig, "Priority is topology, not firmware",
           "the circuit",
           "The battery is not compared with USB. The pair's gate bias decides, and that is the "
           "whole trick — and the weakness.")

    ax = fig.add_axes([M_L - 0.01, 0.255, 0.565, 0.485], zorder=1)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.set_axis_off()

    def box(x, y, w, h, label, fc, ec, size=9.6, bold=True):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.10",
                                    facecolor=fc, edgecolor=ec, lw=1.4, zorder=3))
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center",
                fontsize=size, color=INK, fontweight="bold" if bold else "normal",
                zorder=4, linespacing=1.25)

    def arrow(x1, y1, x2, y2, color=INK, lw=1.8, ls="-"):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>",
                                     mutation_scale=13, lw=lw, color=color,
                                     linestyle=ls, zorder=2,
                                     shrinkA=0, shrinkB=0))

    def ground(x, y):
        ax.plot([x - 0.18, x + 0.18], [y, y], color=INK, lw=1.5, zorder=3)
        ax.plot([x - 0.11, x + 0.11], [y - 0.10, y - 0.10], color=INK, lw=1.5, zorder=3)
        ax.plot([x - 0.05, x + 0.05], [y - 0.20, y - 0.20], color=INK, lw=1.5, zorder=3)

    box(0.10, 4.55, 1.55, 0.95, "+BATT\n4.2 V", GOLD_BG, GOLD)
    box(2.25, 4.55, 1.55, 0.95, "Q1\nlatch +\nreverse block", GREEN_BG, GREEN)
    box(4.35, 4.55, 1.70, 0.95, "Q3 ‖ Q4\nback-to-back", GREEN_BG, GREEN)
    box(7.85, 4.45, 1.85, 1.05, "VCC\nload", "#f3f3f6", MUTED)
    box(0.10, 1.15, 1.55, 0.95, "USB\n5 V", TEAL_BG, TEAL)
    box(4.55, 1.15, 1.45, 0.95, "D9\nSS34", GOLD_BG, GOLD)

    arrow(1.65, 5.02, 2.22, 5.02)
    arrow(3.80, 5.02, 4.32, 5.02)
    arrow(6.05, 5.02, 7.82, 5.02)
    arrow(1.65, 1.62, 4.52, 1.62)
    ax.plot([6.00, 7.15, 7.15], [1.62, 1.62, 4.97], color=INK, lw=1.8, zorder=2)
    arrow(7.15, 4.97, 7.82, 4.97)

    # gate node on VUSB
    ax.plot(3.35, 1.62, "o", ms=7, color=TEAL, zorder=5)
    ax.plot([3.35, 3.35, 4.95, 4.95], [1.62, 3.62, 3.62, 4.52],
            color=TEAL, lw=1.8, zorder=2)
    ax.text(2.60, 3.95, "gate = VUSB", fontsize=8.6, color=TEAL,
            fontweight="bold", zorder=4)

    # R13 gate bleed
    ax.plot([3.35, 3.35], [1.62, 1.05], color=RED, lw=1.8, zorder=2)
    ax.add_patch(Rectangle((3.20, 0.55), 0.30, 0.48, facecolor="white",
                           edgecolor=RED, lw=1.5, zorder=3))
    ax.plot([3.35, 3.35], [0.55, 0.42], color=RED, lw=1.8, zorder=2)
    ground(3.35, 0.42)
    ax.text(3.60, 0.78, "R13\n470 Ω", fontsize=8.6, color=RED,
            fontweight="bold", va="center", zorder=4)

    # C11
    ax.plot([8.75, 8.75], [4.45, 2.85], color=INK, lw=1.8, zorder=2)
    ax.plot([8.48, 9.02], [2.85, 2.85], color=INK, lw=2.0, zorder=3)
    ax.plot([8.48, 9.02], [2.68, 2.68], color=INK, lw=2.0, zorder=3)
    ax.plot([8.75, 8.75], [2.68, 2.45], color=INK, lw=1.8, zorder=2)
    ground(8.75, 2.45)
    ax.text(9.10, 2.92, "C11\n220 µF", fontsize=8.6, color=MUTED,
            va="center", zorder=4)

    y = 0.715
    bullets(fig, [
        "Q1 isolates the cell and blocks reverse current; the button latch holds it on.",
        "D9 is an ORing element only — reverse blocking is Q3/Q4's job.",
        "C11 carries the rail through every handover. No comparator, no soft-start.",
    ], 0.665, y, 3.60, size=11.4, gap=0.020)
    body(fig, "Only one part changes in this study: R13, from 2.2 kΩ to 470 Ω.",
         0.665, 0.480, 3.6, size=10.2, leading=0.020, color=MUTED)
    takeaway(fig, "Five roles, one gate node: latch · reverse block · priority pair · ORing · decoupling")
    footer(fig)
    return fig


# ------------------------------------------------------------------ page 3
def page_kicad():
    fig = slide()
    header(fig, "The KiCad reference",
           "the circuit as built",
           "Proposed circuit — Q1 latch, Q3/Q4 priority pair, D9 SS34 ORing, R13 470 Ω.")

    picture(fig, FIG / "proposed_circuit.jpg", M_L, 0.735, 7.35, 4.85, border=True)

    x = 0.635
    fig.text(x, 0.700, "WHAT THE BOARD SHOWS", fontsize=8.4, color=MUTED,
             fontweight="bold")
    bullets(fig, [
        "Q1 is the latch and reverse-block device; the button and GPIO network hold its gate.",
        "Q3/Q4 are the back-to-back priority pair. Their gates are the VUSB node.",
        "D9 is an ORing element only — blocking is Q3/Q4's job.",
        "R13 is the 470 Ω gate bleed, the one part this study changes.",
    ], x, 0.665, 3.75, size=10.4, gap=0.020)
    body(fig, "This is the PCB reference for every number in the deck. The simulation "
              "model on the next page is the same circuit, with only the harness and "
              "test sources added.",
         x, 0.360, 3.75, size=10.0, leading=0.020, color=MUTED)

    fig.text(M_L, 0.070, "Source: References/Proposed circuit.jpg",
             fontsize=8.0, color=FAINT)
    footer(fig)
    return fig


# ------------------------------------------------------------------ page 4
def page_model():
    fig = slide()
    header(fig, "The simulation model",
           "what was actually tested",
           "The LTspice abstraction adds only the harness, the fixed 2 A sink and the timing sources.")

    picture(fig, FIG / "abstracted_ltspice_schem.jpg", M_L, 0.720, 7.45, 4.05,
            border=True)

    x = 0.635
    fig.text(x, 0.700, "WHAT THE MODEL ADDS", fontsize=8.4, color=MUTED,
             fontweight="bold")
    bullets(fig, [
        "Cell 100 mΩ + 100 nH; USB cable 300 mΩ + 1 µH.",
        "220 µF with 160 mΩ ESR; Rfb 100 kΩ is model-only.",
        "Fixed 2 A sink, gated 30–70 ms; the PWLs match the 05D sequence.",
        "Every number in this deck comes from this model.",
    ], x, 0.665, 3.75, size=10.4, gap=0.020)
    body(fig, "The model is the test bench: the KiCad board is the reference, the "
              "LTspice deck is the thing that was actually run.",
         x, 0.360, 3.75, size=10.0, leading=0.020, color=MUTED)

    fig.text(M_L, 0.160, "LTspice abstraction — steps at 0 / 10 / 20 / 30 / 40 / 50 / 60 / 70 / 75 / 100 ms",
             fontsize=8.0, color=FAINT)
    takeaway(fig, "The abstraction adds only what the bench cannot: controlled sources, cable parasitics and a fixed sink.")
    footer(fig)
    return fig


# ------------------------------------------------------------------ page 5
def page_brief():
    fig = slide()
    header(fig, "The brief: four criteria, one envelope",
           "scope",
           "One question per criterion. The envelope is set by the battery, not by the electronics.")

    cards = [
        ("Efficiency", "193 mW on the battery path at 1 A / 25 °C. "
                       "430 mW in D9 alone on USB. Quote the denominator.", TEAL, TEAL_BG),
        ("Temperature stability", "0–50 °C. 70 °C and 85 °C are mechanism "
                                  "demonstrations, not operating requirements.", GOLD, GOLD_BG),
        ("Battery shelf life", "5.408 nA off, 5.57 nA after shutdown. Circuit-only "
                               "42,300 years; the cell sets 23–35 months.", GREEN, GREEN_BG),
        ("Load driving limits", "1 A on the assembled XR5P04 boards. 2 A returns "
                                "with the AO3401A batch.", RED, RED_BG),
    ]
    for i, (t, txt, col, bg) in enumerate(cards):
        x = M_L + (i % 2) * 0.445
        y = 0.710 - (i // 2) * 0.210
        card(fig, x, y, 0.415, 0.178, t, txt, ec=RULE, fc=bg, accent=col,
             title_size=12.6, text_size=10.6)

    # envelope strip
    fig.text(M_L, 0.300, "OPERATING ENVELOPE", fontsize=8.4, color=MUTED,
             fontweight="bold")
    ax = fig.add_axes([M_L, 0.175, 0.870, 0.105])
    ax.set_xlim(-5, 95)
    ax.set_ylim(0, 1)
    ax.set_axis_off()
    ax.add_patch(Rectangle((0, 0.34), 50, 0.46, facecolor=TEAL_BG,
                           edgecolor="none"))
    ax.plot([0, 0, 50, 50], [0.34, 0.80, 0.80, 0.34], color=TEAL, lw=1.6)
    for t, lab in ((0, "0 °C"), (25, "25 °C"), (50, "50 °C")):
        ax.plot([t, t], [0.28, 0.36], color=TEAL, lw=1.4)
        ax.text(t, 0.13, lab, ha="center", va="top", fontsize=8.6, color=TEAL,
                fontweight="bold")
    for t in (70, 85):
        ax.plot([t, t], [0.38, 0.56], color=FAINT, lw=1.2, ls=(0, (2, 2)))
        ax.text(t, 0.13, f"{t} °C", ha="center", va="top", fontsize=8.2, color=FAINT)
    ax.text(25, 0.57, "battery-limited  ·  0–50 °C", ha="center", va="center",
            fontsize=10.4, color=TEAL, fontweight="bold")
    ax.text(77, 0.66, "stress only", ha="center", va="bottom", fontsize=8.4,
            color=FAINT, style="italic")
    takeaway(fig, "The requirement is 0–50 °C at 2 A. The buck stops at the cell, not the silicon.")
    footer(fig)
    return fig


# ------------------------------------------------------------------ page 4
def page_sequence():
    fig = slide()
    header(fig, "100 ms of board life",
           "behaviour",
           "Cold start, USB plug-in, USB removal, firmware shutdown. The rail never browns out.")

    # sequence map --------------------------------------------------------
    ax = fig.add_axes([M_L, 0.330, 0.430, 0.360], zorder=1)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 4.4)
    ax.set_axis_off()

    lanes = [
        ("BUTTON", 10, 40, TEAL, "high 10–40 ms"),
        ("GPIO", 20, 75, GREEN, "high 20–75 ms"),
        ("USB", 50, 60, GOLD, "present 50–60 ms"),
        ("LOAD", 30, 70, INK, "2 A · on 30–70 ms"),
    ]
    for i, (name, a, b, col, note) in enumerate(lanes):
        y = 3.55 - i * 0.90
        ax.plot([0, 100], [y, y], color=RULE, lw=0.8, zorder=1)
        ax.add_patch(Rectangle((a, y - 0.20), b - a, 0.40, facecolor=col,
                               edgecolor="none", alpha=0.18 if name != "LOAD" else 0.10,
                               zorder=2))
        ax.plot([a, b], [y, y], color=col, lw=4.0, solid_capstyle="butt", zorder=3)
        ax.text(-0.006, y, name, transform=ax.get_yaxis_transform(), ha="right",
                va="center", fontsize=8.8, clip_on=False,
                color=MUTED if name != "LOAD" else INK, fontweight="bold")
        ax.text(b + 2, y, note, ha="left", va="center", fontsize=8.0, color=MUTED)

    for t, lab in ((10, "10"), (20, "20"), (30, "30"), (40, "40"),
                   (50, "50"), (60, "60"), (75, "75"), (100, "100")):
        ax.plot([t, t], [0.05, 3.92], color=RULE, lw=0.8, ls=(0, (2, 3)), zorder=0)
        ax.text(t, 0.02, f"{lab} ms", ha="center", va="bottom", fontsize=7.8, color=FAINT)

    # event callouts
    ax.annotate("7.5 A cap-charging surge", xy=(10, 3.68), xytext=(20, 4.22),
                fontsize=8.0, color=RED, fontweight="bold",
                arrowprops=dict(arrowstyle="-", color=RED, lw=0.9))
    ax.annotate("USB inrush 2.55 A", xy=(50, 1.88), xytext=(58, 1.38),
                fontsize=8.0, color=GOLD, fontweight="bold",
                arrowprops=dict(arrowstyle="-", color=GOLD, lw=0.9))
    ax.annotate("handover: 3.49 V min", xy=(60, 0.95), xytext=(66, 0.35),
                fontsize=8.0, color=TEAL, fontweight="bold",
                arrowprops=dict(arrowstyle="-", color=TEAL, lw=0.9))

    picture(fig, FIG / "load_voltage_100ms.png", 0.545, 0.690, 5.05, 2.70)

    # KPI row --------------------------------------------------------------
    items = [
        ("7.5 A", "peak 10 ms surge\n(2 A deck, 25 °C)", GOLD),
        ("3.49 V", "worst rail minimum\nat 60 ms, 25 °C", TEAL),
        ("2.55 A", "USB inrush at 50 °C\nthrough 301 mΩ", RED),
        ("5.4 nA", "standby, latch off\nbefore and after", GREEN),
    ]
    for i, (v, lab, col) in enumerate(items):
        x = M_L + i * 0.222
        fig.add_artist(Line2D([x, x + 0.034], [0.255, 0.255],
                              transform=fig.transFigure, color=col, lw=2.6,
                              solid_capstyle="round"))
        fig.text(x, 0.230, v, fontsize=21, color=col, fontweight="bold", va="top")
        fig.text(x, 0.186, lab, fontsize=8.8, color=MUTED, va="top")

    takeaway(fig, "A 220 µF bank and a passive gate bias replace the comparator, the soft-start and the firmware.")
    footer(fig)
    return fig


# ------------------------------------------------------------------ page 5
def page_efficiency():
    fig = slide()
    header(fig, "The battery path is fine. The USB path is not.",
           "efficiency",
           "Same 1 A — USB loses more, and delivers 4.22 V vs 3.91 V. "
           "Efficiency is the fair comparison.")

    picture(fig, FIG / "efficiency_split.png", M_L, 0.700, 6.05, 3.15)

    x = 0.545
    rows = [
        ["path", "V(Load)", "circuit", "source"],
        ["battery  1 A / 25 °C", f"{C25['Vload']:.3f} V", f"{circ_batt(C25)*100:.1f} %", f"{C25['eff']*100:.1f} %"],
        ["battery  2 A / 50 °C", f"{R50['Vload']:.3f} V", f"{circ_batt(R50)*100:.1f} %", f"{R50['eff']*100:.1f} %"],
        ["USB  1 A / 25 °C", f"{U[(1,25)]['Vload']:.3f} V", f"{usb_circ(1,25)*100:.1f} %", f"{U[(1,25)]['eff_usb']*100:.1f} %"],
        ["USB  2 A / 50 °C", f"{U[(2,50)]['Vload']:.3f} V", f"{usb_circ(2,50)*100:.1f} %", f"{U[(2,50)]['eff_usb']*100:.1f} %"],
    ]
    table(fig, x, 0.700, [0.160, 0.070, 0.072, 0.072], rows, row_h=0.0355, size=9.2,
          aligns=["left", "right", "right", "right"])

    y = 0.455
    for lab, val, col in (
        ("D9 forward loss, 1 A / 25 °C", "430 mW", RED),
        ("Cable loss, 301 mΩ at 1 A", "302 mW", GOLD),
        ("Cable loss at 2 A", "1.22 W", GOLD),
        ("PMOS chain at 2 A / 50 °C", "851 mW", TEAL),
    ):
        fig.text(x, y, lab, fontsize=10.2, color=MUTED, va="top")
        fig.text(M_R, y, val, fontsize=13.2, color=col, fontweight="bold",
                 va="top", ha="right")
        fig.add_artist(Line2D([x, M_R], [y - 0.014, y - 0.014],
                              transform=fig.transFigure, color=RULE, lw=0.5))
        y -= 0.040

    body(fig, "At 1 A USB delivers 4.216 W at 4.216 V; the battery delivers 3.906 W at "
              "3.906 V. The higher output voltage explains part of the larger loss; the "
              "efficiency columns normalise for it — 83.1 % vs 92.6 %.",
         x, 0.270, 4.9, size=9.6, leading=0.019, color=MUTED)

    takeaway(fig, "The USB penalty is the Schottky plus the harness — not the PMOS pair. No transistor swap fixes it.")
    footer(fig)
    return fig


# ------------------------------------------------------------------ page 6
def page_mechanism():
    fig = slide()
    header(fig, "Temperature drives a bias collapse",
           "temperature stability",
           "D9's reverse leakage rises with temperature and lifts the gate node. "
           "No heatsink can restore gate bias.")

    picture(fig, FIG / "combined_mech.png", M_L, 0.735, 7.55, 2.55, border=True)

    x = 0.605
    fig.text(x, 0.690, "The loop", fontsize=10.5, color=TEAL, fontweight="bold")
    steps = [
        ("D9 reverse leakage", "rises with temperature and charges the gate node"),
        ("V(VUSB) floats up", "the only path down is R13"),
        ("|VGS| collapses", "the pair loses overdrive and conducts worse"),
        ("drop rises", "more reverse voltage, more leakage — self-limiting, then catastrophic"),
    ]
    yy = 0.655
    for i, (head, txt) in enumerate(steps):
        fig.text(x, yy, f"{i+1}", fontsize=8.4, color="white", fontweight="bold",
                 ha="center", va="center",
                 bbox=dict(boxstyle="circle,pad=0.32", facecolor=TEAL, edgecolor="none"))
        fig.text(x + 0.028, yy + 0.006, head, fontsize=9.8, color=INK,
                 fontweight="bold", va="center")
        fig.text(x + 0.028, yy - 0.019, txt, fontsize=8.6, color=MUTED, va="top")
        yy -= 0.078

    body(fig, "At 50 °C the gate node sits at 0.62 V with 470 Ω — but 1.28 V with 1.1 kΩ. "
              "The silicon's own temperature coefficient is the small part: held stiff, the pair is "
              "516 mW at 25 °C and 568 mW at 85 °C. The rest is the bias.",
         x, 0.335, 3.75, size=9.6, leading=0.020)
    takeaway(fig, "The trigger is thermal. The failure mechanism is electrical — and the bleed sets the operating point.")
    footer(fig)
    return fig


# ------------------------------------------------------------------ page 9
def page_vusb():
    fig = slide()
    header(fig, "The node that floats",
           "SS34 reverse leakage",
           "When USB is absent, D9 is reverse-biased and VUSB is the only gate-bias node.")

    picture(fig, FIG / "ss34_leakage_collapse.jpg", M_L, 0.735, 7.30, 4.75,
            border=True)

    x = 0.635
    fig.text(x, 0.700, "THE HIGHLIGHTED NET", fontsize=8.4, color=MUTED,
             fontweight="bold")
    bullets(fig, [
        "Magenta net = VUSB, the Q3/Q4 gate node.",
        "D9 reverse leakage is the only current into it; R13 is the only path down.",
        "At 50 °C: 0.52 mA into the node → 0.615 V with 470 Ω; 1.28 V with 1.1 kΩ.",
        "Bench check: V(VUSB) at 50 °C, predicted 0.615 V.",
    ], x, 0.665, 3.75, size=10.4, gap=0.020)
    body(fig, "The schematic is the same board as the reference slide; only the VUSB "
              "net is highlighted. That is the node to probe.",
         x, 0.360, 3.75, size=10.0, leading=0.020, color=MUTED)

    fig.text(M_L, 0.072, "Source: References/SS34_leakage_collapse.jpg",
             fontsize=8.0, color=FAINT)
    footer(fig)
    return fig


# ------------------------------------------------------------------ page 10
def page_bleed():
    fig = slide()
    header(fig, "One resistor sets the operating point",
           "the fix",
           "R13 is the only thermal design knob, and it is non-monotonic: above 2.2 kΩ, bigger is worse.")

    picture(fig, FIG / "r13_tradeoff.png", M_L, 0.715, 6.55, 3.55)

    x = 0.620
    fig.text(x, 0.700, "What 470 Ω buys", fontsize=11.5, color=TEAL, fontweight="bold")
    rows = [
        ("45 °C", "of junction against the old 2.2 kΩ", TEAL),
        ("10 °C", "of ambient headroom under the 100 °C rule", GREEN),
        ("5×", "leakage error survived at 139 °C — still 2 A", GOLD),
        ("1 cent", "one BOM line; 39 mW on USB", RED),
    ]
    yy = 0.655
    for val, txt, col in rows:
        fig.text(x, yy, val, fontsize=15.5, color=col, fontweight="bold", va="top")
        fig.text(x + 0.085, yy - 0.002, txt, fontsize=9.6, color=MUTED, va="top")
        yy -= 0.062

    body(fig, "733 Ω and 1.1 kΩ look better on paper and collapse at a 5× leakage error: "
              "318 °C and 370 °C, with the pair no longer able to pass 2 A.",
         x, 0.405, 4.0, size=9.4, leading=0.019)
    body(fig, "The 470 Ω part is not the lowest-loss choice. It is the only one whose failure "
              "mode is a hot board rather than a dead rail.",
         x, 0.300, 4.0, size=9.4, leading=0.019, weight="bold")

    takeaway(fig, "Choose the resistor for the direction it fails, not for the nominal junction.")
    footer(fig)
    return fig


# ------------------------------------------------------------------ page 8
def page_thermal():
    fig = slide()
    header(fig, "The 2 A corner is inside the envelope",
           "thermal verdict",
           "With the 470 Ω bleed, every junction limit is reached above 50 °C ambient.")

    picture(fig, FIG / "combined_tj.png", M_L, 0.725, 7.20, 3.55, border=True)

    x = 0.635
    fig.text(x, 0.705, "87.3 °C", fontsize=30, color=TEAL, fontweight="bold", va="top")
    fig.text(x, 0.660, "Q4 at 2 A / 50 °C ambient, first-order", fontsize=9.6,
             color=MUTED, va="top")

    rows = [
        ["limit", "ambient", "headroom"],
        ["100 °C conservative", "60.0 °C", "10.0 °C"],
        ["125 °C industrial", "73.9 °C", "23.9 °C"],
        ["150 °C rating", "83.4 °C", "33.4 °C"],
    ]
    table(fig, x, 0.590, [0.165, 0.062, 0.070], rows, row_h=0.038, size=8.8,
          aligns=["left", "right", "right"])

    body(fig, "Assembled XR5P04 boards are qualified at 1 A: 60 °C typical, 74 °C at the "
              "worst-case threshold, both at 50 °C ambient. The 2 A point returns with the "
              "AO3401A batch.",
         x, 0.365, 3.85, size=9.4, leading=0.019)

    takeaway(fig, "The limit that matters is a gate-bias limit, and the bleed moves it outside the envelope.")
    footer(fig)
    return fig


# ------------------------------------------------------------------ page 9
def page_order():
    fig = slide()
    header(fig, "Inverting the pair changes nothing",
           "circuit 5B",
           "The smallest possible inversion: Q3's drain and source exchanged, everything else untouched.")

    rows = [["case", "as built", "reversed", "difference"]]

    def diff(a, b):
        d = (b - a) * 1e3
        return "0.0 mW" if abs(d) < 0.05 else f"{d:+.1f} mW"

    for t in (25, 50):
        a = (CORNERS[t]["Vq1s"] - CORNERS[t]["Vload"]) * CORNERS[t]["Iload"]
        b = next(c["pair"] for c in B5["corners_1A"] if c["T"] == t)
        rows.append([f"1 A / {t} °C", f"{a*1e3:.1f} mW", f"{b*1e3:.1f} mW", diff(a, b)])
    for t in (25, 50, 85):
        a, b = ROWS[t]["pair"], B5ROW[t]["pair"]
        rows.append([f"2 A / {t} °C", f"{a*1e3:.1f} mW", f"{b*1e3:.1f} mW", diff(a, b)])
    table(fig, M_L, 0.690, [0.150, 0.110, 0.110, 0.090], rows, row_h=0.044, size=10.0,
          aligns=["left", "right", "right", "right"])

    x = 0.595
    fig.text(x, 0.690, "Why the A/B is a tie", fontsize=11.4, color=TEAL,
             fontweight="bold")
    body(fig, "Q3 carries the same current in either orientation, and the channel resistance "
              "does not depend on which end is called the drain. The blocking test agrees to "
              "0.01 % from 2 A to 6 A, including a rail sagged 1.8 V below the cell.",
         x, 0.650, 4.6, size=10.0, leading=0.021)

    fig.text(x, 0.520, "THE 85 °C 'WIN' WAS AN ARTEFACT", fontsize=8.4, color=RED,
             fontweight="bold", va="top")
    body(fig, "Earlier work showed common-drain 21 % lower at 2 A / 85 °C. That was the "
              "weak-bleed build after its gate drive had already failed: Q6's body diode "
              "took over. With the shipped 470 Ω bleed both builds are 1.01 W — hot, "
              "outside the envelope, but no longer a collapse.",
         x, 0.480, 4.6, size=9.4, leading=0.019)
    body(fig, "There is no qualified operating point where inverting the pair helps.",
         x, 0.330, 4.6, size=9.6, leading=0.019, weight="bold")

    takeaway(fig, "Keep the PCB common-source order. Reversing Q3 produces the same circuit, not a trade-off.")
    footer(fig)
    return fig


# ------------------------------------------------------------------ page 10
def page_verdict():
    fig = slide()
    header(fig, "Verdict: qualified, with the bleed fixed",
           "the answer",
           "The discrete selector meets 0–50 °C at its qualified load. One assumption remains, and it is measurable.")

    xw = 0.278
    cards = [
        ("Ships now", "XR5P04 · 1 A / 50 °C",
         "Q4 at 60 °C typical, 74 °C at the worst-case threshold. 470 Ω R13 fitted. "
         "The assembled boards are already inside the envelope.", GREEN, GREEN_BG),
        ("Next batch", "AO3401A · 2 A / 50 °C",
         "Q4 at 87.3 °C, 89.1 % at the circuit, 10 °C of ambient headroom on the "
         "conservative 100 °C rule.", TEAL, TEAL_BG),
        ("The one assumption", "SS34 reverse leakage",
         "The model is a hand fit at the datasheet maximum. Bench V(VUSB) at 50 °C is "
         "predicted at 0.615 V — the measurement that settles it.", GOLD, GOLD_BG),
    ]
    for i, (head, sub, txt, col, bg) in enumerate(cards):
        x = M_L + i * (xw + 0.012)
        fig.add_artist(FancyBboxPatch((x, 0.320), xw, 0.340,
                                      transform=fig.transFigure,
                                      boxstyle="round,pad=0.004,rounding_size=0.012",
                                      facecolor=bg, edgecolor=RULE, lw=1.0))
        fig.add_artist(Line2D([x + 0.015, x + 0.050], [0.638, 0.638],
                              transform=fig.transFigure, color=col, lw=3.2,
                              solid_capstyle="round"))
        fig.text(x + 0.015, 0.612, head, fontsize=12.4, color=INK, fontweight="bold")
        fig.text(x + 0.015, 0.578, sub, fontsize=9.2, color=col, fontweight="bold")
        yy = 0.535
        for line in wrap(txt, (xw - 0.030) * PAGE_W, 9.5, 0.50):
            fig.text(x + 0.015, yy, line, fontsize=9.5, color=MUTED, va="top")
            yy -= 0.0215

    fig.text(M_L, 0.288, "WHAT DID NOT CHANGE", fontsize=8.4, color=MUTED,
             fontweight="bold")
    fig.text(M_L, 0.254,
             "No comparator, no soft-start, no second capacitor bank, no firmware change. "
             "One resistor, one BOM line, and 39 mW of static loss on USB.",
             fontsize=10.2, color=INK, va="top")

    takeaway(fig, "The design was not wrong for its load. It was under-biased for its temperature.")
    footer(fig)
    return fig


# ------------------------------------------------------------------ page 11
def page_forward():
    fig = slide()
    header(fig, "Forward path: delete the bias node",
           "if the corner must be qualified",
           "The integrated mux does not win on loss. It removes the leakage-sensitive node — and the failure mode with it.")

    rows = [
        ["", "discrete, as shipped", "TI TPS2121", "TI LM66200"],
        ["loss at 2 A / 50 °C", "851 mW battery / 832 mW USB", "224 mW", "160 mW"],
        ["efficiency, circuit", f"{circ_batt(R50)*100:.1f} %", "≈ 93.7 %", "≈ 94.5 %"],
        ["junction at 50 °C", "87.3 °C (Q4)", "≈ 66 °C", "≈ 78 °C"],
        ["quiescent", "5.4 nA standby", "300 µA running", "1.32 µA"],
        ["range / current", "4.2 V cell / 5 V USB", "2.7–22 V / 4.5 A", "1.6–5.5 V / 2.5 A"],
        ["protection", "none", "ILIM · OV · PR1", "none"],
    ]
    table(fig, M_L, 0.690, [0.185, 0.255, 0.195, 0.190], rows, row_h=0.044,
          size=9.6, aligns=["left", "left", "left", "left"])

    y = 0.300
    fig.text(M_L, y, "How to choose", fontsize=11.4, color=TEAL,
             fontweight="bold")
    body(fig, "Keep the discrete for 1 A on the assembled boards: it is already on the assembly "
              "and it meets the envelope. Fit the TPS2121 where 2 A must be qualified, or where "
              "22 V / 4.5 A / current limit matter. The LM66200 is the lower-loss, lower-Iq, "
              "half-price part at 1 A — its 2.5 A ceiling is the only reason it is not the default.",
         M_L, y - 0.040, 11.4, size=10.4, leading=0.021)

    fig.text(M_R, 0.100, "Report  ·  combined 05–05E PDF      Data  ·  report/data      "
                         "Reproduce  ·  tools/gen_05_*.py",
             fontsize=8.6, color=FAINT, ha="right")
    footer(fig)
    return fig


# --------------------------------------------------------------------- build
def build():
    FIG.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    pages = [page_cover, page_circuit, page_kicad, page_model, page_brief,
             page_sequence, page_efficiency, page_mechanism, page_vusb, page_bleed,
             page_thermal, page_order, page_verdict, page_forward]
    with PdfPages(PDF, metadata={
        "Title": "A discrete PMOS power mux, qualified at 470 Ω",
        "Author": "PMOS load switcher study",
        "Subject": "Abstract showcase — Echoes_V2 dual-source power path",
        "Keywords": "PMOS, power mux, load switch, SS34, TPS2121, LTspice",
        "Creator": "tools/build_presentation.py",
    }) as pdf:
        for i, fn in enumerate(pages, 1):
            fig = fn()
            fig.savefig(PREVIEW / f"slide-{i:02d}.png", dpi=120,
                        facecolor=fig.get_facecolor())
            pdf.savefig(fig, facecolor=fig.get_facecolor())
            plt.close(fig)
    print("wrote", PDF, f"({len(pages)} pages)")
    print("previews in", PREVIEW)


if __name__ == "__main__":
    build()
