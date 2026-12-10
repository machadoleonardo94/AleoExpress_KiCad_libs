"""Build the combined report: circuits 05 / 05B / 05C / 05D / 05F (+05E forward path).

Output:
    Load decoupler and voltage source selector circuit - combined report.PDF
    report/figures/*.png

Layout rule: every block is placed from the *returned* y of the previous block.
No block may be positioned from a hard-coded y.

Sources of truth:
    report/data/05_combined_shipped.json   shipped 470 R family + 1 A corners
    report/data/05_combined_bleed.json     bleed robustness matrix (nominal vs 5x leak)
    schematics/05D.../results/05D_summary.json   05D study: 1 k base, 1.5k/2.2k sweep
"""
from __future__ import annotations

import json
import textwrap
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "report"
FIG = WORK / "figures"
DATA = WORK / "data"
SHIP = json.loads((DATA / "05_combined_shipped.json").read_text(encoding="utf-8"))
BLEED = json.loads((DATA / "05_combined_bleed.json").read_text(encoding="utf-8"))
UO = json.loads((DATA / "05_combined_usb_order.json").read_text(encoding="utf-8"))
B5 = json.loads((DATA / "05_combined_05b.json").read_text(encoding="utf-8"))
SWAP = json.loads((DATA / "05_combined_partswap.json").read_text(encoding="utf-8"))
D05 = json.loads((ROOT / "schematics" / "05D_overheating_performance_degradation"
                  / "results" / "05D_summary.json").read_text(encoding="utf-8"))
F05 = json.loads((ROOT / "schematics" / "05F_load_and_temperatures_steps"
                  / "results" / "05F_summary.json").read_text(encoding="utf-8"))

PDF = ROOT / "Load decoupler and voltage source selector circuit - combined report.PDF"
TMP = WORK / "combined.report_build.pdf"

PAGE = (8.27, 11.69)
INK = "#1d1d1f"
MUTED = "#55555c"
RULE = "#d8d8dd"
HEAD = "#ececf0"
ACCENT = "#1f6f8b"
WARN = "#a33a2b"
OK = "#2f7a4f"
GOLD = "#c08a3e"

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42

# ----------------------------------------------------------------- data helpers
ROWS = {r["T"]: r for r in SHIP["rows"]}
R50 = ROWS[50]
CROSS = SHIP["crossings"]
CORNERS = {c["T"]: c for c in SHIP["corners_1A"]}
CTL = SHIP["control"]


def bleed(r1: int, model: str) -> dict[int, dict]:
    return {r["T"]: r for r in BLEED["rows"] if r["R1"] == r1 and r["model"] == model}


def r1_family(ohms: int) -> dict[int, dict]:
    return {r["T"]: r for r in D05["rows"] if r["family"] == "r1" and r["R1"] == ohms}


BASE = [r for r in D05["rows"] if r["family"] == "base"]
STIFF = {r["T"]: r for r in D05["rows"] if r["family"] == "stiff"}
R22 = r1_family(2200)
B470, B733, B1100 = bleed(470, "nom"), bleed(733, "nom"), bleed(1100, "nom")
L470, L733, L1100 = bleed(470, "leak5"), bleed(733, "leak5"), bleed(1100, "leak5")


def headroom(limit: float) -> float:
    return CROSS[str(float(limit))] - 50.0


# Efficiency convention: quote the CIRCUIT (source node -> load) and list the
# harness separately as the points it costs. Harness resistances from the decks:
RB_HARNESS = 0.101          # cell Rser 100 mΩ + L1 Rser 1 mΩ
RC_HARNESS = 0.301          # USB cable 300 mΩ + L2 Rser 1 mΩ

# USB path: measured on the same 05D deck at the shipped 470 R bleed.
USB = {(u["Iload"], u["T"]): u for u in UO["usb"]}
EVENT = {e["T"]: e for e in UO["events"]}
ORDER = {(o["Iload"], o["T"], o["order"]): o for o in UO["order"]}
B5ROW = {r["T"]: r for r in B5["rows"]}
B5CORN = {c["T"]: c for c in B5["corners_1A"]}


def pair05d(T: int) -> float:
    """05D pair loss on the same definition used for 05B: drop x current."""
    r = ROWS[T]
    return (r["Vq1s"] - r["Vload"]) * r["Iload"]


# ------------------------------------------------------- which transistor is fitted
FITTED = "XR5P04"          # the BOM part, LCSC C42456992
FUTURE = "AO3401A"         # the modelled / next-batch part


def swaprow(part: str, iload: float, T: int) -> dict:
    for r in SWAP[part]["rows"]:
        if r["Iload"] == iload and r["T"] == T:
            return r
    raise KeyError((part, iload, T))


def swapcross(part: str, iload: float, lim: float) -> float | None:
    pts = sorted((r["TjQ4"], r["T"]) for r in SWAP[part]["rows"] if r["Iload"] == iload)
    for (y0, t0), (y1, t1) in zip(pts, pts[1:]):
        if (y0 - lim) * (y1 - lim) <= 0 and y1 != y0:
            return t0 + (lim - y0) * (t1 - t0) / (y1 - y0)
    return None


def usb_circ(iload: float, T: int) -> float:
    """Circuit-level USB efficiency: remove the cable I²R from the 5 V source power."""
    u = USB[(iload, T)]
    return u["Pout"] / (u["Pusb5"] - RC_HARNESS * u["Iv2"] ** 2)


def usb_harness_pts(iload: float, T: int) -> float:
    return (usb_circ(iload, T) - USB[(iload, T)]["eff_usb"]) * 100.0


CIRC50_PLACEHOLDER = None


def circ_batt(r: dict) -> float:
    """Circuit efficiency for a battery row: remove the harness I²R from the source."""
    return r["Pout"] / (r["Pcell"] - RB_HARNESS * r["Ibatt"] ** 2)


def harness_pts(r: dict) -> float:
    return (circ_batt(r) - r["eff"]) * 100.0


CIRC50 = circ_batt(R50)


# ---------------------------------------------------------------------- figures
def fig_tj() -> Path:
    p = FIG / "combined_tj.png"
    fig, ax = plt.subplots(figsize=(7.6, 3.4), dpi=200)
    ax.axvspan(0, 50, color=ACCENT, alpha=0.07, lw=0)
    ax.text(25, 14, "operating envelope\n(battery limits to 50 °C)",
            ha="center", va="bottom", fontsize=7.2, color=ACCENT)

    for limit, style, label in ((150, "-", "150 °C absolute rating"),
                                (125, "--", "125 °C industrial, pass/fail"),
                                (100, ":", "100 °C conservative")):
        ax.axhline(limit, color=MUTED, lw=0.8, ls=style, zorder=1)
        ax.text(1.6, limit + 4, label, fontsize=6.6, color=MUTED,
                ha="left", va="bottom")

    t = sorted(ROWS)
    ax.plot(t, [ROWS[i]["TjQ4"] for i in t], "-o", ms=3.2, lw=1.9, color=ACCENT,
            label="Q4 — shipped 470 Ω", zorder=4)
    ax.plot(sorted(B1100), [B1100[i]["TjQ4"] for i in sorted(B1100)], "-s", ms=3.0,
            lw=1.4, color=WARN, label="Q4 — 1.1 kΩ (the rejected option)", zorder=3)
    t22 = sorted(R22)
    ax.plot(t22, [R22[i]["TjQ4"] for i in t22], "--", lw=1.3, color="#8a8a92",
            label="Q4 — 2.2 kΩ (previous)", zorder=2)

    ax.plot([50], [R50["TjQ4"]], "o", ms=8.5, mfc="none", mec=INK, mew=1.4, zorder=5)
    ax.annotate(f"2 A / 50 °C:  {R50['TjQ4']:.0f} °C",
                xy=(50.3, R50["TjQ4"] - 1), xytext=(50, 55),
                fontsize=8.2, color=INK, ha="left", va="center",
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.7))

    ax.set_xlim(0, 88)
    ax.set_ylim(0, 175)
    ax.set_yticks(range(0, 176, 25))
    ax.set_xticks(range(0, 86, 10))
    ax.set_xlabel("ambient temperature (°C)", fontsize=8)
    ax.set_ylabel("first-order junction, Q4 (°C)", fontsize=8)
    ax.tick_params(labelsize=7.4)
    ax.legend(fontsize=6.9, loc="lower right", frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(alpha=0.18, lw=0.6)
    fig.tight_layout()
    fig.savefig(p)
    plt.close(fig)
    return p


def fig_mech() -> Path:
    p = FIG / "combined_mech.png"
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.6, 2.7), dpi=200)
    t = sorted(ROWS)
    t11 = sorted(B1100)

    a1.axvspan(0, 50, color=ACCENT, alpha=0.07, lw=0)
    a1.plot(t, [ROWS[i]["Vusb"] for i in t], "-o", ms=3, lw=1.8, color=ACCENT,
            label="shipped 470 Ω")
    a1.plot(t11, [B1100[i]["Vusb"] for i in t11], "-s", ms=2.8, lw=1.3, color=WARN,
            label="1.1 kΩ (rejected)")
    a1.set_xlim(0, 88)
    a1.set_xticks(range(0, 86, 20))
    a1.set_xlabel("ambient (°C)", fontsize=7.8)
    a1.set_ylabel("V(VUSB), the Q3/Q4 gate node (V)", fontsize=7.2)
    a1.set_title("D9 reverse leakage lifts the floating gate node", fontsize=8, color=INK)
    a1.legend(fontsize=7, frameon=False, loc="upper left")
    a1.grid(alpha=0.18, lw=0.6)

    a2.axvspan(0, 50, color=ACCENT, alpha=0.07, lw=0)
    a2.plot(t, [ROWS[i]["Vgs"] for i in t], "-o", ms=3, lw=1.8, color=ACCENT,
            label="shipped 470 Ω")
    a2.plot(t11, [B1100[i]["Vgs"] for i in t11], "-s", ms=2.8, lw=1.3, color=WARN,
            label="1.1 kΩ (rejected)")
    a2.plot(sorted(STIFF), [STIFF[i]["Vgs"] for i in sorted(STIFF)], ":", lw=1.4,
            color="#8a8a92", label="stiff gate (diagnostic)")
    a2.axhline(-0.9, color=MUTED, lw=0.8, ls="--")
    a2.text(2, -0.86, "AO3401A VGS(th) = −0.9 V", fontsize=6.2, color=MUTED,
            ha="left", va="bottom")
    a2.set_xlim(0, 88)
    a2.set_ylim(-4.10, -0.05)
    a2.set_xticks(range(0, 86, 20))
    a2.set_xlabel("ambient (°C)", fontsize=7.8)
    a2.set_ylabel("VGS of the Q3/Q4 pair (V)", fontsize=7.2)
    a2.set_title("Drive holds up when the bleed is strong enough", fontsize=8, color=INK)
    # opaque background so the threshold line does not run through the text
    a2.legend(fontsize=6.8, loc="upper right", frameon=True, facecolor="white",
              edgecolor="none", framealpha=1.0, borderpad=0.35, borderaxespad=0.0)
    a2.grid(alpha=0.18, lw=0.6)

    for a in (a1, a2):
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
        a.tick_params(labelsize=7)
    fig.tight_layout()
    fig.savefig(p)
    plt.close(fig)
    return p


def fig_eff() -> Path:
    p = FIG / "combined_eff.png"
    fig, ax = plt.subplots(figsize=(7.6, 3.3), dpi=200)
    ax.axvspan(0, 50, color=ACCENT, alpha=0.07, lw=0)
    t = sorted(ROWS)
    t11 = sorted(B1100)
    ax.plot(t, [circ_batt(ROWS[i]) * 100 for i in t], "-o", ms=3, lw=1.8, color=ACCENT,
            label="shipped 470 Ω")
    ax.plot(t11, [circ_batt(B1100[i]) * 100 for i in t11], "-s", ms=2.8, lw=1.3,
            color=WARN, label="1.1 kΩ (rejected)")
    ax.plot([50], [CIRC50 * 100], "o", ms=8.5, mfc="none", mec=INK, mew=1.4)
    ax.annotate(f"2 A / 50 °C:  {CIRC50*100:.1f} %",
                xy=(50.4, CIRC50 * 100 - 0.25), xytext=(27, 82.0),
                fontsize=8.2, color=INK,
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.7))
    ax.set_xlim(0, 88)
    ax.set_ylim(80, 92)
    ax.set_xticks(range(0, 86, 10))
    ax.set_xlabel("ambient temperature (°C)", fontsize=8)
    ax.set_ylabel("circuit efficiency, source node to load (%)", fontsize=8)
    ax.tick_params(labelsize=7.4)
    ax.legend(fontsize=7.2, frameon=False, loc="lower left")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(alpha=0.18, lw=0.6)
    fig.tight_layout()
    fig.savefig(p)
    plt.close(fig)
    return p


def fig_05f() -> Path:
    p = FIG / "05F_map.png"
    rows = F05["rows"]
    b = F05["boundaries"]
    temps = [25, 40, 50, 75, 85, 95]
    loads = [round(0.5 + 0.1 * i, 1) for i in range(26)]
    z = np.array([[next(r["TjQ4"] for r in rows
                        if r["T"] == t and abs(r["I"] - i) < 1e-9)
                   for i in loads] for t in temps])

    fig, (a1, a2) = plt.subplots(
        1, 2, figsize=(7.6, 3.25), dpi=200,
        gridspec_kw={"width_ratios": [1.12, 1.0]})

    pc = a1.pcolormesh(loads, temps, z, shading="nearest", cmap="inferno",
                       vmin=20, vmax=300, rasterized=True)
    cs = a1.contour(loads, temps, z, levels=[100, 125, 150],
                    colors=["#ffffff", "#f2c14e", "#e05a47"], linewidths=0.9)
    a1.clabel(cs, fmt="%d", fontsize=5.6)
    a1.set_xlim(0.44, 3.06)
    a1.set_ylim(20, 100)
    a1.set_xticks([0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
    a1.set_yticks(temps)
    a1.set_xlabel("load current (A)", fontsize=7.6)
    a1.set_ylabel("ambient temperature (°C)", fontsize=7.6)
    a1.set_title("Q4 junction temperature (125 °C/W)", fontsize=8)
    a1.tick_params(labelsize=6.9)
    cb = fig.colorbar(pc, ax=a1, pad=0.015, fraction=0.05)
    cb.ax.tick_params(labelsize=6.3)
    cb.set_label("Q4 Tj (°C)", fontsize=6.8)

    for key, label, color, ls in (
        ("max_load_safe", "safe: Tj ≤ 100 °C + rail + D1", OK, "-"),
        ("max_load_rated", "rated: Tj ≤ 150 °C + rail + D1", GOLD, "-"),
        ("max_load_rail", "rail ≥ 2.7 V", ACCENT, "--"),
    ):
        vals = [b[str(t)][key] for t in temps]
        a2.plot(temps, vals, ls, marker="o", ms=2.6, lw=1.4, color=color,
                label=label)
    a2.fill_between(temps, 0, [b[str(t)]["max_load_safe"] for t in temps],
                    color=OK, alpha=0.10, lw=0)
    a2.axhline(3.0, color=MUTED, ls=":", lw=0.8)
    a2.set_xlim(22, 98)
    a2.set_ylim(0, 3.15)
    a2.set_xticks([25, 40, 50, 75, 85, 95])
    a2.set_yticks([0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
    a2.set_xlabel("ambient temperature (°C)", fontsize=7.6)
    a2.set_ylabel("maximum load current (A)", fontsize=7.6)
    a2.set_title("Safe-operating boundary", fontsize=8)
    a2.tick_params(labelsize=6.9)
    a2.legend(fontsize=5.9, loc="lower left", frameon=False)
    a2.grid(alpha=0.18, lw=0.6)

    for a in (a1, a2):
        for s in ("top", "right"):
            a.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(p)
    plt.close(fig)
    return p


# --------------------------------------------------------------- page furniture
def page():
    fig = plt.figure(figsize=PAGE, dpi=300)
    fig.patch.set_facecolor("white")
    return fig


_PAGE_NO = [0]


def footer(fig, n=None):
    """Page numbers are counted, not passed, so inserting a page stays correct."""
    _PAGE_NO[0] += 1
    fig.text(0.08, 0.035,
             "Load decoupler and voltage source selector · combined 05–05F report "
             f"· page {_PAGE_NO[0]}", fontsize=7.2, color=MUTED)
    fig.add_artist(Line2D([0.08, 0.92], [0.045, 0.045], transform=fig.transFigure,
                          color=RULE, lw=0.6))


def h1(fig, text, size=15):
    fig.text(0.08, 0.925, text, fontsize=size, fontweight="bold", color=INK)
    fig.add_artist(Line2D([0.08, 0.92], [0.907, 0.907], transform=fig.transFigure,
                          color=INK, lw=1.1))
    return 0.878


def h2(fig, text, y, size=10.2):
    fig.text(0.08, y, text, fontsize=size, fontweight="bold", color=ACCENT)
    return y


def body(fig, text, y, width=108, size=8.6, leading=0.0152, color=INK):
    lines = textwrap.wrap(text, width=width)
    for i, line in enumerate(lines):
        fig.text(0.08, y - i * leading, line, fontsize=size, color=color)
    return y - len(lines) * leading


def table(fig, x, y_top, widths, rows, row_h=0.0235, size=7.0, aligns=None, header=True):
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


def caption(fig, text, y, size=7.1, color=MUTED, width=118):
    lines = textwrap.wrap(text, width=width)
    for i, line in enumerate(lines):
        fig.text(0.08, y - i * 0.0115, line, fontsize=size, color=color)
    return y - len(lines) * 0.0115


def image_fit(fig, path, y_top, width=0.84, max_h=0.42, x=0.08, cap=None):
    img = plt.imread(path)
    aspect = img.shape[1] / img.shape[0]
    h = min((width * PAGE[0] / aspect) / PAGE[1], max_h)
    w = h * aspect * PAGE[1] / PAGE[0]
    x0 = x + (width - w) / 2
    ax = fig.add_axes([x0, y_top - h, w, h])
    ax.axis("off")
    ax.imshow(img)
    y = y_top - h
    if cap:
        y = caption(fig, cap, y - 0.022)
    return y


def box(fig, y_top, lines, title=None, ec=ACCENT, fc="#f4f7f9", size=8.4, width=104):
    wrapped = []
    for ln in lines:
        wrapped.extend(textwrap.wrap(ln, width=width) or [""])
    h = 0.026 + (0.028 if title else 0.004) + len(wrapped) * 0.0168 + 0.014
    fig.add_artist(FancyBboxPatch((0.08, y_top - h), 0.84, h,
                                  transform=fig.transFigure, boxstyle="round,pad=0.004",
                                  facecolor=fc, edgecolor=ec, lw=1.0))
    y = y_top - 0.028
    if title:
        fig.text(0.10, y, title, fontsize=9.0, fontweight="bold", color=ec)
        y -= 0.030
    for line in wrapped:
        fig.text(0.10, y, line, fontsize=size, color=INK)
        y -= 0.0168
    return y_top - h


def flow(fig, y_top):
    h = 0.185
    ax = fig.add_axes([0.07, y_top - h, 0.86, h])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 34)
    ax.axis("off")

    def b(x, y, w, hh, label, fc="#f2f2f5", ec="#8a8a92", fs=7.0):
        ax.add_patch(Rectangle((x, y), w, hh, facecolor=fc, edgecolor=ec, lw=1.0))
        ax.text(x + w / 2, y + hh / 2, label, ha="center", va="center", fontsize=fs, color=INK)

    def arr(x0, y0, x1, y1, color=INK, ls="-", lw=1.2):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                                    linestyle=ls, mutation_scale=8, shrinkA=0, shrinkB=0))

    # ---- top row: equal 10-unit gaps between the four blocks
    b(8, 24, 11, 7, "BATTERY\n4.2 V")
    b(29, 24, 8, 7, "Q1\nlatch")
    b(47, 24, 18, 7, "Q3 + Q4\npriority pair", fs=6.8)
    b(75, 24, 16, 7, "LOAD\nVCC")
    arr(19, 27.5, 29, 27.5)
    arr(37, 27.5, 47, 27.5)
    arr(65, 27.5, 75, 27.5)
    ax.text(42.0, 31.4, "V_EN", ha="center", va="bottom", fontsize=6.6, color=ACCENT)
    ax.text(83.0, 31.4, "VCC", ha="center", va="bottom", fontsize=6.6, color=ACCENT)

    # ---- bottom row: (D9 + R13) centred under LOAD, left edge on the USB feed
    b(8, 10, 12, 7, "5 V USB")
    b(73.5, 10, 19, 7, "D9 + R13\nOR + gate bleed", fs=6.8)
    arr(20, 13.5, 73.5, 13.5)
    arr(83, 17, 83, 24)

    # VUSB: one junction on the feed, one straight riser to the pair block
    ax.plot([56], [13.5], "o", ms=3.2, color=ACCENT)
    ax.plot([56, 56], [13.5, 23.2], color=ACCENT, lw=1.2)
    arr(56, 23.2, 56, 24, color=ACCENT, lw=1.2)
    ax.text(54.2, 18.0, "VUSB — pair gate bias", ha="right", va="bottom",
            fontsize=6.4, color=ACCENT)

    ax.text(73.5, 8.0, "reverse leakage here sets that bias", ha="left", va="center",
            fontsize=6.0, color=WARN)
    return y_top - h


# ------------------------------------------------------------------------ build
def build():
    FIG.mkdir(parents=True, exist_ok=True)
    tj_png, mech_png, eff_png = fig_tj(), fig_mech(), fig_eff()
    f05_png = fig_05f()

    with PdfPages(TMP, metadata={
        "Title": "Load decoupler and voltage source selector circuit - combined report",
        "Author": "Simulation report",
        "Subject": "Circuits 05 / 05B / 05C / 05D / 05F: discrete PMOS priority mux, "
                   "order inversion, simulation depth, load and temperature limits",
    }) as pdf:
        # ======================================================= page 1 · cover
        fig = page()
        fig.text(0.08, 0.958, "SIMULATION REPORT  ·  12 NOVEMBER 2026  ·  CIRCUITS 05 / 05B / 05C / 05D / 05F",
                 fontsize=8, color=MUTED)
        fig.add_artist(Line2D([0.08, 0.30], [0.938, 0.938], transform=fig.transFigure,
                              color=INK, lw=2.2))
        fig.text(0.08, 0.868, "Hot-swappable discrete OR selector", fontsize=21,
                 fontweight="bold", color=INK)
        fig.text(0.08, 0.818, "with load decoupling", fontsize=21, fontweight="bold", color=INK)
        fig.text(0.08, 0.787,
                 "Priority power mux for a 4.2 V cell and a 5 V USB source — "
                 "efficiency, thermal stability and load limits", fontsize=9.4, color=MUTED)

        y = box(fig, 0.762, [
            "Subject: the discrete selector as shipped. Q1 → Q3/Q4 → Load on the battery, "
            "USB 5 V OR'd through D9 SS34, gates biased by R13.",
            "Envelope: 0–50 °C. Assembled boards run to 1 A, next batch to 2 A; Marajoara_V3 "
            "runs at ≤40 °C on the same topology. 85 °C appears only as a stress point.",
            f"Assembled (XR5P04): 1 A at 50 °C — Q4 {swaprow('XR5P04_WC',1.0,50)['TjQ4']:.0f} °C "
            f"worst case, {swaprow('XR5P04',1.0,50)['TjQ4']:.0f} °C typical.",
            f"Next batch (AO3401A): 2 A at 50 °C — Q4 {R50['TjQ4']:.0f} °C, "
            f"{CIRC50*100:.1f} % circuit, {headroom(125):.1f} °C headroom on 125 °C.",
            "Shipped gate bleed: R13 = 470 Ω, a one-cent part. It is worth 45 °C of junction "
            "against the previous 2.2 kΩ, and it is the difference between failing and "
            "passing gracefully when the leakage model is wrong.",
            "Embedded alternative: either TI part deletes Q3/Q4, D9 and the bias network — "
            "LM66200 at 160 mW, 1.32 µA and half the price; TPS2121 at 224 mW with 22 V and "
            "4.5 A. The forward path, not a defect in this one.",
        ], title="SUMMARY")

        y = h2(fig, "The four decision criteria", y - 0.038)
        for name, txt in (
            ("Efficiency", f"{CORNERS[25]['Q1']*1e3 + CORNERS[25]['pair']*1e3:.0f} mW at 1 A / "
                           f"25 °C on the battery path ({CORNERS[25]['Q1']*1e3:.0f} mW in Q1, "
                           f"{CORNERS[25]['pair']*1e3:.0f} mW in the pair), "
                           f"{circ_batt(CORNERS[25])*100:.1f} % at the circuit. USB is the weak "
                           f"side: 432 mW in D9 alone, and the harness then costs more than the "
                           f"circuit does."),
            ("Temperature stability", "Degradation is a temperature-driven bias failure, not a thermal-resistance limit — "
                                      "and with a 470 Ω bleed it is largely fixed: 1.3 points "
                                      "across 0–50 °C at 2 A (AO3401A)."),
            ("Battery shelf life", "5.408 nA standby, 5.57 nA after shutdown — 42 300 years "
                                   "circuit-only, so cell self-discharge governs at 23–35 months."),
            ("Load driving limits", f"1 A to 50 °C on the assembled XR5P04 boards; 2 A only with "
                                    f"the AO3401A batch. A 125 °C junction is reached at "
                                    f"{CROSS['125.0']:.1f} °C ambient in the 2 A AO3401A case. "
                                    f"The 05F map (1 kΩ) puts the 100 °C safe load at 2.87 A/25 °C "
                                    f"and 2.14 A/50 °C; 3 A is inside 150 °C only below 47 °C."),
        ):
            y -= 0.018
            fig.text(0.08, y, name, fontsize=8.8, fontweight="bold", color=ACCENT)
            y = body(fig, txt, y - 0.014, width=104, size=8.2, leading=0.0142)

        y = h2(fig, "Contents", y - 0.040)
        y -= 0.017
        left = ["1   the circuit and the priority-mux principle",
                "2   efficiency",
                "3   temperature stability",
                "4   battery shelf life",
                "5   load driving limits",
                "5b  the 0.5–3 A × 25–95 °C map (05F)"]
        right = ["6   does inverting the order help? (05B)",
                 "7   verdict — assembled board, 2 A corner",
                 "8   forward path — LM66200, TPS2121, 05E",
                 "9   limitations and reproduction"]
        for i, item in enumerate(left):
            fig.text(0.08, y - i * 0.0165, item, fontsize=8.2, color=INK)
        for i, item in enumerate(right):
            fig.text(0.50, y - i * 0.0165, item, fontsize=8.2, color=INK)
        y -= 6 * 0.0165
        y = caption(fig,
                    "Circuits 05B and 05C are folded rather than sectioned. 05B's question is "
                    "answered in §6; 05C was superseded by 05D and is not cited for any value in "
                    "this report.", y - 0.018)
        footer(fig, 1)
        pdf.savefig(fig)
        plt.close(fig)

        # ==================================================== page 2 · circuit
        fig = page()
        y = h1(fig, "1 · The circuit and the priority-mux principle")
        y = body(fig,
                 "The battery is not compared against USB by any comparator. The battery arrives "
                 "at the pair on V_EN — Q1's output and the primary OR input — while USB sits on "
                 "VUSB with D9. The Q3/Q4 gates are tied to VUSB itself, so when USB is present "
                 "the gates are held high, the pair turns off and the battery is blocked by body "
                 "diode. When USB is removed VUSB falls, R13 pulls the gates down and the pair "
                 "conducts. Both inputs meet at VCC, which is the load. Priority is therefore a "
                 "consequence of the topology — the whole point of calling this a discrete "
                 "understanding of a power mux, and the source of both its elegance and its "
                 "thermal weakness.", y, width=112)
        y = flow(fig, y - 0.030)

        y = box(fig, y - 0.030, [
            "Q1 blocks battery discharge when the latch is off and provides reverse "
            "protection. Q2 pulls Q1's gate down; the button, D6/D7 and R8/R16/R17 latch it on.",
            "D9 is an ORing element only — reverse blocking is Q3/Q4's job. D10 (3.0 V zener) "
            "protects the GPIO sense. C11 = 220 µF carries the rail through every handover.",
        ], title="The five roles")

        rows = [
            ["Ref", "Part", "LCSC", "Value", "Role"],
            ["Q1", "PMOS SOT-23", "C42456992", "30 V", "reverse block + latch"],
            ["Q3, Q4", "PMOS SOT-23", "C42456992", "30 V", "priority pair, common source"],
            ["Q2", "2N7002K", "C65189", "60 V", "Q1 gate pull-down"],
            ["D9", "SS34", "C8678", "40 V / 3 A", "USB ORing"],
            ["D6, D7", "1N4148W", "C83528", "—", "button / latch steering"],
            ["D10", "BZV55B3V0", "—", "3.0 V", "GPIO sense clamp"],
            ["R13", "resistor 0805", "—", "470 Ω", "gate bleed — the whole fix"],
            ["C11", "220 µF", "C2162971", "—", "load decoupling"],
        ]
        y = table(fig, 0.08, y - 0.034, [0.075, 0.155, 0.13, 0.12, 0.36], rows,
                  row_h=0.0205, size=7.0)
        y = body(fig,
                 "R13 is the one part this report actually changes, and it is worth being "
                 "explicit that the earlier proposal of two 2.2 kΩ in parallel was a mistake of "
                 "economy: it saved a cent and cost the circuit its robustness. The 470 Ω part "
                 "is a new line on the BOM and buys 45 °C of junction at the envelope top. That "
                 "argues for itself.", y - 0.026, width=112)
        footer(fig, 2)
        pdf.savefig(fig)
        plt.close(fig)

        # ===================================================== page 3 · images
        fig = page()
        y = h1(fig, "1 · The circuit as built, and as simulated")
        y = image_fit(fig, ROOT / "References" / "Proposed circuit.jpg", y,
                      width=0.66, max_h=0.30,
                      cap="The KiCad proposal — voltage source constrainer. Q1 delivers V_EN, the "
                          "primary OR input; D9 and the Q3/Q4 gates sit on VUSB, the secondary; "
                          "VCC is the output. R13 is the 470 Ω gate bleed.")
        y = image_fit(fig, ROOT / "References" / "abstracted_ltspice_schem.jpg", y - 0.014,
                      width=0.84, max_h=0.30,
                      cap="The LTspice abstraction behind every number in this report. Cell "
                          "100 mΩ / 100 nH, USB cable 300 mΩ / 1 µH, 220 µF with 160 mΩ ESR, and "
                          "a fixed current sink so a 2 A test still carries 2 A when the rail collapses.")
        y = body(fig,
                 "Read the two together: the KiCad board gives D9 as an ORing diode and R13 as "
                 "the only gate bleed, and the simulation adds nothing that is not on the board "
                 "— except Rfb, a 100 kΩ model-only element used to probe the gate node. At "
                 "100 kΩ it injects 27 µA against roughly 1 mA of reverse leakage, so it does "
                 "not change the result; omitting it changes nothing measurable.",
                 y - 0.028, width=112)
        footer(fig, 3)
        pdf.savefig(fig)
        plt.close(fig)

        # ================================================= page 4 · efficiency
        fig = page()
        y = h1(fig, "2 · Efficiency — the battery path is fine, the USB path is not")
        y = body(fig,
                 f"At 1 A and 25 °C the battery path dissipates {CORNERS[25]['Q1']*1e3:.0f} mW in "
                 f"Q1 plus {(CORNERS[25]['pair'])*1e3:.0f} mW in the pair; the USB path "
                 f"dissipates {USB[(1,25)]['Pd1']*1e3:.0f} mW in D9 alone, for the same 1 A. That "
                 f"asymmetry is the most consequential single fact in the study: the circuit gives "
                 f"up {(100-circ_batt(CORNERS[25])*100):.1f} % on the battery and "
                 f"{(100-usb_circ(1,25)*100):.1f} % on USB.", y, width=112)

        r1a, r2a, r2b = CORNERS[25], ROWS[25], ROWS[50]
        rows = [
            ["Path", "PMOS", "D9", "Circuit loss", "Circuit eff.", "Harness costs"],
            ["battery, 1 A / 25 °C", f"{(r1a['Q1']+r1a['pair'])*1e3:.0f} mW", "1.3 mW",
             f"{(r1a['Q1']+r1a['pair'])*1e3 + 1.3:.0f} mW", f"{circ_batt(r1a)*100:.1f} %",
             f"−{harness_pts(r1a):.1f} points (cell 101 mΩ)"],
            ["battery, 2 A / 25 °C", f"{(r2a['Q1']+r2a['pair'])*1e3:.0f} mW", "1.1 mW",
             f"{(r2a['Q1']+r2a['pair'])*1e3 + 1.1:.0f} mW", f"{circ_batt(r2a)*100:.1f} %",
             f"−{harness_pts(r2a):.1f} points"],
            ["battery, 2 A / 50 °C", f"{(r2b['Q1']+r2b['pair'])*1e3:.0f} mW", "1.0 mW",
             f"{(r2b['Q1']+r2b['pair'])*1e3 + 1.0:.0f} mW", f"{CIRC50*100:.1f} %",
             f"−{harness_pts(r2b):.1f} points"],
            ["USB, 1 A / 25 °C", "0.1 mW", f"{USB[(1,25)]['Pd1']*1e3:.1f} mW",
             f"{USB[(1,25)]['Pd1']*1e3 + 0.1:.1f} mW", f"{usb_circ(1,25)*100:.1f} %",
             f"−{usb_harness_pts(1,25):.1f} points (cable 301 mΩ)"],
            ["USB, 2 A / 25 °C", "0.1 mW", f"{USB[(2,25)]['Pd1']*1e3:.1f} mW",
             f"{USB[(2,25)]['Pd1']*1e3 + 0.1:.1f} mW", f"{usb_circ(2,25)*100:.1f} %",
             f"−{usb_harness_pts(2,25):.1f} points"],
            ["USB, 2 A / 50 °C", "0.1 mW", f"{USB[(2,50)]['Pd1']*1e3:.1f} mW",
             f"{USB[(2,50)]['Pd1']*1e3 + 0.1:.1f} mW", f"{usb_circ(2,50)*100:.1f} %",
             f"−{usb_harness_pts(2,50):.1f} points"],
        ]
        y = table(fig, 0.08, y - 0.030, [0.185, 0.09, 0.10, 0.105, 0.105, 0.255], rows,
                  row_h=0.0225, size=7.0)
        y = body(fig,
                 "The last column is the one that gets forgotten. The harness is pure resistance, "
                 "so it scales with I² while the circuit's loss does not: at 1 A it costs "
                 f"{harness_pts(CORNERS[25]):.1f} points on the battery and "
                 f"{usb_harness_pts(1,25):.1f} on USB, and at 2 A it costs "
                 f"{harness_pts(ROWS[50]):.1f} and {usb_harness_pts(2,50):.1f}. The circuit is "
                 f"{usb_circ(2,25)*100:.1f} % efficient at 2 A on USB, and the cable then takes "
                 "another ten points off that — before anyone measures the supply. Every figure in "
                 "this report quotes the circuit; where a system number is wanted, subtract the "
                 "last column.", y - 0.028, width=112)

        y = h2(fig, "The accounting is trustworthy", y - 0.034)
        y = body(fig,
                 f"At 2 A and 50 °C the cell delivers {R50['Pcell']:.3f} W. The load takes "
                 f"{R50['Pout']:.3f} W, the PMOS chain {R50['Ptot']*1e3:.0f} mW, the cell's own "
                 f"resistance {RB_HARNESS * R50['Ibatt']**2 * 1e3:.0f} mW and D9's reverse "
                 f"leakage about 3 mW — which closes to within 0.3 %. The gate network is under a "
                 f"milliwatt on battery, because the node sits at {R50['Vusb']:.2f} V.", 
                 y - 0.020, width=112)

        y = h2(fig, "The harness is the bigger lever at current", y - 0.034)
        rows = [
            ["loss term", "1 A / 25 °C", "2 A / 50 °C", "scales as"],
            ["PMOS chain", "193 mW", "851 mW", "I² but through a bias that moves with T"],
            ["cell internal resistance (101 mΩ)", "102 mW", "406 mW", "I², fixed"],
            ["USB cable (301 mΩ)", "302 mW", "1220 mW", "I², fixed"],
        ]
        y = table(fig, 0.08, y - 0.016, [0.30, 0.14, 0.14, 0.26], rows, row_h=0.0225, size=7.0)
        y = body(fig,
                 "The cable overtakes the whole PMOS chain between 1 A and 2 A, and it is the one "
                 "term that cannot be improved by choosing a better transistor. At 2 A the "
                 f"harness takes {usb_harness_pts(2,50):.1f} points off the USB path — more than "
                 "the front-end silicon costs in the first place.", y - 0.026, width=112)
        footer(fig, 4)
        pdf.savefig(fig)
        plt.close(fig)

        # ==================================== page 5 · temperature stability
        fig = page()
        y = h1(fig, "3 · Temperature stability — bias collapse")
        y = body(fig,
                 "This is the core critique of the current circuit. The pair's loss does not rise "
                 "because silicon gets hotter; it rises because the gate node floats upward. "
                 "With USB absent the only current into that node is D9's reverse leakage from "
                 "the load, and the node is held down by R13 alone. As temperature rises the "
                 "leakage rises, the node rises, the drive collapses, and the pair conducts "
                 "worse — which raises the drop, which raises the leakage further. The circuit has "
                 "no defined operating point for its own bias, and that, not the silicon, is why "
                 "it degrades.", y, width=112)
        y = image_fit(fig, tj_png, y - 0.024, width=0.84, max_h=0.30)
        y = body(fig,
                 f"Q1 is almost flat across the whole sweep, 243.7 mW at 0 °C to 275.7 mW at "
                 f"85 °C, because its gate is hard-driven by Q2 against a 100 kΩ pull-up and its "
                 f"RDS(on) is a defined number. The pair carries the rest: 502 mW at 0 °C, "
                 f"589 mW at 50 °C, 698 mW at 70 °C. With a 470 Ω bleed even 85 °C only reaches "
                 f"1017 mW in the pair and a 154 °C junction — the cliff that dominated earlier "
                 f"work simply does not arrive inside a plausible range.",
                 y - 0.028, width=112)

        rows = [["T  (470 Ω)", "V(VUSB)", "VGS pair", "Q4", "Tj(Q4)", "eff"]]
        for t in (0, 25, 40, 50, 70, 85):
            r = ROWS[t]
            rows.append([f"{t} °C", f"{r['Vusb']:.3f} V",
                         f"{r['Vgs']:.2f} V".replace("-", "−"),
                         f"{r['Q4']*1e3:.0f} mW", f"{r['TjQ4']:.0f} °C",
                         f"{r['eff']*100:.1f} %"])
        y = table(fig, 0.08, y - 0.030, [0.075, 0.10, 0.105, 0.105, 0.105, 0.085], rows,
                  row_h=0.0215, size=7.0)
        y = caption(fig,
                    "The 70 °C and 85 °C rows are outside the envelope and are shown to bound "
                    "the behaviour. Compare this table with the 1 kΩ version in the 05D report: "
                    "the mechanism is the same, the magnitude is not.", y - 0.024)
        footer(fig, 5)
        pdf.savefig(fig)
        plt.close(fig)

        # ================================== page 6 · mechanism and the cliff
        fig = page()
        y = h1(fig, "3 · Proof of the mechanism, and what a stronger bleed buys")
        y = body(fig,
                 "The stiff-gate diagnostic separates the two effects. Holding the pair's gates "
                 "at 0 V by an ideal source removes the leakage bias entirely and leaves only "
                 "temperature: the pair is then 516 mW at 25 °C, 537 mW at 50 °C and 568 mW at "
                 "85 °C, with a junction of 121 °C. Temperature alone costs about 10 %. The "
                 "leakage-driven bias costs the rest — and the bleed resistor is what sets the "
                 "exchange rate.", y, width=112)
        y = image_fit(fig, mech_png, y - 0.026, width=0.84, max_h=0.24)
        y = body(fig,
                 "The mechanism is self-limiting, which is why the circuit looks stable until it "
                 "is not. As the gate node rises the pair turns off, the load voltage falls and "
                 "D9's reverse voltage shrinks — so the leakage saturates near 2 mA instead of "
                 "running away. With a weak bleed that saturation is enough to take VGS to "
                 "−1.43 V against a −0.9 V threshold, at which point the pair can no longer pass "
                 "2 A, Q4 absorbs the difference and the rail collapses rather than settling. "
                 "With 470 Ω the same leakage raises the node to only 0.62 V at 50 °C, VGS stays "
                 "at −3.1 V, and none of that happens.", y - 0.028, width=112)

        y = h2(fig, "What this means for the four criteria", y - 0.034)
        rows = [
            ["criterion", "result with the 470 Ω bleed"],
            ["efficiency", "86.1 → 84.9 % across 0–50 °C (−1.2 points); 79.6 % still at 85 °C"],
            ["temperature stability", "degrades by bias, so it is fixed by the bleed, not by cooling"],
            ["load driving limits", "125 °C at 73.9 °C ambient — outside the 50 °C envelope"],
            ["shelf life", "unaffected — the leakage path only carries current while powered"],
        ]
        y = table(fig, 0.08, y - 0.016, [0.155, 0.685], rows, row_h=0.0225, size=7.0)
        y = body(fig,
                 "The practical consequence is that R13 is the only thermal design knob that "
                 "matters, and it is non-monotonic: past 2.2 kΩ a larger resistor makes the node "
                 "float higher and the junction hotter, which is the opposite of the intuition "
                 "that a bigger bleed is safer.", y - 0.026, width=112)
        footer(fig, 6)
        pdf.savefig(fig)
        plt.close(fig)

        # ================================================ page 7 · shelf life
        fig = page()
        y = h1(fig, "4 · Battery shelf life")
        y = body(fig,
                 "The selector's best property is that it draws nothing when the board is off. "
                 "Q1 and Q2 are both off, the battery is isolated, and the residual is leakage "
                 "through the silicon rather than through a bias network.", y, width=112)
        rows = [
            ["state", "battery current", "note"],
            ["before power-up (5 ms)", "5.408 nA", "load at 14.4 µV; Q1 and Q2 both off"],
            ["after shutdown (199 ms)", "5.57 nA", "load decayed to 3.23 µA"],
            ["circuit-only life", "≈ 42 300 years", "2000 mAh ÷ 5.4 nA — a meaningless number, deliberately"],
            ["practical, 2–3 %/month", "23–35 months to 50 %", "cell self-discharge sets the real limit"],
            ["practical, to 90 %", "3.5–5 months", "BMS quiescent current usually dominates even this"],
        ]
        y = table(fig, 0.08, y - 0.030, [0.22, 0.17, 0.45], rows, row_h=0.0235, size=7.0)
        y = body(fig,
                 "Quoting both numbers is the point. The circuit-only figure proves the design "
                 "adds nothing measurable to the drain; the practical figure is what anyone "
                 "actually experiences. Reporting only the first would be dishonest, and "
                 "reporting only the second would hide the design work.", y - 0.028, width=112)
        y = body(fig,
                 "One thing worth noting about the 470 Ω change: the bleed only carries current "
                 "when the board is awake, so it does not touch this section at all. On battery "
                 "the gate node sits near 0 V and R13 dissipates under a milliwatt. The 39 mW it "
                 "draws is on the USB side, where the power is external.", y - 0.020, width=112)

        y = h2(fig, "The load decoupling earns its place here too", y - 0.034)
        e25, e50 = EVENT[25], EVENT[50]
        rows = [
            ["event (2 A)", "at 25 °C", "at 50 °C", "what it proves"],
            ["10 ms button press", f"{e25['surge10']:.2f} A peak", f"{e50['surge10']:.2f} A peak",
             "C11 charging through its own ESR"],
            ["50 ms USB plug-in", f"{e25['inrush50']:.2f} A peak", f"{e50['inrush50']:.2f} A peak",
             "inrush through the 1.5 m cable model"],
            ["60 ms USB removal", f"{e25['pk60']:.2f} A peak", f"{e50['pk60']:.2f} A peak",
             "handover current into the load"],
            ["60 ms back-charge", f"{e25['min60']*1e3:.0f} mA".replace("-", "−"),
             f"{e50['min60']*1e3:.0f} mA".replace("-", "−"),
             "current pushed back into the cell"],
            ["60–62 ms rail minimum", f"{e25['vload_min60']:.3f} V", f"{e50['vload_min60']:.3f} V",
             "no brownout; the MCU rides through"],
        ]
        y = table(fig, 0.08, y - 0.016, [0.20, 0.115, 0.115, 0.325], rows, row_h=0.0235, size=7.0)
        y = body(fig,
                 "The rail never drops more than about 0.5 V even at the 60 ms handover, and the "
                 "back-charge into the cell is three milliamps rather than an ampere — a single "
                 "220 µF and no second bank is enough for this load. That is the argument for "
                 "C11, and it is why no comparator, no soft-start and no firmware intervention is "
                 "needed at the switchover.", y - 0.028, width=112)

        y = box(fig, y - 0.032, [
            "A 220 µF bank that holds the rail through a handover also stores energy, and that "
            "energy has to go somewhere during a hot-plug. On this 4.2 V rail a single 220 µF "
            "holds about 1.7 mJ at 3.96 V, and the inrush into it is a "
            f"{e50['surge10']:.1f} A event at 50 °C. Benign, and measured rather than assumed.",
            "Scale it and it stops being benign: the same 220 µF at 14.2 V would store 22 mJ and "
            "the inrush would run 34–48 A. That is why the 15 V variant of this circuit needs a "
            "different answer rather than a bigger capacitor.",
        ], title="The other side of decoupling", ec=GOLD, fc="#fbf3e6")
        footer(fig, 7)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================ page 8 · load driving limits
        fig = page()
        y = h1(fig, "5 · Load driving limits")
        y = body(fig,
                 "The envelope is 0–50 °C at 2 A, and 50 °C is set by the battery rather than "
                 "by the electronics. Against that, the discrete selector is limited by Q4's "
                 "junction — and with the right bleed the limit falls outside the envelope "
                 "entirely.", y, width=112)
        rows = [
            ["limit", "ambient where reached (470 Ω)", "headroom at 50 °C"],
            ["Tj = 150 °C — AO3401A absolute rating", f"{CROSS['150.0']:.1f} °C", f"{headroom(150):.1f} °C"],
            ["Tj = 125 °C — industrial, pass/fail line", f"{CROSS['125.0']:.1f} °C", f"{headroom(125):.1f} °C"],
            ["Tj = 100 °C — conservative sensitivity", f"{CROSS['100.0']:.1f} °C", f"{headroom(100):.1f} °C"],
        ]
        y = table(fig, 0.08, y - 0.030, [0.40, 0.24, 0.18], rows, row_h=0.0235, size=7.0)
        y = body(fig,
                 "Every one of those crossings is above the envelope. That is the change the "
                 "bleed makes: with 1.1 kΩ the 100 °C crossing sat at 52.8 °C and the design only "
                 "just passed a conservative rule; with 470 Ω the same crossing is at 60.0 °C and "
                 "the design has 10 °C of ambient in hand even under the strictest of the three.",
                 y - 0.028, width=112)
        y = body(fig,
                 "05F (§5b) is the full map behind that statement: 0.5–3 A and 25–95 °C on the "
                 "1 kΩ 05D baseline. It puts the 100 °C safe load at 2.87 A/25 °C, 2.14 A/50 °C, "
                 "1.04 A/75 °C and none at 85–95 °C; 3 A stays inside 150 °C only below 47 °C.",
                 y - 0.018, width=112)

        y = h2(fig, "R13 is the only lever, and it is non-monotonic", y - 0.034)
        rows = [
            ["gate bleed", "Q4 @50 °C", "Tj @50 °C", "Tj = 150 °C at", "loss on USB"],
            ["470 Ω   ← shipped", "298 mW", "87.3 °C", "83.4 °C ambient", "39.2 mW"],
            ["733 Ω = 3 × 2.2 kΩ", "319 mW", "89.9 °C", "72.0 °C", "25.2 mW"],
            ["1.1 kΩ = 2 × 2.2 kΩ", "358 mW", "94.7 °C", "67.5 °C", "16.8 mW"],
            ["1.5 kΩ", "420 mW", "102 °C", "60.7 °C", "12.3 mW"],
            ["2.2 kΩ (previous)", "655 mW", "132 °C", "51.5 °C", "8.4 mW"],
            ["3.3 kΩ", "1.97 W", "296 °C", "41.6 °C", "5.6 mW"],
            ["4.7 kΩ", "2.49 W", "361 °C", "30.1 °C", "3.9 mW"],
        ]
        y = table(fig, 0.08, y - 0.016, [0.235, 0.105, 0.105, 0.135, 0.10], rows,
                  row_h=0.0215, size=7.0)
        y = body(fig,
                 "Below 1 kΩ the return flattens; above 2.2 kΩ it inverts. 470 Ω costs 39 mW of "
                 "static loss on USB against the 2.2 kΩ original's 8.4 mW — but it costs it where "
                 "power is external, and it buys 45 °C of junction at the envelope top.",
                 y - 0.026, width=112)
        footer(fig, 8)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================ page 9 · which transistor is actually fitted
        fig = page()
        y = h1(fig, "5 · Which transistor is fitted — and what it changes")
        y = body(fig,
                 "Every other number in this report uses the AO3401A model, and AO3401A is the "
                 "next batch. The part on the assembled boards is the XR5P04 (LCSC C42456992). "
                 "At nominal drive the two are interchangeable — the XR5P04 is marginally the "
                 "better conductor. They are not interchangeable here, because this circuit's "
                 "gate drive collapses with temperature, and the two parts have very different "
                 "thresholds.", y, width=112)
        rows = [
            ["part", "VGS(th) typ", "VGS(th) max", "Rd + Rs", "RDS(on) @ −4.5 V"],
            ["AO3401A — modelled, next batch", "−0.9 V", "−1.3 V", "43.5 mΩ", "60 mΩ"],
            ["XR5P04 — fitted on assembled boards", "−1.6 V", "−2.5 V", "39.0 mΩ", "62 mΩ"],
        ]
        y = table(fig, 0.08, y - 0.028, [0.315, 0.115, 0.115, 0.105, 0.15], rows,
                  row_h=0.0235, size=7.0)
        y = body(fig,
                 f"At 2 A / 50 °C the gate node sits at {R50['Vusb']:.2f} V against a 3.73 V "
                 "source, so |VGS| is only 3.11 V. Subtract a 0.9 V threshold and 2.2 V of "
                 "overdrive remains; subtract 2.5 V and 0.6 V does. The loss is what that "
                 "difference predicts.", y - 0.028, width=112)

        y = h2(fig, "Q4 junction at 50 °C ambient, shipped 470 Ω bleed", y - 0.034)
        rows = [["part", "at 1 A", "at 2 A", "100 °C reached at (1 A)", "100 °C at (2 A)"]]
        for part, label in ((FUTURE, "AO3401A (next batch)"),
                            ("XR5P04", "XR5P04 typical"),
                            ("XR5P04_WC", "XR5P04 max threshold")):
            c1 = swapcross(part, 1.0, 100.0)
            c2 = swapcross(part, 2.0, 100.0)
            rows.append([label,
                         f"{swaprow(part,1.0,50)['TjQ4']:.1f} °C",
                         f"{swaprow(part,2.0,50)['TjQ4']:.0f} °C",
                         f"{c1:.1f} °C ambient" if c1 else "not reached",
                         f"{c2:.1f} °C" if c2 else "not reached"])
        y = table(fig, 0.08, y - 0.016, [0.225, 0.10, 0.10, 0.20, 0.165], rows,
                  row_h=0.0235, size=7.0)
        y = body(fig,
                 "The fitted part is comfortable at 1 A and marginal at 2 A — and at its "
                 "worst-case threshold it is not viable at 2 A at all. Even the "
                 f"maximum-threshold XR5P04 reaches only "
                 f"{swaprow('XR5P04_WC',1.0,50)['TjQ4']:.1f} °C at 1 A / 50 °C, with the 100 °C "
                 "line still "
                 f"{swapcross('XR5P04_WC',1.0,100.0) - 50:.1f} °C of ambient away. At 2 A that "
                 "same part is already 122 °C at 25 °C ambient and heading for runaway, so 2 A is "
                 "not a question of margin for the fitted transistor.", y - 0.026, width=112)

        y = h2(fig, "The operating rule this produces", y - 0.034)
        rows = [
            ["build", "transistor", "qualified load", "Q4 at 50 °C ambient"],
            ["assembled boards", "XR5P04", "1 A", f"{swaprow('XR5P04_WC',1.0,50)['TjQ4']:.1f} °C worst case"],
            ["next batches", "AO3401A", "2 A", f"{swaprow(FUTURE,2.0,50)['TjQ4']:.1f} °C"],
        ]
        y = table(fig, 0.08, y - 0.016, [0.19, 0.13, 0.145, 0.20], rows, row_h=0.0235, size=7.0)
        y = body(fig,
                 "Both builds keep the 470 Ω bleed. It is doing more work than the earlier "
                 "analysis credited it with: on the fitted part it is the difference between a "
                 "1 A board that runs at 60 °C and one that collapses.", y - 0.026, width=112)

        y = box(fig, y - 0.030, [
            "The assembled boards are qualified at 1 A, not 2 A. At the 50 °C envelope top the "
            "worst-case-threshold XR5P04 sits at 74 °C and the typical part at 60 °C. The 2 A "
            "operating point returns with the AO3401A batch.",
        ], title="Statement for the record", ec=OK, fc="#f1f7f3")
        y = caption(fig,
                    "Both XR5P04 variants are hand fits, not vendor models — the threshold spread "
                    "is a datasheet bound applied to a fitted RDS(on) curve, not two measured "
                    "parts. First-order 125 °C/W junctions throughout.", y - 0.018)
        footer(fig, 9)
        pdf.savefig(fig)
        plt.close(fig)

        # ==================================== page 9 · why 470 Ω, robustness
        fig = page()
        y = h1(fig, "5 · Why 470 Ω — the bleed against an uncertain leakage")
        y = body(fig,
                 "The nominal junction is not the deciding argument; the response to a leakage "
                 "model that is wrong is. `SS34_leak5.lib` in this workspace is the same fit with "
                 "Isr raised from 0.2 mA to 1 mA, a 5× error against a parameter already quoted "
                 "at the datasheet maximum. Sweeping the three candidate bleeds against both "
                 "models gives the following.", y, width=112)

        rows = [
            ["gate bleed", "Tj @50 °C, nominal", "Tj @50 °C, 5× leakage", "outcome at 5×"],
            ["470 Ω   ← shipped", f"{B470[50]['TjQ4']:.1f} °C", f"{L470[50]['TjQ4']:.1f} °C",
             "hot, but still delivering 2 A"],
            ["733 Ω = 3 × 2.2 kΩ", f"{B733[50]['TjQ4']:.1f} °C", f"{L733[50]['TjQ4']:.1f} °C",
             "collapses — 60 % efficiency"],
            ["1.1 kΩ = 2 × 2.2 kΩ", f"{B1100[50]['TjQ4']:.1f} °C", f"{L1100[50]['TjQ4']:.1f} °C",
             "collapses — 55 % efficiency"],
        ]
        y = table(fig, 0.08, y - 0.030, [0.20, 0.155, 0.175, 0.29], rows, row_h=0.0235, size=7.0)
        y = body(fig,
                 "The difference is qualitative, not marginal. At a 5× leakage error the 470 Ω "
                 "build runs at 138.9 °C — it fails the 125 °C criterion and it is uncomfortably "
                 "hot, but it still passes 2 A and the board keeps working. The two "
                 "part-reusing options do not degrade; they collapse, because their gate node "
                 "reaches the source and the pair stops conducting. One of those outcomes is a "
                 "service note and the other is a field return.", y - 0.028, width=112)

        y = h2(fig, "Where the 5× number comes from", y - 0.034)
        y = body(fig,
                 "It is a stress case, not a prediction. The model's Isr = 0.2 mA already "
                 "produces about 0.52 mA at 25 °C, which is the datasheet *maximum* for an SS34 "
                 "rather than a typical value; 5× that is roughly double the 5 mA the datasheet "
                 "allows at 125 °C. It is the right way to choose a resistor precisely because it "
                 "is unrealistic: the question is not what happens if the model is right, but "
                 "which way the circuit fails when it is wrong.", y - 0.018, width=112)

        y = box(fig, y - 0.032, [
            "470 Ω costs one cent, one BOM line and 39 mW on USB. It buys 45 °C of junction "
            "against the previous value, 10 °C of ambient headroom under the strictest derating "
            "rule, and a graceful rather than a catastrophic response to the one parameter this "
            "study cannot pin down. That is the whole case, and it does not need a stronger one.",
        ], title="The recommendation", ec=OK, fc="#f1f7f3")
        footer(fig, 9)
        pdf.savefig(fig)
        plt.close(fig)

        # ================== page 10 · efficiency across the envelope + corners
        fig = page()
        y = h1(fig, "5 · Efficiency across the envelope")
        y = image_fit(fig, eff_png, y - 0.004, width=0.84, max_h=0.26)
        y = body(fig,
                 f"The shipped bleed keeps the curve flat inside the envelope: "
                 f"{circ_batt(ROWS[0])*100:.1f} % at 0 °C to {CIRC50*100:.1f} % at 50 °C, a "
                 f"1.3-point loss. The 1.1 kΩ option bends earlier and is 29 points down by "
                 f"85 °C. This is what a leakage-biased gate looks like when it is plotted "
                 f"against temperature: a design that appears adequate until it is not.",
                 y - 0.026, width=112)

        y = h2(fig, "Efficiency at the four corners", y - 0.036)
        rows = [
            ["corner", "battery circuit", "USB circuit"],
            ["1 A / 25 °C", f"{circ_batt(CORNERS[25])*100:.1f} %", f"{usb_circ(1,25)*100:.1f} %"],
            ["2 A / 25 °C", f"{circ_batt(ROWS[25])*100:.1f} %", f"{usb_circ(2,25)*100:.1f} %"],
            ["1 A / 50 °C", f"{circ_batt(CORNERS[50])*100:.1f} %", f"{usb_circ(1,50)*100:.1f} %"],
            ["2 A / 50 °C", f"{CIRC50*100:.1f} %", f"{usb_circ(2,50)*100:.1f} %"],
        ]
        y = table(fig, 0.08, y - 0.016, [0.18, 0.26, 0.26], rows, row_h=0.0235, size=7.0)
        y = body(fig,
                 "Read the columns in opposite directions. The battery path loses 4.9 points when "
                 "the load doubles and 0.8 points going from 25 to 50 °C at 2 A. The USB path "
                 "loses 2.2 points with the load, then gains 1.5 from 25 to 50 °C, because a "
                 "Schottky's forward drop falls as it heats. The two paths degrade for different "
                 "reasons — resistance for the battery, negative Vf tempco for the diode — and "
                 "neither of them is the bias collapse that used to dominate this chart.",
                 y - 0.028, width=112)
        y = caption(fig,
                    "Harness losses are excluded here and listed in §2. Every value in this "
                    "report comes from the 05D deck, the §5b 05F matrix built on it, or earlier "
                    "scripts in the same family.", y - 0.020)
        footer(fig, 10)
        pdf.savefig(fig)
        plt.close(fig)

        # ======================= page 11 · the 05F load x temperature map
        fig = page()
        y = h1(fig, "5b · The 0.5–3 A × 25–95 °C map (circuit 05F)")
        y = body(fig,
                 "05F extends the 2 A corner to the full envelope: 156 transient points, "
                 "0.5–3 A in 100 mA steps at 25, 40, 50, 75, 85 and 95 °C. It uses the 05D "
                 "single-channel path with R1 = 1 kΩ (the report's R13) and a fixed sink, so a "
                 "rail collapse is recorded rather than folded back; battery at 31 ms, USB/D1 "
                 "at 56 ms, first-order Tj.", y, width=112)
        y = image_fit(fig, f05_png, y - 0.018, width=0.84, max_h=0.26,
                      cap="Left: Q4 junction over the full matrix. Right: the load that stays "
                          "inside the 100 °C and 150 °C limits, with the 2.7 V rail floor. "
                          "The 3 A line is the sweep ceiling, not a measured pass above 3 A.")
        rows = [["ambient", "safe: Tj ≤ 100 °C", "rated: Tj ≤ 150 °C", "Q4 at 3 A"]]
        for t in (25, 40, 50, 75, 85, 95):
            bd = F05["boundaries"][str(t)]
            q4 = next(r["TjQ4"] for r in F05["rows"]
                      if r["T"] == t and r["I"] == 3.0)
            def _ld(v):
                return "none" if v <= 0 else f"{v:.2f} A"
            rows.append([f"{t} °C", _ld(bd["max_load_safe"]),
                         _ld(bd["max_load_rated"]), f"{q4:.0f} °C"])
        y = table(fig, 0.08, y - 0.024, [0.12, 0.20, 0.20, 0.12], rows,
                  row_h=0.0185, size=6.9)
        y = body(fig,
                 "At 25 °C the 100 °C safe load is 2.87 A and 3 A is 108 °C; at 50 °C it is "
                 "2.14 A and 156 °C; at 75 °C 1.04 A and 209 °C at 2 A. No point at 85–95 °C "
                 "meets 100 °C, and at 95 °C even 0.5 A is 159 °C. 3 A stays inside 150 °C only "
                 "below 47.3 °C. The SS34 is not first — 95 °C at 3 A/25 °C, 141 °C at "
                 "3 A/95 °C — but 3 A is exactly its rating. Efficiency at 3 A falls "
                 "77.8 → 41.8 %.", y - 0.026, width=112)
        y = box(fig, y - 0.030, [
            "This page is the 1 kΩ 05D baseline, not the shipped 470 Ω board. The 470 Ω bleed "
            "is worth 6 °C at 2 A/50 °C (87 °C against 93 °C) and moves the 2 A/150 °C crossing "
            "from 70.0 to 83.4 °C, so the 1–2 A envelope is better than this map. It does not "
            "rescue 3 A at 85–95 °C: 470 Ω is already 154 °C at 2 A/85 °C, 4 °C over the "
            "rating, and 3 A needs an active gate or a selector IC.",
        ], title="Read this against the shipped 470 Ω build", ec=GOLD, fc="#fbf3e6")
        footer(fig)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================ page 11 · circuit 5B
        fig = page()
        y = h1(fig, "6 · Does inverting the order help?  (circuit 5B)")
        y = body(fig,
                 "Circuit 5B asked whether swapping Q3 and Q4 improved anything. The 05B "
                 "schematic is a clone of 05D with Q3's drain and source exchanged — drain to the "
                 "mid node, source and body to Q1S — while Q4, Q1/Q2, R13, D9 and every source "
                 "model are untouched. That is the smallest possible version of the inversion, "
                 "which makes it the fairest test.", y, width=112)
        rows = [["case", "05D (Q3 as built)", "05B (Q3 reversed)", "difference"]]
        for t in (0, 25, 40, 50, 70, 85):
            a, b = pair05d(t), B5ROW[t]["pair"]
            rows.append([f"2 A / {t} °C", f"{a*1e3:.1f} mW", f"{b*1e3:.1f} mW",
                         f"{(b-a)*1e3:+.2f} mW" if abs((b - a) * 1e3) >= 0.5 else "none"])
        for t in (25, 50):
            c = CORNERS[t]
            a = (c["Vq1s"] - c["Vload"]) * c["Iload"]
            b = B5CORN[t]["pair"]
            rows.append([f"1 A / {t} °C", f"{a*1e3:.1f} mW", f"{b*1e3:.1f} mW",
                         f"{(b-a)*1e3:+.2f} mW" if abs((b - a) * 1e3) >= 0.5 else "none"])
        y = table(fig, 0.08, y - 0.030, [0.17, 0.22, 0.22, 0.15], rows, row_h=0.0235, size=7.0)
        y = body(fig,
                 "The two builds are the same circuit in every measurable sense: pair loss matches "
                 "to a tenth of a milliwatt, and so does the mid-node voltage — "
                 f"{ROWS[25]['Vmid']:.4f} V in both at 25 °C. Q3 carries the same current in "
                 "either orientation, and the channel resistance it presents does not depend on "
                 "which end is called the drain.", y - 0.028, width=112)

        e25 = B5ROW[25]
        y = h2(fig, "The blocking test agrees — including under load", y - 0.034)
        y = body(fig,
                 f"At 56 ms USB is plugged and the pair must be off, so the battery current is "
                 f"leakage. At 2 A both pass {e25['Ibatt_56']*1e3:.3f} mA and hold the load at "
                 f"{e25['Vload_56']:.4f} V. Exchanging a drain and source moves the body diode, so "
                 "it is worth stressing: raise the load until the rail sags well below the cell.",
                 y - 0.018, width=112)
        rows = [
            ["load with USB present", "05D battery current", "05B battery current", "05D / 05B rail"],
            ["2 A", "0.042 mA", "0.042 mA", "3.880 / 3.880 V"],
            ["4 A", "0.372 mA", "0.372 mA", "3.098 / 3.098 V"],
            ["5 A", "48.82 mA", "48.83 mA", "2.729 / 2.729 V"],
            ["6 A", "297.59 mA", "297.63 mA", "2.439 / 2.439 V"],
        ]
        y = table(fig, 0.08, y - 0.016, [0.19, 0.17, 0.17, 0.17], rows, row_h=0.0225, size=7.0)
        y = body(fig,
                 "Still indistinguishable, to 0.01 %. Both decks begin leaking once the rail sits "
                 "about 1.8 V below the cell — a shared property of the pair and the D9 path, not "
                 "a difference between the wirings. A hard fault that pulled the rail to zero "
                 "would need its own deck; that is a robustness question, not a reason to re-route.",
                 y - 0.026, width=112)

        y = box(fig, y - 0.024, [
            "Keep the PCB order as built. Reversing Q3 is not a design trade-off — it produces the "
            "same circuit, for conduction, for blocking, and for blocking under a 1.8 V rail sag.",
        ], title="Conclusion", ec=OK, fc="#f1f7f3")
        footer(fig, 11)
        pdf.savefig(fig)
        plt.close(fig)

        # ================================================== page 12 · verdict
        fig = page()
        y = h1(fig, "7 · Verdict — the assembled board, and the 2 A corner")
        y = body(fig,
                 "The same corner is reported several different ways in the source material, and "
                 "reconciling them is the most useful thing this report does. They are not "
                 "contradictory; they are different circuits.", y, width=112)
        rows = [
            ["configuration", "gate bleed", "D9", "Q4", "Tj(Q4)", "verdict"],
            ["shipped", "470 Ω", "1", f"{R50['Q4']*1e3:.0f} mW", f"{R50['TjQ4']:.1f} °C", "compliant, 23.9 °C headroom"],
            ["three 2.2 kΩ in parallel", "733 Ω", "1", "319 mW", "89.9 °C", "compliant, 16.0 °C"],
            ["two 2.2 kΩ in parallel", "1.1 kΩ", "1", "358 mW", "94.7 °C", "compliant, 12.6 °C"],
            ["previous value", "2.2 kΩ", "1", "655 mW", "132 °C", "fails a derated limit"],
            ["shipped, 5× leakage", "470 Ω", "1", f"{L470[50]['Q4']*1e3:.0f} mW",
             f"{L470[50]['TjQ4']:.1f} °C", "stress case — hot, not collapsed"],
        ]
        y = table(fig, 0.08, y - 0.030, [0.20, 0.12, 0.05, 0.08, 0.09, 0.255], rows,
                  row_h=0.0235, size=7.0)
        y = body(fig,
                 "The table above is the AO3401A case and it describes the next batch, not the "
                 "boards in the field. On the fitted XR5P04 the same 2 A corner is 96 °C at "
                 "typical threshold and unusable at max threshold — which is why the assembled "
                 "boards are held to 1 A. At 1 A the fitted part is comfortable: "
                 f"{swaprow('XR5P04',1.0,50)['TjQ4']:.1f} °C typical, "
                 f"{swaprow('XR5P04_WC',1.0,50)['TjQ4']:.1f} °C at worst-case threshold, both at "
                 f"50 °C ambient. The model predicts V(VUSB) = {R50['Vusb']:.3f} V at the 2 A "
                 f"corner, and a bench reading of that node is still the one measurement that "
                 f"would settle the leakage uncertainty.", y - 0.028, width=112)

        y = box(fig, y - 0.032, [
            f"Next batch at 2 A / 50 °C: Q4 at {R50['TjQ4']:.1f} °C, {CIRC50*100:.1f} % at the "
            f"circuit, {headroom(125):.1f} °C of ambient headroom on the 125 °C criterion and "
            f"{headroom(100):.1f} °C on the conservative 100 °C one — with the 470 Ω bleed, which "
            f"is what makes it comfortable rather than marginal. At the original 2.2 kΩ the same "
            f"corner is 132 °C. The assembled XR5P04 boards are qualified at 1 A, not 2 A.",
        ], title="Statement for the record", ec=OK, fc="#f1f7f3")

        y = h2(fig, "What would change this verdict", y - 0.036)
        rows = [
            ["change", "effect on the 2 A / 50 °C verdict"],
            ["leakage 5× the model at 50 °C", f"{L470[50]['TjQ4']:.0f} °C — exceeds 125 °C, still passes 2 A"],
            ["bleed reduced to 733 Ω (3 × 2.2 kΩ)", "89.9 °C nominal — compliant, but collapses at 5× leakage"],
            ["ambient raised to 55 °C", f"{ROWS[55]['TjQ4']:.1f} °C — still inside 125 °C"],
            ["gate bleed returned to 2.2 kΩ", "132 °C — fails any derated limit"],
        ]
        y = table(fig, 0.08, y - 0.016, [0.30, 0.54], rows, row_h=0.0225, size=7.0)
        y = body(fig,
                 "The verdict is robust to everything except the leakage model, which is exactly "
                 "the quantity the bench measurement resolves. That is a comfortable place for a "
                 "design to sit: one assumption, one measurement, and a documented consequence in "
                 "each direction.", y - 0.026, width=112)
        footer(fig, 12)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================= page 13 · forward path
        fig = page()
        y = h1(fig, "8 · Forward path")
        y = body(fig,
                 "The discrete solution is what ships and it meets its envelope with room. The "
                 "integrated option is recorded here because it removes a class of problem, not "
                 "because the discrete one is wrong.", y, width=112)
        rows = [
            ["", "discrete, as shipped", "TI TPS2121", "TI LM66200"],
            ["conducting element", "Q3 + Q4 + D9", "56 mΩ mux", "40 mΩ mux"],
            ["loss at 2 A / 50 °C", f"{R50['Ptot']*1e3:.0f} mW battery / 832 mW USB", "224 mW", "160 mW"],
            ["efficiency at 2 A / 50 °C", f"{CIRC50*100:.1f} % circuit", "≈ 93.7 % circuit", "≈ 94.5 % circuit"],
            ["junction at 50 °C ambient", f"{R50['TjQ4']:.1f} °C (Q4)", "≈ 66 °C", "≈ 78 °C"],
            ["quiescent", "0 (5.4 nA standby)", "300 µA, running only", "1.32 µA"],
            ["input range / current", "4.2 V cell, 5 V USB", "2.7–22 V, 4.5 A", "1.6–5.5 V, 2.5 A"],
            ["protection", "none", "adjustable ILIM, OV, PR1", "none"],
            ["cost", "already on the assembly", "≈ R$12", "≈ R$6"],
        ]
        y = table(fig, 0.08, y - 0.030, [0.19, 0.235, 0.20, 0.17], rows, row_h=0.0225, size=6.9)
        y = body(fig,
                 "Both integrated parts replace Q3/Q4, D9 and the whole bias network, so the "
                 "leakage-sensitive gate node ceases to exist — the mechanism is removed rather "
                 f"than compensated. The discrete is {CIRC50*100:.1f} % at 2 A against 93.7 %, "
                 f"and {R50['TjQ4']:.0f} °C against 66 °C, with no model assumption left to "
                 "characterise.", y - 0.028, width=112)
        y = body(fig,
                 "LM66200 deserves more than a footnote. At 40 mΩ it is the lowest-loss option "
                 "here — 160 mW at 2 A, far less at 1 A — with 1.32 µA quiescent, a smaller "
                 "package, and about half the TPS2121 price. Its 2.5 A / 5.5 V envelope was the "
                 "objection while 2 A was the target; at 1 A it carries 2.5× headroom and becomes "
                 "the natural part for this board. TPS2121 is right where 22 V or 4.5 A is "
                 "genuinely needed.", y - 0.014, width=112)
        y = body(fig,
                 "The cost comparison is narrow. The discrete chain costs a few cents and one "
                 "fewer part number, and it is a good thought experiment for understanding what a "
                 "priority mux is. What the integrated parts buy is margin, not efficiency: no "
                 "leakage-dependent bias node, a defined current limit and overvoltage behaviour, "
                 "and a junction that does not move with the fitted transistor's threshold spread.",
                 y - 0.014, width=112)

        y = h2(fig, "05E — the better-Q1 thought exercise", y - 0.032)
        y = body(fig,
                 "With the selector kept discrete, Q1 becomes the dominant loss, so Q1 is the "
                 "device worth upgrading. A DMP6023LE-13 in SOT-223 (60 V, 35 mΩ at VGS = "
                 "−4.5 V) would take Q1 from 262 mW to about 161 mW at 2 A / 50 °C. It does not "
                 "move the corner — Q4 still sets it — so it buys margin rather than capability, "
                 "and on Echoes that margin is not needed. Where it does pay is a heavier load: "
                 "at 3 A the AO3401A Q1 would be about 617 mW and 127 °C, against roughly 360 mW "
                 "and 72 °C for the SOT-223 part. That is the Marajoara case.",
                 y - 0.016, width=112)
        y = body(fig,
                 "It belongs on Q1 only: Q1's gate is driven to 0 V against a ~4.0 V source, "
                 "whereas the pair's gate sits at −3.1 V at 50 °C, and a part with a threshold "
                 "near 3 V would be a poor fit for a battery-driven gate that fades as the cell "
                 "empties. The 05E proposal is scoped to 5–20 V sources with TPS2121, which "
                 "avoids that entirely. 05E itself is a sketch — a copy of the 05D deck with Q1 "
                 "relabelled and an unconnected logic symbol named TPS2121 — so this is an "
                 "estimate and is labelled as one.", y - 0.016, width=112)

        y = h2(fig, "Marajoara_V3", y - 0.032)
        y = body(fig,
                 "The topology is the same — Q1/Q3/Q4 PMOS, the 2N7002 latch, SS34 ORing diodes "
                 "and 220 µF output capacitance — and so is the bleed: Marajoara already uses "
                 "470 Ω, as R22 rather than R13. The mechanism transfers, the recommended "
                 "value transfers, and the value it replaced does not need re-deriving. Its "
                 "surrounding network does differ — R13 is 10 kΩ there, R9/R10 are 10 kΩ, R1 is "
                 "100 kΩ — but those are not the gate bleed. Running at ≤40 °C leaves thermal "
                 "headroom regardless.", y - 0.016, width=112)
        footer(fig, 13)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================== page 14 · limitations and reproduction
        fig = page()
        y = h1(fig, "9 · Limitations and reproduction")
        y = body(fig,
                 "Everything below qualifies the numbers above, and none of it changes the "
                 "verdict. One source is deliberately absent: the original 05B folder, whose log "
                 "aborted on a stale .meas referencing a device M3 and which therefore holds no "
                 "measurements — §6 uses the new 05B schematic instead.", y, width=112)
        rows = [
            ["#", "limitation", "effect"],
            ["1", "Tj is first-order, ignoring self-heating feedback", "optimistic; 87.3 °C is a floor on the error"],
            ["2", "SS34 leakage is a hand fit (Isr 0.2 mA, Nr 4), not a vendor model",
             "bounded in §5 by a 5× stress sweep"],
            ["3", "fixed current sink rather than a folding-back regulator",
             "a heavier stress than the real load, in §5 and in the §5b 0.5–3 A map"],
            ["4", "R13 modelled as a resistor to GND", "the real D2 LED branch adds bleed above ~2 V — better"],
            ["5", "USB-path efficiency is measured at 56 ms on the same deck", "one rail state per run"],
            ["6", "generated cases still reference the pre-migration path", "no case is re-runnable from this copy"],
        ]
        y = table(fig, 0.08, y - 0.030, [0.025, 0.44, 0.375], rows, row_h=0.0285, size=6.9)
        y = body(fig,
                 f"The single measurement that would collapse the remaining uncertainty is "
                 f"V(VUSB) at 50 °C on a real board. The model predicts {R50['Vusb']:.3f} V with "
                 f"the shipped bleed; anything materially higher means the gate node is floating "
                 f"further than simulated and the junction estimate is optimistic.",
                 y - 0.028, width=112)

        y = h2(fig, "Reproduce", y - 0.032)
        y -= 0.022
        for cmd in ("python tools/gen_05_combined_data.py   # shipped 470 Ω family → report/data/",
                    "python tools/gen_05_bleed_matrix.py  # 470/733/1100 × nominal/5× leakage",
                    "python tools/gen_05_usb_and_order.py # USB path, events, 5B order on the 05D deck",
                    "python tools/gen_05F_cases.py --run --jobs 2  # 05F: 156-point map",
                    "python tools/analyze_05F.py          # 05F boundary and summary",
                    "python tools/build_combined_report.py  # figures and this PDF"):
            fig.text(0.08, y, cmd, fontsize=7.4, color=INK, family="DejaVu Sans Mono")
            y -= 0.017
        y = body(fig,
                 "LTspice is invoked in batch on self-contained .cir decks under report/cases/. "
                 f"The 1.1 kΩ control at 50 °C reproduces the published 05D summary exactly "
                 f"(Q4 {CTL['Q4']*1e3:.2f} mW, Tj {CTL['TjQ4']:.2f} °C), which is what validates "
                 f"the deck used for the shipped family.",
                 y - 0.020, width=112, size=7.9, color=MUTED)

        y = h2(fig, "Source documents", y - 0.030)
        for txt in (
            "README.md — workspace map and the narrative behind every circuit number",
            "schematics/04_load_switcher/README.md — the 1 A / 25 °C cold-start benchmark",
            "schematics/05C_load_switcher_drain_source_compare/README-05C.md — superseded by 05D; not cited here",
            "schematics/05D_overheating_performance_degradation/README-05D.md — the temperature study and the load-selector note",
            "schematics/05F_load_and_temperatures_steps/README-05F.md — the 156-point load × temperature map and boundary",
            "report/data/05_combined_shipped.json — the shipped 470 Ω family generated for this report",
            "report/data/05_combined_bleed.json — the bleed robustness matrix",
            "report/data/05_combined_usb_order.json — USB path, decoupling events and the 5B order run",
        ):
            y -= 0.0155
            fig.text(0.08, y, txt, fontsize=7.5, color=MUTED)
        footer(fig, 14)
        pdf.savefig(fig)
        plt.close(fig)

    TMP.replace(PDF)
    print(f"wrote {PDF}")


if __name__ == "__main__":
    build()
