"""Build the standalone 05D overheating / degradation report.

Output:
    Load decoupler and voltage source selector circuit - 05D report.PDF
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
from matplotlib.patches import FancyArrowPatch, Rectangle

ROOT = Path(__file__).resolve().parent.parent
SCHEM = ROOT / "schematics" / "05D_overheating_performance_degradation"
RES = SCHEM / "results"
TMP = ROOT / "05D_report.report_build.pdf"
PDF = ROOT / "Load decoupler and voltage source selector circuit - 05D report.PDF"

DATA = json.loads((RES / "05D_summary.json").read_text(encoding="utf-8"))
ROWS = DATA["rows"]
CROSS = DATA["crossings"]

PAGE = (8.27, 11.69)
INK = "#1d1d1f"
MUTED = "#55555c"
RULE = "#d8d8dd"
HEAD = "#ececf0"
ACCENT = "#1f6f8b"
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42


def get(fam: str, t: int) -> dict:
    for r in ROWS:
        if r["family"] == fam and r["T"] == t:
            return r
    raise KeyError((fam, t))


def r1_row(r1: int, t: int) -> dict:
    for r in ROWS:
        if r["family"] == "r1" and r["R1"] == r1 and r["T"] == t:
            return r
    if r1 == 2200:
        return get("base", t)
    raise KeyError((r1, t))


def tj150(r1: int) -> float | None:
    pts = []
    for t in (25, 40, 45, 50, 55, 60, 65, 70, 85):
        try:
            pts.append((t, r1_row(r1, t)["TjQ4"]))
        except KeyError:
            pass
    pts.sort()
    for (t0, y0), (t1, y1) in zip(pts, pts[1:]):
        if (y0 - 150) * (y1 - 150) <= 0 and y1 != y0:
            return t0 + (150 - y0) * (t1 - t0) / (y1 - y0)
    return None


def mw(x: float) -> str:
    return f"{x:.0f} mW"


def pct(x: float) -> str:
    return f"{x*100:.1f} %"


def page():
    fig = plt.figure(figsize=PAGE, dpi=300)
    fig.patch.set_facecolor("white")
    return fig


def footer(fig, n):
    fig.text(0.08, 0.035,
             f"Load decoupler and voltage source selector circuit  ·  05D report  ·  page {n}",
             fontsize=7.2, color=MUTED)
    fig.add_artist(Line2D([0.08, 0.92], [0.045, 0.045], transform=fig.transFigure,
                          color=RULE, lw=0.6))


def h1(fig, text, y=0.925, size=15):
    fig.text(0.08, y, text, fontsize=size, fontweight="bold", color=INK)
    fig.add_artist(Line2D([0.08, 0.92], [y - 0.018, y - 0.018],
                          transform=fig.transFigure, color=INK, lw=1.1))


def body(fig, text, y, width=108, size=8.8, leading=0.0155, color=INK):
    lines = textwrap.wrap(text, width=width)
    for i, line in enumerate(lines):
        fig.text(0.08, y - i * leading, line, fontsize=size, color=color)
    return y - len(lines) * leading


def table(fig, x, y_top, widths, rows, row_h=0.024, size=7.0, aligns=None, header=True):
    total = sum(widths)
    if rows and header:
        fig.add_artist(Rectangle((x, y_top - row_h), total, row_h,
                                 transform=fig.transFigure, facecolor=HEAD, edgecolor="none"))
    for r, row in enumerate(rows):
        yy = y_top - row_h * (r + 1)
        fig.add_artist(Line2D([x, x + total], [yy, yy], transform=fig.transFigure,
                              color=RULE, lw=0.45))
        xx = x
        for c, cell in enumerate(row):
            ha = "right" if aligns and c < len(aligns) and aligns[c] == "r" else "left"
            tx = xx + (widths[c] - 0.0015 if ha == "right" else 0.0015)
            fig.text(tx, yy + row_h * 0.35, str(cell), fontsize=size, color=INK,
                     ha=ha, va="center")
            xx += widths[c]
    fig.add_artist(Line2D([x, x + total], [y_top, y_top], transform=fig.transFigure,
                          color=RULE, lw=0.45))
    fig.add_artist(Line2D([x, x + total], [y_top - row_h * len(rows), y_top - row_h * len(rows)],
                          transform=fig.transFigure, color=RULE, lw=0.45))
    return y_top - row_h * len(rows)


def image(fig, path, bbox):
    ax = fig.add_axes(bbox)
    ax.axis("off")
    ax.imshow(plt.imread(path))


def caption(fig, text, y, size=7.1, color=MUTED, width=118):
    for i, line in enumerate(textwrap.wrap(text, width=width)):
        fig.text(0.08, y - i * 0.0115, line, fontsize=size, color=color)


def schematic(fig):
    ax = fig.add_axes([0.07, 0.46, 0.86, 0.335])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 42)
    ax.axis("off")

    def box(x, y, w, h, label, fc="#f2f2f5", ec="#8a8a92"):
        ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, lw=1.0))
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=7.6, color=INK)

    def arrow(x0, y0, x1, y1, color=INK, ls="-", lw=1.3):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=9,
                                     color=color, lw=lw, linestyle=ls, shrinkA=0, shrinkB=0))

    box(2, 30, 15, 7, "BATTERY\n4.2 V")
    box(22, 30, 10, 7, "Q1")
    box(38, 30, 10, 7, "Q3")
    box(51, 30, 10, 7, "Q4")
    box(72, 30, 16, 7, "LOAD\n2 A")
    arrow(17, 33.5, 22, 33.5)
    arrow(32, 33.5, 38, 33.5)
    arrow(48, 33.5, 51, 33.5)
    arrow(61, 33.5, 72, 33.5)

    box(58, 4, 14, 6.5, "USB 5 V")
    box(76, 4, 14, 6.5, "D1 SS34")
    arrow(72, 7.2, 76, 7.2)
    arrow(83, 10.5, 83, 30)

    ax.plot([43, 43], [30, 24], color=INK, lw=1.2)
    ax.plot([56, 56], [30, 24], color=INK, lw=1.2)
    ax.plot([43, 56], [24, 24], color=INK, lw=1.2)
    ax.plot([49.5, 49.5], [24, 18.5], color=INK, lw=1.2)
    ax.plot([43, 56], [24, 24], "o", ms=3.2, color=INK)
    ax.text(49.8, 25.0, "VUSB = Q3/Q4 gate", ha="center", fontsize=7.0, color=INK)

    box(41, 13, 17, 5.5, "R1 1 k (only bleed)\nRfb 100 k → Load",
        fc="#fbf3e6", ec="#c08a3e")
    for dy, half in ((12.4, 2.0), (11.4, 1.2), (10.5, 0.5)):
        ax.plot([49.5 - half, 49.5 + half], [dy, dy], color=INK, lw=1.2)

    arrow(82.5, 10.8, 60.2, 22.6, color="#a33a2b", ls=(0, (4, 2)), lw=1.5)
    ax.text(60.0, 11.4, "D1 reverse leakage\n0.52 → 1.98 mA", fontsize=6.8,
            color="#a33a2b", ha="left")


def build():
    with PdfPages(TMP, metadata={
        "Title": "Load decoupler and voltage source selector circuit - 05D report",
        "Author": "Simulation report",
        "Subject": "2 A temperature degradation, Q4 overheating and load-selector comparison",
    }) as pdf:
        # ============================================================ page 1
        fig = page()
        fig.text(0.08, 0.958, "SIMULATION REPORT  ·  11 NOVEMBER 2026  ·  05D",
                 fontsize=8, color=MUTED)
        fig.add_artist(Line2D([0.08, 0.30], [0.938, 0.938], transform=fig.transFigure,
                              color=INK, lw=2.2))
        fig.text(0.08, 0.858, "Overheating and", fontsize=23, fontweight="bold", color=INK)
        fig.text(0.08, 0.805, "performance degradation at 2 A",
                 fontsize=23, fontweight="bold", color=INK)
        fig.text(0.08, 0.762,
                 "05D single channel: Q1 → Q3/Q4 → Load, USB through D1  ·  one SS34, R1 = 1 k, no R13  ·  "
                 "0–85 °C sweep",
                 fontsize=9.4, color=MUTED)
        fig.text(0.08, 0.742,
                 "Question: how hot can 2 A go before D1-leakage-driven Q4 overheating becomes a failure?",
                 fontsize=9.4, color=MUTED)

        box_y, box_h = 0.500, 0.228
        fig.add_artist(Rectangle((0.08, box_y), 0.84, box_h, transform=fig.transFigure,
                                 facecolor="#f5f5f7", edgecolor="none"))
        fig.text(0.095, box_y + box_h - 0.022, "RESULT IN BRIEF", fontsize=7.4,
                 color=ACCENT, fontweight="bold")
        bullets = [
            "At 2 A / 50 °C Q4 is 346 mW (first-order Tj 93 °C), the pair 675 mW and "
            "cell-to-load 83.8 %. 50 °C is now comfortable; the 150 °C crossing is 70 °C, and "
            "85 °C still collapses: Q4 2.48 W, Tj 395 °C.",
            "R1 = 1 k is now the default. It moved the 150 °C crossing from 51.5 to 70 °C and cut "
            "50 °C Tj from 132 to 93 °C, for +10 mW of USB-present static loss against the "
            "original 2.2 k. A 100 °C junction limit is reached at 53.9 °C.",
            "The mechanism is D1 reverse leakage. The gate node is held down only by R1 (1 k), so "
            "leakage rising from 0.52 to 1.98 mA lifts V(VUSB) from 0.52 V to 1.98 V and VGS from "
            "−3.21 V to −1.63 V; Q4 goes from 280 mW to 638 mW at 70 °C. A stiff gate holds the "
            "pair to 568 mW even at 85 °C.",
            "A TI load-selector IC removes the failure mode: TPS2121 (2.7–22 V, 4.5 A, 56 mΩ, "
            "224 mW) or LM66200 (1.6–5.5 V, 2.5 A, 40 mΩ, 160 mW) replaces Q3/Q4 + D1 and the VUSB "
            "gate bias. LM is cheaper and lower-loss but has only 0.5 A headroom; TPS is the robust choice.",
        ]
        y = box_y + box_h - 0.040
        for i, t in enumerate(bullets, 1):
            lines = textwrap.wrap(t, width=116)
            fig.text(0.095, y, f"{i}.", fontsize=7.5, color=ACCENT, fontweight="bold")
            for j, line in enumerate(lines):
                fig.text(0.113, y - j * 0.0118, line, fontsize=7.3, color=INK)
            y -= len(lines) * 0.0118 + 0.004

        fig.text(0.08, 0.468, "At a glance", fontsize=11, fontweight="bold", color=INK)
        rows = [["Case", "V(Load)", "Q4", "pair", "Tj(Q4)", "cell→load", "D1 USB", "Tj(D1)"]]
        for t in (25, 50, 70, 85):
            r = get("base", t)
            rows.append([f"2 A / {t} °C", f"{r['Vload']:.3f} V", mw(r["Q4"] * 1e3),
                         mw(r["pair"] * 1e3), f"{r['TjQ4']:.0f} °C",
                         pct(r["eff_cell"]), mw(r["D1usb"] * 1e3), f"{r['TjD1']:.0f} °C"])
        table(fig, 0.08, 0.448, [0.13, 0.10, 0.10, 0.10, 0.10, 0.11, 0.11, 0.09], rows,
              row_h=0.0225, size=7.2, aligns=["l", "r", "r", "r", "r", "r", "r", "r"])

        y = 0.315
        fig.text(0.08, y, "Scope", fontsize=10, fontweight="bold")
        y = body(fig,
                 "05D is one channel: Q1, the Q3/Q4 common-source pair and a single SS34 (D1). R13 "
                 "is not fitted; R1 (1 k, default) is the only gate bleed. The deck is swept 0–85 °C with a "
                 "fixed 2 A sink so the rail is allowed to collapse instead of being hidden by the "
                 "interactive .asc's 2.7 V foldback. The battery path is sampled at 31 ms and the "
                 "USB/D1 path at 56 ms of the 100 ms sequence.", y - 0.022, width=112, size=8.5)
        y = body(fig,
                 "A stiff-gate diagnostic (Q3/Q4 gates at 0 V) separates temperature-only loss from "
                 "the leakage bias; it is a reference, not a 05D build.", y - 0.008,
                 width=112, size=8.3)
        fig.text(0.08, 0.088,
                 "Source data: 05D_sweep.csv · 05D_summary.json · sim/cases/*.log and *.raw.",
                 fontsize=7.0, color=MUTED)
        footer(fig, 1)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 2
        fig = page()
        h1(fig, "1 · The circuit and the gate-bias mechanism")
        y = 0.885
        y = body(fig,
                 "Q1 is the battery switch, Q3/Q4 the back-to-back PMOS pair, D1 the SS34 USB ORing "
                 "diode. The Q3/Q4 gates are not driven by a regulator: they sit on the VUSB node, "
                 "which is held down by R1 (1 k) alone — 05D has no R13. With USB absent, the only "
                 "current into that node is D1's reverse leakage from the output. More leakage means a "
                 "higher gate voltage, a smaller |VGS|, a higher pair RDS(on) and more heat in Q4 — a "
                 "positive feedback loop through temperature.", y, width=112, size=8.6)
        schematic(fig)
        caption(fig,
                "05D power path and the parasitic gate-bias loop. Q1/Q3/Q4 are AO3401A SOT-23; D1 is "
                "an SS34 in D_SMC; R1 = 1 k is the only bleed (no R13).",
                0.44)
        y = 0.385
        y = body(fig,
                 "The loop is self-limiting only because a higher V(VUSB) turns the pair off, which "
                 "drops V(Load), reduces D1's reverse voltage and caps the leakage near 1 mA. That cap "
                 "is also why the rail does not settle at 85 °C: the pair can no longer pass 2 A at "
                 "VGS ≈ −1.43 V, so V(Load) collapses and Q4 absorbs the difference.", y,
                 width=112, size=8.4)
        rows = [["T", "D1 leakage into gate", "V(VUSB)", "VGS(Q3/Q4)", "Q4"],
                ["25 °C", "≈0.52 mA", "0.524 V", "−3.21 V", "280 mW"],
                ["50 °C", "≈1.18 mA", "1.184 V", "−2.52 V", "346 mW"],
                ["70 °C", "≈1.98 mA", "1.982 V", "−1.63 V", "638 mW"],
                ["85 °C", "≈2.14 mA", "2.141 V", "−1.43 V", "2482 mW"]]
        table(fig, 0.08, y - 0.015, [0.10, 0.22, 0.14, 0.15, 0.13], rows, row_h=0.022,
              size=7.2, aligns=["l", "r", "r", "r", "r"])
        body(fig,
             "At 25 °C the drive is −3.21 V; by 50 °C it is −2.52 V and by 70 °C −1.63 V. The 1 k "
             "bleed holds the gate far better than the original 2.2 k, but ~2 mA of hot leakage still "
             "eats most of the drive by 70 °C, and the AO3401A VGS(th) max is −1.3 V.", 0.185,
             width=112, size=8.2,
             color=MUTED)
        footer(fig, 2)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 3
        fig = page()
        h1(fig, "2 · The 2 A temperature sweep")
        y = 0.885
        y = body(fig,
                 "Battery path at 31 ms. V(Load) sags from 3.60 V at 25 °C to 3.53 V at 50 °C, "
                 "3.30 V at 70 °C and 2.33 V at 85 °C; the pair goes from 555 mW to 675 mW to "
                 "1.13 W to 3.07 W. Q1 barely moves (244 → 274 mW), so the temperature problem is "
                 "the pair, and at 85 °C it is dominated by Q4.", y, width=112, size=8.5)
        rows = [["T", "V(Load)", "V(VUSB)", "VGS", "Q1 mW", "Q3 mW", "Q4 mW", "pair mW", "Tj(Q4)", "cell→load"]]
        for t in (0, 20, 25, 40, 50, 55, 60, 70, 85):
            r = get("base", t)
            rows.append([f"{t} °C", f"{r['Vload']:.3f} V", f"{r['Vusb']:.3f} V",
                         f"{r['Vgs']:.2f} V", f"{r['Q1']*1e3:.0f}", f"{r['Q3']*1e3:.0f}",
                         f"{r['Q4']*1e3:.0f}", f"{r['pair']*1e3:.0f}", f"{r['TjQ4']:.0f} °C",
                         pct(r["eff_cell"])])
        table(fig, 0.08, 0.800, [0.075, 0.10, 0.09, 0.08, 0.075, 0.075, 0.075, 0.085, 0.09, 0.11],
              rows, row_h=0.0215, size=6.9,
              aligns=["l", "r", "r", "r", "r", "r", "r", "r", "r", "r"])
        image(fig, RES / "05D_q4_tj.png", [0.045, 0.200, 0.91, 0.367])
        caption(fig,
                "Left: Q4 dissipation on a log scale. Right: first-order Q4 junction temperature; the "
                "150 °C rating and a 100 °C design limit are marked. The stiff-gate trace is the "
                "temperature-only reference and stays below 125 °C to 85 °C.", 0.185)
        body(fig,
             "Numbers are measured at ambient temperature with every device at that temperature; the "
             "Tj column is the first-order projection (Tamb + 125 °C/W · P) and does not feed heat back "
             "into the models. The 70 °C row is exactly at the 150 °C rating; 85 °C is the collapse.",
             0.125, width=112, size=8.0, color=MUTED)
        footer(fig, 3)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 4
        fig = page()
        h1(fig, "3 · Gate bias and loss split")
        image(fig, RES / "05D_gate_bias.png", [0.08, 0.565, 0.84, 0.332])
        caption(fig,
                "D1 leakage lifts V(VUSB) (left) and eats the Q3/Q4 gate drive (right). "
                "The 05D build has R1 = 1 k. The AO3401A VGS(th) max is −1.3 V; "
                "−2.5 V is the minimum for a comfortable RDS(on).", 0.548)
        image(fig, RES / "05D_loss_breakdown.png", [0.19, 0.215, 0.62, 0.310])
        caption(fig,
                "Loss split at 25 / 50 / 70 / 85 °C. Q1 is essentially flat; Q4 changes from 35 % of "
                "the battery-path loss at 25 °C to 74 % at 85 °C. Tj labels are first-order.", 0.198)
        body(fig,
             "At 50 °C the pair is 675 mW at 2 A = 0.169 Ω, about 84 mΩ per FET at VGS −2.52 V. "
             "At 70 °C the pair is 1.133 W = 0.283 Ω (142 mΩ per FET) at VGS −1.63 V; Q4 alone "
             "drops 0.32 V. At 85 °C Q4 drops 1.24 V. The stiff-gate pair "
             "is 568 mW at 85 °C, so this is the leakage bias, not the MOSFET temperature coefficient.",
             0.115, width=112, size=8.0)
        footer(fig, 4)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 5
        fig = page()
        h1(fig, "4 · How hot can 2 A go?")
        image(fig, RES / "05D_limits.png", [0.17, 0.565, 0.66, 0.314])
        caption(fig,
                "Ambient at which the first-order Q4 junction reaches 150 °C. The dashed line is the "
                "50 °C reference ambient. The stiff-gate case never reaches 150 °C within the sweep.", 0.548)
        rows = [["configuration", "Tj = 150 °C", "Tj = 125 °C", "Tj = 100 °C", "Q4 at 50 °C"]]

        def cf(x):
            if x is None:
                return "> 85 °C"
            if x == float("-inf"):
                return "< first point"
            return f"{x:.1f} °C"

        for key, label in (("base", "05D nominal (one SS34, R1 = 1 k)"),
                           ("stiff", "stiff gate (diagnostic, not a build)")):
            c = CROSS[key]
            r50 = get(key, 50)
            rows.append([label, cf(c["Tj150"]), cf(c["Tj125"]), cf(c["Tj100"]),
                         f"{r50['Q4']*1e3:.0f} mW / {r50['TjQ4']:.0f} °C"])
        table(fig, 0.08, 0.520, [0.27, 0.11, 0.11, 0.11, 0.16], rows, row_h=0.0225, size=7.0,
              aligns=["l", "r", "r", "r", "r"])
        y = 0.345
        y = body(fig,
                 "The 05D nominal crosses the 150 °C rating at 70.0 °C. At 50 °C the junction is "
                 "93 °C — 62 % of the rating — at 70 °C exactly 150 °C, and at 85 °C 395 °C. 50 °C "
                 "is now comfortable; 70 °C is the rating ceiling.", y, width=112, size=8.6)
        y = body(fig,
                 "A conservative 100 °C design limit is reached at 53.9 °C. The 1 k R1 is what buys "
                 "this margin: the original 2.2 k crossed at 51.5 °C (section 5). The SS34 leakage "
                 "model (Isr = 0.2 mA, Nr = 4) remains the dominant uncertainty.", y - 0.006,
                 width=112, size=8.4)
        y = body(fig,
                 "The adopted fix is R1 = 1 k: 50 °C Tj 93 °C, 150 °C crossing 70 °C. The stiff-gate "
                 "result is the upper bound: with VGS "
                 "held at −3.7 V the pair is 537 mW at 50 °C and 568 mW at 85 °C (Q4 287 mW, "
                 "Tj 121 °C). Above 85 °C, or if 2 A / 85 °C must be supported, the selector IC or "
                 "an active pull-down is still the answer.", y - 0.006, width=112, size=8.4)
        footer(fig, 5)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 6 (R1)
        fig = page()
        h1(fig, "5 · R1 trade-off: the 1 kΩ proposal")
        y = 0.885
        y = body(fig,
                 "R1 = 1 k is now the default. It is the only gate bleed, so its value sets how hard "
                 "D1's leakage can lift the gate node. Lower R1 means a larger |VGS| and a cooler Q4, "
                 "but it draws V²/R1 from the USB rail whenever USB is present (VUSB ≈ 4.3 V). The "
                 "sweep compares 470 Ω to 4.7 kΩ with the original 2.2 k at 25–85 °C.", y,
                 width=112, size=8.6)
        image(fig, RES / "05D_r1_tradeoff.png", [0.135, 0.375, 0.74, 0.470])
        caption(fig,
                "Top: Q4 loss and first-order Tj vs R1. Bottom left: R1's own dissipation, USB-present "
                "and battery-only at 50 °C. Bottom right: ambient at which Tj(Q4) = 150 °C. Each point "
                "is a full 2 A run at that ambient; 2.2 k is the original baseline.", 0.368)
        rows = [["R1", "Tj=150 crossing", "Tj @50 °C", "Q4 @50 °C", "battery semis @50 °C", "R1 on USB"],
                ["470 Ω", f"{tj150(470):.1f} °C", "87 °C", "298 mW", "851 mW", "39.2 mW"],
                ["1 kΩ (default)", f"{tj150(1000):.1f} °C", "93 °C", "346 mW", "937 mW", "18.5 mW"],
                ["1.5 kΩ", f"{tj150(1500):.1f} °C", "102 °C", "420 mW", "1.06 W", "12.3 mW"],
                ["2.2 kΩ (original)", f"{tj150(2200):.1f} °C", "132 °C", "655 mW", "1.41 W", "8.4 mW"],
                ["3.3 kΩ", f"{tj150(3300):.1f} °C", "296 °C", "1.97 W", "2.78 W", "5.6 mW"],
                ["4.7 kΩ", f"{tj150(4700):.1f} °C", "361 °C", "2.49 W", "3.31 W", "3.9 mW"]]
        table(fig, 0.08, 0.330, [0.16, 0.14, 0.12, 0.13, 0.17, 0.12], rows, row_h=0.020,
              size=6.9, aligns=["l", "r", "r", "r", "r", "r"])
        y = 0.175
        y = body(fig,
                 "1 kΩ is the knee of the curve and is now the default. At 50 °C it cuts Q4 from 655 "
                 "to 346 mW and Tj from 132 to 93 °C, and moves the 150 °C crossing from 51.5 to "
                 "70 °C, for +10 mW of USB-present static loss (18.5 vs 8.4 mW). That 10 mW is "
                 "negligible against the 1.41 W the original 2.2 k burned at 50 °C (0.94 W now) and "
                 "the 300 mW MCU load. 470 Ω pushes the ceiling to 83.4 °C and costs 39 mW; 1.5 kΩ "
                 "is the low-static alternative (12.3 mW) but only reaches 61 °C. Above 2.2 kΩ the "
                 "crossing collapses quickly: 3.3 kΩ at 41.6 °C, 4.7 kΩ at 30.1 °C.", y,
                 width=112, size=7.8)
        y = body(fig,
                 "At 85 °C / 2 A even 470 Ω is 4 °C short (Tj 154 °C), so a passive R1 alone does not "
                 "make the 85 °C case safe; the selector IC or an active gate pull-down is still the "
                 "answer there. R1 is an 0805 (125 mW class), so 39 mW at 470 Ω is within rating; the "
                 "constraint is the static budget, not the resistor package.", y - 0.004,
                 width=112, size=7.9)
        footer(fig, 6)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 7
        fig = page()
        h1(fig, "6 · USB path, efficiency and events")
        image(fig, RES / "05D_efficiency.png", [0.055, 0.550, 0.89, 0.344])
        caption(fig,
                "Battery efficiency falls from 86.1 % at 0 °C to 85.4 % at 25 °C, 83.8 % at 50 °C, "
                "78.4 % at 70 °C and 55.4 % at 85 °C; the USB path improves slightly because D1's forward drop falls "
                "with temperature. D1's first-order Tj is 87 °C at 50 °C ambient (SMC, 45 °C/W) "
                "and 114 °C at 85 °C — hot, but not the failure driver.", 0.533)
        rows = [["event", "0 °C", "25 °C", "50 °C", "85 °C"],
                ["10 ms button surge (battery)", "7.64 A", "7.36 A", "7.07 A", "6.47 A"],
                ["50 ms USB inrush", "2.25 A", "2.40 A", "2.62 A", "4.82 A"],
                ["60 ms handover, V(Load) min", "3.42 V", "3.49 V", "3.53 V", "2.32 V"]]
        table(fig, 0.08, 0.505, [0.28, 0.12, 0.12, 0.12, 0.12], rows, row_h=0.023, size=7.2,
              aligns=["l", "r", "r", "r", "r"])
        y = 0.385
        y = body(fig,
                 "The one event that gets worse with temperature is the USB hot-plug. At 85 °C the "
                 "battery rail is already at 2.32 V, so when the 5 V port is connected the 220 µF "
                 "output capacitor charges from a much lower voltage and the inrush through the "
                 "switch, cable and D1 nearly doubles to 4.82 A. A selector with soft start and an "
                 "adjustable current limit handles this natively; the discrete path does not.", y,
                 width=112, size=8.5)
        y = body(fig,
                 "D1's forward loss is 828 mW at 2 A / 50 °C — 88 % of the entire battery-path "
                 "semiconductor loss at the same point, and 2.4× Q4 alone. The USB path is therefore "
                 "the hotter single device, but it is thermally stable; the battery path is the one "
                 "that runs away.", y - 0.006, width=112, size=8.4)
        footer(fig, 7)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 7
        fig = page()
        h1(fig, "7 · Note: LM66200 or TPS2121 as the load selector")
        y = 0.885
        y = body(fig,
                 "Both TI parts are dual-input ideal-diode / power-mux devices that replace the Q3/Q4 "
                 "pair, D1, Rfb and the leakage-sensitive VUSB gate node. The battery reverse "
                 "protection Q1 and the button latch stay; the selector sits after Q1 and on the USB "
                 "input. The comparison below is at 2 A, one channel conducting.", y, width=112, size=8.5)
        image(fig, RES / "05D_selector.png", [0.16, 0.420, 0.68, 0.333])
        caption(fig,
                "Selector dissipation at 2 A. The discrete bars are the Q3/Q4 pair only; Q1 "
                "(244–275 mW) is common to every option. TPS2121 and LM66200 values are conduction "
                "losses from the typical RDS(on), plus quiescent.", 0.405)
        rows = [["", "discrete Q3/Q4 + D1", "TPS2121", "LM66200"],
                ["Vin range", "4.2 V battery / 5 V USB", "2.7–22 V", "1.6–5.5 V"],
                ["Imax", "2 A load (3 A diode)", "4.5 A", "2.5 A"],
                ["RDS(on), typ", "~69 mΩ per FET at 25 °C", "56 mΩ", "40 mΩ"],
                ["Loss at 2 A", "555 / 675 / 3071 mW (25/50/85 °C, 1 k R1)", "224 mW", "160 mW"],
                ["Quiescent", "0", "300 µA", "1.32 µA"],
                ["Reverse blocking", "D1", "yes", "yes"],
                ["Current limit / OV", "no", "1–4.5 A, OV, PR1", "automatic highest-V"],
                ["Temperature", "FET Tj 150 °C", "−40…125 °C", "−40…125 °C"],
                ["Package", "2 × SOT-23 + SMC", "VQFN-HR 2.5 × 2", "SOT-5X3 2.1 × 1.6"]]
        table(fig, 0.08, 0.372, [0.17, 0.29, 0.19, 0.19], rows, row_h=0.0215, size=6.8,
              aligns=["l", "l", "l", "l"])
        body(fig,
             "TPS2121 is the robust winner: 22 V range, 4.5 A (2 A is 44 % of rating), adjustable "
             "current limit, OV supervisor and priority pin; 224 mW at 2 A is 2.5× better than the "
             "discrete pair at 25 °C and 13.7× better at 85 °C. But at 2 A the LM66200 is actually the "
             "lower-loss part (40 mΩ → 160 mW) with 200× lower quiescent current, at about half the "
             "price and in a smaller package; its limits are 2.5 A (80 % of rating at 2 A) and 5.5 V "
             "(no margin on a 5.25 V USB rail). Both are −40…125 °C, so temperature is not a "
             "differentiator.", 0.145, width=112, size=8.0)
        footer(fig, 8)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 8
        fig = page()
        h1(fig, "8 · Caveats and reproduction")
        y = 0.885
        caveats = [
            ("D1 leakage is the dominant uncertainty.",
             "The SS34 model uses Isr = 0.2 mA, Nr = 4 — a fitted floor, not a vendor model. At "
             "25 °C it injects ≈0.52 mA into the gate, at 50 °C ≈1.18 mA and at 70 °C ≈1.98 mA. "
             "Measure V(VUSB) at 50/70/85 °C before sign-off; this is the number that must be "
             "verified."),
            ("Tj is first-order.",
             "Tj = Tamb + 125 °C/W · P assumes 1 in² of 2 oz Cu and no self-heating feedback. It is "
             "optimistic; the 70 °C Tj 150 °C and 85 °C Tj 395 °C are projections at and beyond the rating, "
             "not measured junctions. A smaller copper area lowers the 150 °C crossing."),
            ("Fixed 2 A sink is a stress condition.",
             "A real regulator folds back below 2.7 V; the 70 °C limit and 85 °C collapse are bounds, not "
             "predictions of normal firmware behaviour."),
            ("R1 is modelled as 1 k to GND.",
             "On the KiCad board R1 feeds the D2 LED, so below the LED forward voltage the branch is "
             "off and the bleed is R1 alone. That is exactly the 05D configuration; above the LED "
             "threshold the real bleed would be slightly stronger (better), so the model is "
             "conservative at high V(VUSB)."),
        ]
        for title, text in caveats:
            fig.text(0.08, y, "•  " + title, fontsize=8.4, fontweight="bold", color=INK)
            y = body(fig, text, y - 0.016, width=110, size=8.1)
            y -= 0.014

        y -= 0.055
        fig.text(0.08, y, "Reproduce", fontsize=10, fontweight="bold")
        code = (".\\tools\\run_05D.ps1\n"
                "or step by step:\n"
                "python tools\\gen_05D_cases.py --run\n"
                "python tools\\analyze_05D.py\n"
                "python tools\\make_05D_plots.py\n"
                "python tools\\build_05D_report.py")
        for i, line in enumerate(code.split("\n")):
            fig.text(0.10, y - 0.030 - i * 0.017, line, fontsize=7.3,
                     family="DejaVu Sans Mono", color=MUTED)

        fig.text(0.08, 0.105,
                 "Files: schematics/05D_overheating_performance_degradation/README-05D.md · "
                 "results/05D_sweep.csv · results/05D_summary.json · sim/cases/",
                 fontsize=7.0, color=MUTED)
        footer(fig, 9)
        pdf.savefig(fig)
        plt.close(fig)

    PDF.write_bytes(TMP.read_bytes())
    print("PDF", PDF, PDF.stat().st_size)


if __name__ == "__main__":
    build()
