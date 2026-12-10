"""Plots for the 05D overheating / performance-degradation study."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from read_ltraw import read_raw  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCHEM = ROOT / "schematics" / "05D_overheating_performance_degradation"
RES = SCHEM / "results"
CASES = SCHEM / "sim" / "cases"

DATA = json.loads((RES / "05D_summary.json").read_text(encoding="utf-8"))
ROWS = DATA["rows"]

C = {"base": "#e45756", "stiff": "#4c78a8"}
LBL = {"base": "05D nominal (R1 = 1 k)", "stiff": "stiff gate (diagnostic)"}


def fam(name):
    return sorted((r for r in ROWS if r["family"] == name), key=lambda r: r["T"])


def style(ax):
    ax.grid(axis="y", color="#d9d9de", lw=0.6, alpha=0.7)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def fig_gate_bias():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.5))
    for name in ("base",):
        rs = fam(name)
        t = [r["T"] for r in rs]
        ax1.plot(t, [r["Vusb"] for r in rs], "-o", ms=3.6, lw=1.7, color=C[name], label=LBL[name])
        ax2.plot(t, [r["Vgs"] for r in rs], "-o", ms=3.6, lw=1.7, color=C[name], label=LBL[name])
    ax1.set_xlabel("ambient temperature (°C)")
    ax1.set_ylabel("V(VUSB) - gate node (V)")
    ax1.set_title("D1 reverse leakage lifts the floating gate node", fontsize=10)
    ax1.legend(fontsize=7, frameon=False, loc="upper left")
    style(ax1)
    ax2.axhline(-1.3, color="#333", ls=":", lw=1)
    ax2.text(2, -1.24, "AO3401A VGS(th) max -1.3 V", fontsize=7, color="#333")
    ax2.axhline(-2.5, color="#54a24b", ls="--", lw=1)
    ax2.text(2, -2.62, "good drive -2.5 V", fontsize=7, color="#54a24b")
    ax2.set_xlabel("ambient temperature (°C)")
    ax2.set_ylabel("VGS of Q3/Q4 (V)")
    ax2.set_title("...and eats the PMOS gate drive", fontsize=10)
    ax2.set_ylim(-3.8, -0.8)
    style(ax2)
    fig.tight_layout()
    fig.savefig(RES / "05D_gate_bias.png", dpi=180)
    plt.close(fig)


def fig_q4_tj():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.6))
    for name in ("base", "stiff"):
        rs = fam(name)
        t = [r["T"] for r in rs]
        ax1.plot(t, [r["Q4"] * 1e3 for r in rs], "-o", ms=3.6, lw=1.7, color=C[name], label=LBL[name])
        ax2.plot(t, [r["TjQ4"] for r in rs], "-o", ms=3.6, lw=1.7, color=C[name], label=LBL[name])
    ax1.set_yscale("log")
    ax1.set_xlabel("ambient temperature (°C)")
    ax1.set_ylabel("Q4 dissipation (mW, log)")
    ax1.set_title("Q4 is the hot spot: 93 °C at 50 °C, 150 °C at 70 °C", fontsize=10)
    ax1.legend(fontsize=7, frameon=False, loc="upper left")
    style(ax1)

    xs = np.linspace(0, 90, 2)
    ax2.plot(xs, xs, color="#999", lw=1, ls="-", label="Tj = Tamb")
    ax2.axhline(150, color="#c00", lw=1.2)
    ax2.text(1, 152, "150 °C rating", color="#c00", fontsize=7.5)
    ax2.axhline(100, color="#54a24b", lw=1.0, ls="--")
    ax2.text(1, 102, "100 °C design limit", color="#54a24b", fontsize=7.5)
    ax2.set_ylim(0, 430)
    ax2.set_xlim(0, 90)
    ax2.set_xlabel("ambient temperature (°C)")
    ax2.set_ylabel("first-order Q4 Tj (°C)")
    ax2.set_title("Ambient at which Tj(Q4) crosses the limit", fontsize=10)
    style(ax2)
    ax2.legend(fontsize=6.8, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(RES / "05D_q4_tj.png", dpi=180)
    plt.close(fig)


def fig_limits():
    labels = ["05D nominal\n(one SS34, R1 = 1 k)", "stiff gate\n(diagnostic, not a build)"]
    keys = ["base", "stiff"]
    vals = [DATA["crossings"][k]["Tj150"] for k in keys]
    heights = [v if v is not None else 85 for v in vals]
    display = [f"{v:.1f} °C" if v is not None else "> 85 °C" for v in vals]
    fig, ax = plt.subplots(figsize=(8.2, 4.0))
    ax.bar(range(len(keys)), heights, 0.52, color=[C[k] for k in keys], alpha=0.9)
    for i, h in enumerate(heights):
        ax.text(i, h + 1.6, display[i], ha="center", fontsize=9, fontweight="bold")
    ax.axhline(50, color="#333", ls="--", lw=1)
    ax.text(1.45, 51.5, "50 °C", fontsize=8, ha="right")
    ax.set_xticks(range(len(keys)), labels, fontsize=8.5)
    ax.set_ylabel("ambient where Tj(Q4) = 150 °C (°C)")
    ax.set_ylim(0, 95)
    ax.set_title("How hot can 2 A go? D1 leakage sets the answer", fontsize=10.5)
    style(ax)
    fig.tight_layout()
    fig.savefig(RES / "05D_limits.png", dpi=180)
    plt.close(fig)


def fig_loss_breakdown():
    temps = [25, 50, 70, 85]
    rs = {r["T"]: r for r in fam("base")}
    q1 = [rs[t]["Q1"] * 1e3 for t in temps]
    q3 = [rs[t]["Q3"] * 1e3 for t in temps]
    q4 = [rs[t]["Q4"] * 1e3 for t in temps]
    x = np.arange(len(temps))
    fig, ax = plt.subplots(figsize=(9.0, 4.5))
    ax.bar(x, q1, 0.56, label="Q1 (series)", color="#4c78a8")
    ax.bar(x, q3, 0.56, bottom=q1, label="Q3", color="#f58518")
    ax.bar(x, q4, 0.56, bottom=np.array(q1) + np.array(q3), label="Q4", color="#e45756")
    for i, t in enumerate(temps):
        tot = q1[i] + q3[i] + q4[i]
        ax.text(i, tot + 45, f"{tot:.0f} mW\nTj {rs[t]['TjQ4']:.0f} °C (1st order)", ha="center",
                va="bottom", fontsize=8)
    ax.set_xticks(x, [f"{t} °C" for t in temps])
    ax.set_ylabel("battery-path dissipation (mW)")
    ax.set_title("Loss split at 2 A: Q1 stays flat, Q4 takes the temperature", fontsize=10.5)
    ax.set_ylim(0, 3600)
    style(ax)
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(RES / "05D_loss_breakdown.png", dpi=180)
    plt.close(fig)


def fig_efficiency():
    base = fam("base")
    t = [r["T"] for r in base]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.4))
    ax1.plot(t, [r["eff_cell"] * 100 for r in base], "-o", ms=3.6, lw=1.8,
             color="#e45756", label="battery path (cell to load)")
    ax1.plot(t, [r["eff_usb"] * 100 for r in base], "-s", ms=3.6, lw=1.8,
             color="#4c78a8", label="USB path (5 V pin to load)")
    ax1.axvline(50, color="#333", ls=":", lw=1)
    ax1.text(51, 52, "50 °C", fontsize=7.5, color="#333")
    ax1.set_xlabel("ambient temperature (°C)")
    ax1.set_ylabel("efficiency (%)")
    ax1.set_title("Efficiency at 2 A: battery sags, USB improves", fontsize=10)
    ax1.set_ylim(50, 90)
    ax1.legend(fontsize=8, frameon=False)
    style(ax1)

    ax2.plot(t, [r["D1usb"] * 1e3 for r in base], "-o", ms=3.6, lw=1.8,
             color="#72b7b2", label="D1 forward loss")
    ax2.set_xlabel("ambient temperature (°C)")
    ax2.set_ylabel("D1 forward loss (mW)", color="#2f7f7a")
    ax2.set_ylim(550, 1150)
    ax2.tick_params(axis="y", colors="#2f7f7a")
    ax2b = ax2.twinx()
    ax2b.plot(t, [r["TjD1"] for r in base], "-s", ms=3.4, lw=1.5,
              color="#b279a2", label="D1 Tj (SMC, 45 °C/W)")
    ax2b.axhline(150, color="#c00", lw=1)
    ax2b.text(1, 153, "150 °C", color="#c00", fontsize=7)
    ax2b.set_ylabel("D1 junction temperature (°C)", color="#8a5a80")
    ax2b.set_ylim(30, 175)
    ax2b.tick_params(axis="y", colors="#8a5a80")
    ax2.set_title("D1 loss falls with temperature; Tj stays far below 150 °C", fontsize=10)
    for s in ("top",):
        ax2.spines[s].set_visible(False)
        ax2b.spines[s].set_visible(False)
    ax2.grid(axis="y", color="#d9d9de", lw=0.6, alpha=0.7)
    ax2.set_axisbelow(True)
    h1, l1 = ax2.get_legend_handles_labels()
    h2, l2 = ax2b.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, fontsize=8, frameon=False, loc="center right")
    fig.tight_layout()
    fig.savefig(RES / "05D_efficiency.png", dpi=180)
    plt.close(fig)


def fig_transients():
    temps = [25, 50, 70, 85]
    cols = ["#4c78a8", "#f2b134", "#e45756", "#333333"]
    fig, axes = plt.subplots(3, 1, figsize=(9.6, 8.2), sharex=True)
    for t, col in zip(temps, cols):
        _, d = read_raw(CASES / f"05D_{t}C.raw")
        tt = d["time"] * 1e3
        axes[0].plot(tt, d["V(load)"], lw=1.7, color=col, label=f"{t} °C")
        axes[1].plot(tt, d["V(vusb)"], lw=1.7, color=col)
        axes[2].plot(tt, d["V(vusb)"] - d["V(mid1)"], lw=1.7, color=col)
    for ax in axes:
        ax.axvspan(30, 70, color="#000", alpha=0.05)
        ax.grid(axis="y", color="#d9d9de", lw=0.6)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].axhline(2.7, color="#c00", ls=":", lw=1)
    axes[0].text(1, 2.78, "2.7 V load-UV foldback", fontsize=7, color="#c00")
    axes[0].set_ylabel("V(Load) (V)")
    axes[0].set_ylim(0, 4.5)
    axes[1].set_ylabel("V(VUSB) (V)")
    axes[2].set_ylabel("VGS(Q3/Q4) (V)")
    axes[2].set_xlabel("time (ms) - 30-70 ms is the 2 A battery load window")
    axes[0].set_title("The 2 A load window: 93 °C at 50 °C, 150 °C at 70 °C, collapse at 85 °C",
                      fontsize=10.5)
    axes[0].legend(fontsize=8.5, frameon=False, ncol=2, loc="center left",
                   bbox_to_anchor=(0.01, 0.30))
    axes[0].set_xlim(0, 80)
    fig.tight_layout()
    fig.savefig(RES / "05D_transients.png", dpi=180)
    plt.close(fig)


def fig_selector():
    rs = {r["T"]: r for r in fam("base")}
    items = [
        ("discrete pair, 25 °C", rs[25]["pair"] * 1e3, "#4c78a8"),
        ("discrete pair, 50 °C", rs[50]["pair"] * 1e3, "#4c78a8"),
        ("discrete pair, 70 °C", rs[70]["pair"] * 1e3, "#4c78a8"),
        ("discrete pair, 85 °C", rs[85]["pair"] * 1e3, "#4c78a8"),
        ("TPS2121 (56 mΩ)", 224, "#54a24b"),
        ("LM66200 (40 mΩ)", 160, "#72b7b2"),
    ]
    labels = [i[0] for i in items]
    vals = [i[1] for i in items]
    cols = [i[2] for i in items]
    fig, ax = plt.subplots(figsize=(9.0, 4.4))
    ax.barh(range(len(items))[::-1], vals, 0.6, color=cols, alpha=0.9)
    for i, v in enumerate(vals):
        ax.text(v + 45, len(items) - 1 - i, f"{v:.0f} mW", va="center", fontsize=8.5)
    ax.set_yticks(range(len(items))[::-1], labels, fontsize=8.5)
    ax.set_xlabel("selector dissipation at 2 A (mW)")
    ax.set_xlim(0, 3450)
    ax.set_title("Replacing the Q3/Q4 pair: the selector IC is a different class", fontsize=10.5)
    ax.text(0.99, 0.03, "Q1 (244-275 mW) is common to every option and is not plotted",
            transform=ax.transAxes, ha="right", fontsize=7.5, color="#555")
    style(ax)
    fig.tight_layout()
    fig.savefig(RES / "05D_selector.png", dpi=180)
    plt.close(fig)


def fig_r1_tradeoff():
    """R1 value sweep: Q4 loss, Tj, R1 static loss and the 150 C crossing."""
    import numpy as np

    r1_rows = [r for r in ROWS if r["family"] == "r1"]
    values = [470, 1000, 1500, 2200, 3300, 4700]
    temps = [25, 50, 70, 85]
    cols = {25: "#4c78a8", 50: "#f2b134", 70: "#e45756", 85: "#333333"}

    def row_at(r1, t):
        for r in r1_rows:
            if r["R1"] == r1 and r["T"] == t:
                return r
        return None

    fig, axes = plt.subplots(2, 2, figsize=(10.4, 6.6))

    ax = axes[0][0]
    for t in temps:
        ys = [row_at(v, t)["Q4"] * 1e3 if row_at(v, t) else np.nan for v in values]
        ax.plot(values, ys, "-o", ms=4, lw=1.6, color=cols[t], label=f"{t} °C")
    ax.set_xscale("log")
    ax.set_xticks(values, [str(v) for v in values])
    ax.set_xlabel("R1 (Ω)")
    ax.set_ylabel("Q4 dissipation (mW)")
    ax.set_title("Q4 loss vs R1", fontsize=10)
    ax.legend(fontsize=7, frameon=False)
    style(ax)

    ax = axes[0][1]
    for t in temps:
        ys = [row_at(v, t)["TjQ4"] if row_at(v, t) else np.nan for v in values]
        ax.plot(values, ys, "-o", ms=4, lw=1.6, color=cols[t])
    ax.axhline(150, color="#c00", lw=1)
    ax.axhline(100, color="#54a24b", lw=1, ls="--")
    ax.text(480, 154, "150 °C", fontsize=7, color="#c00")
    ax.text(480, 104, "100 °C design limit", fontsize=7, color="#54a24b")
    ax.set_xscale("log")
    ax.set_xticks(values, [str(v) for v in values])
    ax.set_xlabel("R1 (Ω)")
    ax.set_ylabel("first-order Tj(Q4) (°C)")
    ax.set_title("Junction temperature vs R1", fontsize=10)
    ax.set_ylim(50, 450)
    style(ax)

    ax = axes[1][0]
    r = [row_at(v, 50) for v in values]
    usb = [x["Pr1_usb"] * 1e3 for x in r]
    batt = [x["Pr1_batt"] * 1e3 for x in r]
    ax.plot(values, usb, "-o", ms=4, lw=1.6, color="#72b7b2", label="USB present (VUSB ≈ 4.3 V)")
    ax.plot(values, batt, "-s", ms=4, lw=1.6, color="#b279a2", label="battery only (50 °C)")
    ax.set_xscale("log")
    ax.set_xticks(values, [str(v) for v in values])
    ax.set_xlabel("R1 (Ω)")
    ax.set_ylabel("R1 dissipation (mW)")
    ax.set_title("The static cost of a lower R1", fontsize=10)
    ax.legend(fontsize=7, frameon=False)
    style(ax)

    ax = axes[1][1]
    crossings = {}
    for v in values:
        pts = sorted((t, row_at(v, t)["TjQ4"]) for t in (25, 40, 45, 50, 55, 60, 65, 70, 85)
                     if row_at(v, t))
        c = None
        for (t0, y0), (t1, y1) in zip(pts, pts[1:]):
            if (y0 - 150) * (y1 - 150) <= 0 and y1 != y0:
                c = t0 + (150 - y0) * (t1 - t0) / (y1 - y0)
                break
        if c is None and pts and pts[-1][1] < 150:
            c = 85.0
        crossings[v] = c
    heights = [crossings[v] if crossings[v] is not None else 85 for v in values]
    ax.bar(range(len(values)), heights, 0.55, color=["#54a24b" if v <= 1000 else "#4c78a8" for v in values])
    for i, v in enumerate(values):
        txt = f"{crossings[v]:.1f} °C" if crossings[v] is not None else ">85 °C"
        ax.text(i, heights[i] + 1.5, txt, ha="center", fontsize=8, fontweight="bold")
    ax.axhline(50, color="#333", ls="--", lw=1)
    ax.axhline(85, color="#c00", ls=":", lw=1)
    ax.set_xticks(range(len(values)), [str(v) for v in values], fontsize=8)
    ax.set_xlabel("R1 (Ω)")
    ax.set_ylabel("ambient where Tj(Q4) = 150 °C (°C)")
    ax.set_title("Thermal ceiling vs R1", fontsize=10)
    ax.set_ylim(0, 100)
    style(ax)

    fig.suptitle("R1 trade-off at 2 A: lower R1 buys thermal margin, costs static current", fontsize=11)
    fig.tight_layout()
    fig.savefig(RES / "05D_r1_tradeoff.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    fig_gate_bias()
    fig_q4_tj()
    fig_limits()
    fig_loss_breakdown()
    fig_efficiency()
    fig_transients()
    fig_selector()
    fig_r1_tradeoff()
    print("wrote plots to", RES)
